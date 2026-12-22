"""Only the explicit provision command can contact Hugging Face."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import re

from .cases import digest, encode

PINS = {
    "control": ("Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"),
    "origin": ("Qwen/Qwen3-8B-Base", "49e3418fbbbca6ecbdf9608b4d22e5a407081db4"),
    "reasoner": ("deepseek-ai/DeepSeek-R1-0528-Qwen3-8B", "6e8885a6ff5c1dc5201574c8fd700323f23c25fa"),
}
REQUIRED = {"config.json", "tokenizer.json", "tokenizer_config.json"}
AUXILIARY = {"generation_config.json", "special_tokens_map.json", "vocab.json",
             "merges.txt", "added_tokens.json", "chat_template.jinja",
             "model.safetensors.index.json"}


def wanted(name):
    return (name in REQUIRED | AUXILIARY or
            bool(re.fullmatch(r"model(?:-\d{5}-of-\d{5,6})?\.safetensors", name)))


def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def provision(root, role):
    """Download precisely one immutable snapshot and validate upstream object IDs."""
    from huggingface_hub import HfApi, hf_hub_download

    repo, revision = PINS[role]
    directory = root / role
    info = HfApi().model_info(repo, revision=revision, files_metadata=True, token=False)
    if info.sha != revision:
        raise ValueError("Hub returned a different revision")
    hashes = {}
    for entry in info.siblings:
        name = entry.rfilename
        if not wanted(name):
            continue
        print("Checking", name, flush=True)
        path = Path(hf_hub_download(repo, name, revision=revision, token=False,
                                    local_dir=directory))
        sha = file_hash(path)
        if entry.lfs:
            valid = sha == entry.lfs.sha256
        else:
            from hashlib import sha1
            data = path.read_bytes()
            valid = sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == entry.blob_id
        if not valid:
            raise ValueError(f"Upstream digest mismatch for {name}")
        hashes[name] = sha
    lock = dict(repo=repo, revision=revision, files=hashes)
    validate_layout(directory, lock)
    (directory / "ockham-lock.json").write_text(encode(lock)+"\n", encoding="utf-8")


def validate_layout(directory, lock):
    files = set(lock["files"])
    if not REQUIRED <= files or not all(map(wanted, files)):
        raise ValueError("Incomplete or unexpected snapshot files")
    actual = {p.name for p in directory.iterdir() if p.name not in {".cache","ockham-lock.json"}}
    if actual != files:
        raise ValueError("Unexpected files in model directory")
    weights = {name for name in files if name.endswith(".safetensors")}
    index = directory / "model.safetensors.index.json"
    expected = set(json.loads(index.read_text())["weight_map"].values()) if index.exists() else {"model.safetensors"}
    if not weights or weights != expected:
        raise ValueError("Missing or extra safetensors shards")


def verify_model(root, role):
    directory = root / role
    if not (directory / "ockham-lock.json").is_file():
        raise ValueError(f"Missing {role} snapshot in {root}. Run provision {role} first.")
    lock = json.loads((directory / "ockham-lock.json").read_text())
    if (lock["repo"], lock["revision"]) != PINS[role]:
        raise ValueError("Wrong checkpoint for "+role)
    validate_layout(directory, lock)
    for name, sha in lock["files"].items():
        if file_hash(directory / name) != sha:
            raise ValueError(f"Local snapshot changed: {name}")
    return digest(encode(lock).encode())


def prompt(question):
    return ("Solve the problem. Write the final answer as a single integer on a line "
            "in the form ANSWER: <integer>.\n\nProblem: " + question)


def render(role, tokenizer, question):
    task = prompt(question)
    if role == "origin":
        # A completion checkpoint has no instruction-tuned chat interface.
        return task+"\nANSWER:"
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": task}], tokenize=False, add_generation_prompt=True,
        **({"enable_thinking": True} if role == "control" else {}))


class LocalModel:
    def __init__(self, directory, role):
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            raise RuntimeError("The NF4 profile requires a CUDA GPU with BF16 support")
        self.role = role
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False)
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                   bnb_4bit_use_double_quant=True,
                                   bnb_4bit_compute_dtype=torch.bfloat16)
        self.model = AutoModelForCausalLM.from_pretrained(
            directory, quantization_config=quant, dtype=torch.bfloat16,
            device_map={"": 0}, local_files_only=True, trust_remote_code=False,
            use_safetensors=True, attn_implementation="sdpa").eval()
        self.device_info = dict(gpu=torch.cuda.get_device_name(0), cuda=torch.version.cuda)

    def answer(self, question, budget):
        text = render(self.role, self.tokenizer, question)
        stop_strings = ["\n"] if self.role == "origin" else None
        ids = self.tokenizer(text, return_tensors="pt",
                             add_special_tokens=self.role == "origin").input_ids.to("cuda:0")
        with self.torch.inference_mode():
            result = self.model.generate(
                input_ids=ids, attention_mask=self.torch.ones_like(ids),
                do_sample=False, num_beams=1, max_new_tokens=budget,
                pad_token_id=self.tokenizer.eos_token_id,
                stop_strings=stop_strings,
                tokenizer=self.tokenizer)
        new = result[0, ids.shape[1]:].tolist()
        raw = self.tokenizer.decode(new, skip_special_tokens=True)
        # A configured stop can coincide with the last allowed token.
        capped = (len(new) == budget and new[-1] != self.tokenizer.eos_token_id
                  and not any(stop in raw for stop in stop_strings or ()))
        return dict(raw=raw,
                    prompt_sha256=digest(text.encode()), tokens=len(new),
                    input_tokens=ids.shape[1],
                    capped=capped,
                    peak_bytes=self.torch.cuda.max_memory_allocated())
