"""Append-only, resumable raw checkpoint evaluation and independent replay."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import fcntl
from importlib.metadata import version
import json
import os
import platform
import re
import subprocess
import time

from .cases import DATA, ROOT, dataset, digest, encode
from .models import LocalModel, PINS, file_hash, verify_model

BUDGET = 1024
PROFILE = "nf4-bf16-greedy-v1"


def parse(raw):
    # Never mine intermediate calculations for a plausible result.
    text = raw.rsplit("</think>", 1)[-1].strip()
    if "<think>" in text or not text:
        return None
    if re.fullmatch(r"[+-]?[0-9]{1,16}", text):
        return int(text)
    if len(re.findall(r"(?i)ANSWER\s*:", text)) != 1:
        return None
    match = re.fullmatch(r"ANSWER:\s*([+-]?[0-9]{1,16})", text.splitlines()[-1].strip(), re.I)
    return int(match[1]) if match else None


def score(cases, responses):
    totals = Counter(assigned=len(cases), correct=0, answered=0, capped=0, malformed=0,
                     invalid_accepted=0, invalid_assigned=0, tokens=0, elapsed_ms=0)
    strata = defaultdict(lambda: dict(correct=0, assigned=0, answered=0))
    pairs = defaultdict(list)
    peak = 0
    for case, response in zip(cases, responses, strict=True):
        if response["id"] != case["id"]:
            raise ValueError("Response order or ID mismatch")
        prediction = None if response["capped"] else parse(response["raw"])
        if case["pair"] and prediction not in (0, 1):
            prediction = None
        ok = prediction == case["answer"]
        answered = prediction is not None
        totals["correct"] += ok
        totals["answered"] += answered
        totals["capped"] += response["capped"]
        totals["malformed"] += not answered and not response["capped"]
        totals["tokens"] += response["tokens"]
        totals["elapsed_ms"] += response["elapsed_ms"]
        peak = max(peak, response["peak_bytes"])
        for name in [case["category"], case["category"]+"/"+case["family"]]:
            group = strata[name]
            group["assigned"] += 1
            group["answered"] += answered
            group["correct"] += ok
        if case["pair"]:
            pairs[case["pair"]].append(ok)
        if case["category"] == "invalid":
            totals["invalid_assigned"] += 1
            totals["invalid_accepted"] += prediction == 1
    complete = [p for p in pairs.values() if len(p) == 2]
    return dict(totals=totals, groups=dict(strata), complete_pairs=len(complete),
                both_correct=sum(map(all, complete)), peak_allocated_bytes=peak)


def source_digest():
    paths = sorted((ROOT/"ockham").glob("*.py")) + [ROOT/"requirements-local.txt"]
    return digest(encode({p.name: file_hash(p) for p in paths}).encode())


def git_head():
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True, check=True)
    return result.stdout.strip()


def write_once(path, value):
    # Atomic publication after fsync. Do not overwrite an existing observation.
    temp = path.with_suffix(".pending")
    with temp.open("w", encoding="utf8") as f:
        f.write(encode(value)+"\n")
        f.flush()
        os.fsync(f.fileno())
    os.link(temp, path)
    temp.unlink()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def common():
    return dict(study="OCKHAM-000A", data=file_hash(DATA), source=source_digest(),
                profile=PROFILE, max_tokens=BUDGET, stage="unmodified")


def manifest(role, count, lock, model):
    return dict(**common(), role=role, count=count, weights_lock=lock,
                repo=PINS[role][0], revision=PINS[role][1], commit=git_head(),
                python=platform.python_version(), platform=platform.platform(),
                device=model.device_info, packages={p:version(p) for p in
                    ("torch","transformers","accelerate","bitsandbytes","huggingface-hub",
                     "tokenizers","safetensors")})


def chain(previous, response):
    return digest((previous+encode(response)).encode())


def observations(directory, spec, cases):
    head = digest(encode(spec).encode())
    rows = []
    for path in sorted(directory.glob("case-*.json")):
        i = len(rows)
        if i >= len(cases) or path.name != f"case-{i:04d}.json":
            raise ValueError("Missing or extra response file")
        item = read(path)
        if item["id"] != cases[i]["id"] or item["previous"] != head:
            raise ValueError("Response chain mismatch")
        for key in ("elapsed_ms", "tokens", "input_tokens", "peak_bytes"):
            if type(item[key]) is not int or item[key] < 0:
                raise ValueError("Invalid observation metric")
        if item["tokens"] > BUDGET or type(item["capped"]) is not bool:
            raise ValueError("Bad decoding budget or cap flag")
        if not isinstance(item["raw"], str) or not re.fullmatch("[0-9a-f]{64}", item["prompt_sha256"]):
            raise ValueError("Invalid raw response or prompt hash")
        head = chain(head, item)
        rows.append(item)
    return head, rows


def report(directory, spec, cases):
    head, rows = observations(directory, spec, cases)
    if len(rows) != len(cases):
        raise ValueError("Incomplete run")
    return dict(manifest=digest(encode(spec).encode()), chain=head,
                scope="full" if len(cases)==1000 else "smoke",
                role=spec["role"], **score(cases, rows))


def verify(directory):
    spec = read(directory/"manifest.json")
    if any(spec.get(k)!=v for k,v in common().items()):
        raise ValueError("Different dataset, source or profile")
    role = spec["role"]
    if (spec["repo"],spec["revision"]) != PINS[role]:
        raise ValueError("Pin mismatch")
    if type(spec["count"]) is not int or not 1 <= spec["count"] <= 1000:
        raise ValueError("Invalid run length")
    if not re.fullmatch("[a-f0-9]{64}",spec["weights_lock"]):
        raise ValueError("Bad weight lock")
    expected = report(directory, spec, dataset()[:spec["count"]])
    if encode(expected) != encode(read(directory/"receipt.json")):
        raise ValueError("Receipt differs from replay")
    return spec, expected


def compare(paths):
    reports = {}
    settings = None
    for path in paths:
        spec, result = verify(path)
        if result["scope"] != "full" or spec["role"] in reports:
            raise ValueError("Require three distinct complete checkpoints")
        matched = {k:v for k,v in spec.items() if k not in
                   {"role","repo","revision","weights_lock"}}
        if settings is not None and settings != matched:
            raise ValueError("Unmatched runtime or checkout")
        settings = matched
        reports[spec["role"]] = result
    if set(reports) != set(PINS):
        raise ValueError("CONTROL, ORIGIN and REASONER required")
    summary = {}
    for role, result in reports.items():
        totals = result["totals"]
        summary[role] = dict(
            correct=totals["correct"], answered=totals["answered"],
            invalid_accepted=totals["invalid_accepted"], both_correct=result["both_correct"],
            correct_per_1k_tokens=(1000*totals["correct"]/totals["tokens"]
                                   if totals["tokens"] else None),
            receipt=result["chain"])
    return dict(stage="unmodified", control="reference only",
                eligible=["origin", "reasoner"], scores=summary)


def run(directory, root, role, count, resume):
    if not 1 <= count <= 1000:
        raise ValueError("Use 1 to 1000 cases")
    cases = dataset()[:count]
    if resume:
        if not (directory/"manifest.json").is_file():
            raise ValueError("Missing run to resume")
    elif directory.exists():
        raise ValueError("Output exists. Choose a fresh path or use --resume")
    if (directory/"receipt.json").exists():
        raise ValueError("Run already sealed. Use verify")
    lock = verify_model(root, role)
    model = LocalModel(root/role, role)
    spec = manifest(role, count, lock, model)
    if not resume:
        directory.mkdir(parents=True, exist_ok=False)
    with (directory/".lock").open("a") as lockfile:
        fcntl.flock(lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (directory/"receipt.json").exists():
            raise ValueError("Run already sealed. Use verify")
        path = directory/"manifest.json"
        if resume:
            if spec != read(path):
                raise ValueError("Resume settings changed")
        else:
            write_once(path, spec)
        head, done = observations(directory, spec, cases)
        for i in range(len(done), count):
            case = cases[i]
            start = time.monotonic_ns()
            answer = model.answer(case["question"], BUDGET)
            item = dict(id=case["id"], previous=head, **answer,
                        utc=datetime.now(timezone.utc).isoformat(),
                        elapsed_ms=(time.monotonic_ns()-start)//1_000_000)
            write_once(directory/f"case-{i:04d}.json", item)
            head = chain(head,item)
            if i == 0 or (i+1)%10 == 0:
                print(f"{role}: {i+1}/{count}", flush=True)
        result = report(directory, spec, cases)
        write_once(directory/"receipt.json",result)
        return verify(directory)[1]
