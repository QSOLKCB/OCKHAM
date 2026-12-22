# OCKHAM-000A — The Audition

[Overview](../README.md) · [Protocol](OCKHAM-000.md) · [Curriculum](CURRICULUM.md) · [Cases](../data/audition.jsonl)

Which starting checkpoint handles the OCKHAM tasks better before specialist training? This first round records one response per question from each unmodified checkpoint. CONTROL is a fixed reference. Only ORIGIN and REASONER are candidates for selection.

**Status.** The repository pins a baseline configuration. A measured baseline requires a full local CONTROL receipt. No model scores, training runs or winner ship with this release.

## Check the dataset offline

Run from the repository root on Linux with Git, Bash, uv and a locally available Python 3.11 or newer. The checks and receipt replay use the standard library.

```bash
bash scripts/audition.sh check
uv run --offline --no-project python -m unittest discover -s tests
bun test tests/audit.test.js
```

The optional Bun test derives answers from the English questions independently of the Python generator. The Python tests use synthetic responses in temporary directories. Neither test produces a baseline. The checker compares the complete JSONL file with regenerated rows and the [frozen digest](../data/audition.sha256).

| Development stratum | Cases | Scored task |
| --- | ---: | --- |
| OPT | 200 | Count work, reuse, lookups and inspections under a specified strategy |
| INVARIANT | 200 | 150 valid decisions and 50 numeric consequences |
| Transfer | 200 | Apply principles to motion, conservation, pairing, batching and periodicity |
| Invalid shortcuts | 150 | Reject the other half of each matched decision pair |
| Already minimal | 100 | Find lower bounds and recognise zero removable work |
| Counterexamples | 100 | Find the least nonnegative input violating a claim |
| General reasoning | 50 | Check basic arithmetic, ordering, intervals, time and logic |
| **Total** | **1,000** | **One frozen order for every run** |

The set consists of distinct parameterised questions from a limited number of templates. For example, the sign-window pair asks whether an absolute index may be replaced with a local one. Starting at an even index preserves every sign. Starting at an odd index reverses them. Both decisions must be right to earn the pair.

[Source mappings](CURRICULUM.md) follow the order identity, fanout, cache, mirror and prefix for INV-001 through INV-005. These are new synthetic exercises inspired by those records. The public JSONL includes keys for reproducibility. Only question text enters the prompt. Exclude this file, its variants and related families from the unseen OCKHAM-018 examination. A high score measures answers on these templates, with no claim of independent discovery or proof.

## Model identities

| Role | Repository | Pinned revision |
| --- | --- | --- |
| CONTROL | [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218) | `b968826d9c46dd6066d109eabc6255188de91218` |
| ORIGIN | [Qwen/Qwen3-8B-Base](https://huggingface.co/Qwen/Qwen3-8B-Base/tree/49e3418fbbbca6ecbdf9608b4d22e5a407081db4) | `49e3418fbbbca6ecbdf9608b4d22e5a407081db4` |
| REASONER | [deepseek-ai/DeepSeek-R1-0528-Qwen3-8B](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/tree/6e8885a6ff5c1dc5201574c8fd700323f23c25fa) | `6e8885a6ff5c1dc5201574c8fd700323f23c25fa` |

The [loader](../ockham/models.py) requests the exact revision and validates each selected file against the Hub's LFS SHA-256 or Git blob ID. It records local SHA-256 hashes in `ockham-lock.json`. Preserve the lock with the run. Each launch rechecks local bytes, the expected role and the complete shard list. This trusts the initial Hub metadata and the saved lock. A tag in another runtime cannot substitute for this snapshot.

## Provision once, then run locally

The CUDA profile targets Linux x86-64, Python 3.12, a BF16-capable NVIDIA GPU and a compatible driver. The [direct dependencies](../requirements-local.txt) are pinned. uv resolves transitive packages during provisioning. Plan for roughly 50 GB for three full snapshots plus Python, CUDA dependencies, caches and evidence. Quantisation happens at load time. Actual GPU memory and speed require a local test.

**Online step.** The following commands request packages and public model files. No prompts are sent. To start with one checkpoint, run just its provision command.

```bash
bash scripts/audition.sh provision control
bash scripts/audition.sh provision origin
bash scripts/audition.sh provision reasoner
```

**Offline smoke test.** Check available VRAM and inspect the first few answers and truncation counts before committing to a long run. The optional `--models /path/to/storage` flag applies to provision, inspect and run. Use the same path each time. The default is `.models/`.

```bash
bash scripts/audition.sh inspect control
bash scripts/audition.sh run control evidence/smoke-control --limit 5
bash scripts/audition.sh verify evidence/smoke-control
```

**Full first round.** Use a fresh output directory per role, the same checkout and machine, and one model at a time. The default is all 1,000 cases. Retain the first completed CONTROL directory and its receipt digest.

```bash
bash scripts/audition.sh run control evidence/control
bash scripts/audition.sh verify evidence/control
sha256sum evidence/control/receipt.json
bash scripts/audition.sh run origin evidence/origin
bash scripts/audition.sh run reasoner evidence/reasoner
bash scripts/audition.sh compare evidence/control evidence/origin evidence/reasoner
```

If the process stops, repeat the interrupted command with `--resume` and the same options. For example, use `bash scripts/audition.sh run origin evidence/origin --resume`. A partial run is never scored as a full result. A model or hardware exception stops the process. Recovery starts at the first uncommitted question. Preserve the interruption details when reporting results. A sealed run refuses additional writes.

## Read the results

All three models receive the same problem and request for a final integer. ORIGIN uses plain completion after an answer prefix and stops at the first newline. CONTROL uses its thinking-enabled chat template. REASONER uses its own chat template. The shared profile uses four-bit NF4 weights, BF16 compute, greedy decoding, one sequence and a ceiling of 1,024 generated tokens including any thinking. These interfaces and stopping behaviours differ. The comparison measures this deployment profile. A base checkpoint can lose points for formatting and a reasoning checkpoint can run out of tokens.

- **Correct** counts exact integer matches on all assigned questions. The parser accepts a bare integer or a final `ANSWER: 7` line. Unfinished thinking, ambiguous answer labels, nonbinary decisions and capped responses earn no credit.
- **Answered** counts parseable responses. Read this alongside invalid acceptances, which count explicit yes votes on the 150 invalid shortcuts. Abstention never earns a correct rejection.
- **Both correct** counts pairs with both decisions right, out of 150. The score does not grade written justifications.
- **Efficiency** reports correct answers per 1,000 generated tokens. Receipts also include per-category counts, elapsed generation call times and peak allocated CUDA memory. Loading time is excluded. Treat timing as descriptive, especially across restarts.

The [runner](../ockham/audition.py) writes a manifest, chained case records and a final receipt. Keep raw responses private until reviewed. The manifest binds the code and dataset digests, Git revision, snapshot lock digest, hardware and package versions. Offline verification checks the current code and data and recomputes scores from saved responses without the GPU. It cannot authenticate a deliberately fabricated run. Preserve a separate copy of the original receipt digest.

Comparison requires one complete verified run per role and matched runtime settings. It provides descriptive scores. The later matched training round needs its own held-out questions and independent checks before selecting a foundation. No ablation, adapter training or automatic promotion occurs here.
