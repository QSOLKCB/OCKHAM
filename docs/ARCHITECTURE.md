# How an OCKHAM proposal will be checked

[Overview](../README.md) · [Research protocol](OCKHAM-000.md) · [Lab roadmap](ROADMAP.md)

**Design proposal.** The first goal is to replay a disputed result on a CPU without loading a language model. The example in [OCKHAM-001](OCKHAM-001.md) can already be checked by hand or with Python. The [audition runner](OCKHAM-000A.md) now records checkpoint outputs and scores integer answers in Python. Bun checks the answer key. The independent Rust verifier and dashboard below are planned.

## Responsibilities

| Component | Owns | Can run independently to… |
| --- | --- | --- |
| OCKHAM · Python and uv | Curriculum, reference computations, inference and training | Generate proposals or reproduce reference results |
| RAZOR · Rust and Cargo | Independent evaluation, enumeration and counterexample replay | Check a saved proposal against a declared domain |
| Development tools · Bun | Integration checks, browser tests and report generation | Compare saved results and test the dashboard |

Bun will coordinate development tasks. The dashboard should read exported reports with plain browser APIs and work offline. Each experiment should remain reproducible through its native tools once dependencies and model files are available locally.

## A proposal's path through the system

1. **Define a case.** Assign a stable ID and a versioned contract. Record valid inputs, observable behaviour and the reference computation.
2. **Capture the answer.** Save the prompt and original response. Extract the proposed transformation, its assumptions and the claimed saving. Retain extraction errors.
3. **Check independently.** Pass structured data to RAZOR over JSON Lines. The verifier selects a known operation and reference by ID. Model-generated text must never be executed as a command.
4. **Return evidence.** Report the verdict, scope and exact witness where applicable. A timeout or an unsupported operation leaves the claim unresolved.
5. **Replay and report.** Re-run a failing input against both computations, then compare the observed values with the saved record. Report timing measurements separately.

## Example exchange

The following records illustrate one proposed interface. Each line would travel in a different direction. They describe the public example and do not represent an actual RAZOR run.

Request from the experiment runner

```json
{"version":1,"case":"net-change-f64","reference":"accumulate","candidate":"endpoints","arithmetic":"binary64-nearest-even","comparison":"numeric-equality","input":["1.0","1e16","0.0"]}
```

Reply from the verifier

```json
{"version":1,"case":"net-change-f64","verdict":"refuted","reference_result":"0.0","candidate_result":"-1.0","witness":["1.0","1e16","0.0"]}
```

The arithmetic field tells the receiver how to parse the strings. Preserving numeric literals as text avoids accidental conversion through a JavaScript number before evaluation. A contract involving signed zero, NaN payloads or exact bit patterns would need an explicit representation and comparison rule.

The Python integer case has a different constraint. A Rust implementation using fixed-width integers must declare its bounds and account for intermediate overflow. A comparison over a bounded subset cannot establish a result for all Python integers.

## What to preserve

| Record | Minimum useful contents |
| --- | --- |
| Run identity | Commit SHA, tool versions, platform, command and configuration |
| Candidate | Checkpoint, ablation variant, adapter and quantisation identities, including hashes where applicable |
| Inputs | Split manifest, case and family IDs, contract versions, prompts, seeds and budgets |
| Outputs | Original responses, extracted proposals, failures and timeouts |
| Verification | Reference and verifier versions, checked domain, method, counts, witness and verdict |
| Review | Scores, disagreements, adjudication notes and any deviations from the frozen plan |

Record SHA-256 digests for the retained files. Verify the digests before replay. If an input is missing or differs, identify it in the report. Replaying a saved witness and sampling a fresh model response are separate operations.
