# OCKHAM

**Computational intelligence through simplification** · [QSOL-IMC](https://qsol-imc.com)

Can a small language model discover which parts of a computation can disappear, explain why the answer stays the same, and recognise when the shortcut fails?

OCKHAM is an offline-first research programme inspired by William of Ockham and the principle of parsimony. We compare Qwen3-8B-Base and DeepSeek-R1-0528-Qwen3-8B against a pinned Qwen3-8B control. We want to find out whether specialist training helps it discover mathematical invariants and apply them to problems it has never seen.

## OCKHAM-000A — The Audition

[Run the audition](docs/OCKHAM-000A.md) · [Inspect the 1,000 questions](data/audition.jsonl) · [Model pins](ockham/models.py)

The first round includes an offline dataset check, a local CUDA runner and replayable scores. CONTROL is pinned for comparison. Only ORIGIN and REASONER compete. A measured baseline requires a completed local run. Specialist training and the Rust verifier remain future work.

From the repository root, check the dataset without downloading any models.

```bash
bash scripts/audition.sh check
```

[Replay the example](docs/OCKHAM-001.md) · [Research protocol](docs/OCKHAM-000.md) · [OPT and INVARIANT curriculum](docs/CURRICULUM.md) · [Architecture](docs/ARCHITECTURE.md) · [Lab roadmap](docs/ROADMAP.md) · [Contribute](CONTRIBUTING.md)

## The art of doing nothing

A sensor records a series of readings. To find the net change, we could add up every rise and fall. How many readings do we actually need?

Try this with Python 3. No packages or model weights are required.

```python
def accumulate(readings):
    total = 0
    for i in range(1, len(readings)):
        total += readings[i] - readings[i - 1]
    return total


def endpoints(readings):
    return readings[-1] - readings[0] if readings else 0


for sample in ([], [7], [10, 13, 8, 15], [1, 10**16, 0], [1.0, 1e16, 0.0]):
    print(sample, accumulate(sample), endpoints(sample))
```

For the readings `[10, 13, 8, 15]`, the changes are `+3`, `−5` and `+7`. Each interior reading appears once with each sign.

$$
(13 - 10) + (8 - 13) + (15 - 8) = 15 - 10 = 5
$$

For a list of Python integers, the cancellation is exact. Both functions return zero for an empty list or a single reading. For longer lists, the loop performs $n-1$ subtractions and the shortcut performs one.

Now compare the last two samples on a system using binary64 floats.

| Readings | Accumulated change | Endpoint difference |
| --- | ---: | ---: |
| `[1, 10**16, 0]` | −1 | −1 |
| `[1.0, 1e16, 0.0]` | 0.0 | −1.0 |

The first floating-point subtraction rounds back to `1e16`. The next subtraction cancels it, losing the original unit. If the task requires reproducing the loop's floating-point result, the shortcut fails.

**One line in the problem statement changes the verdict.** A useful model should be able to find the shortcut, state its assumptions and supply a counterexample when those assumptions change.

The [reproduction guide](docs/OCKHAM-001.md) includes the five observed outputs and an offline check of 19,531 integer lists. These are checks of the example. The audition measures model answers separately.

## How OCKHAM and RAZOR will work together

**OCKHAM** proposes a simplification. Each proposal must identify the input domain, the behaviour to preserve, the work eliminated and a reason the change should hold.

**RAZOR** independently checks the proposal against a reference implementation. It records the method, scope and outcome of each check. The model's explanation is a claim to investigate.

| Verdict | What the evidence supports |
| --- | --- |
| Refuted | A reproducible input produces a different result or violates the contract. |
| Passed sampled tests | The implementations agreed on the recorded cases. Untested inputs remain open. |
| Exhaustively checked | They agreed on every input in a specified finite domain. |
| Proved | A checked argument establishes the claim under its stated assumptions. |
| Inconclusive | The available evidence cannot settle the claim. |

We will report computational cost separately. A faster incorrect answer earns no credit. An unchanged solution can earn full credit when the proposed shortcut would alter behaviour.

## After the audition

Does specialist training improve simplification on unfamiliar problems? Does ablation contribute anything independently? Once a foundation is selected, we plan to compare four variants derived from that checkpoint. The original CONTROL remains frozen.

| Candidate | Starting point | Specialist training |
| --- | --- | --- |
| A | Selected checkpoint | None |
| B | Ablated selected checkpoint | None |
| C | Selected checkpoint | OCKHAM curriculum |
| D | Ablated selected checkpoint | OCKHAM curriculum |

We will compare **A with C** and **B with D** to measure the effect of training. Comparing **A with B** and **C with D** tests the effect of ablation. We will keep prompts, inference settings and evaluation budgets consistent across candidates.

The examination will reserve entire problem families before training. Changing variable names in a familiar exercise would tell us little about transfer. Some questions will deliberately pair a valid transformation with a near-identical case where it fails.

The primary measures will be the share of eligible tasks simplified correctly and the share of invalid shortcuts accepted. We will also record missed opportunities, inconclusive results, work eliminated and regressions on general reasoning tasks. Human reviewers will see anonymised answers where judgement is required.

## Roadmap

| Mission | Planned outcome |
| --- | --- |
| **OCKHAM-000** · The Principle of Parsimony | Define input contracts, evidence standards and the evaluation protocol. |
| [**OCKHAM-000A** · The Audition](docs/OCKHAM-000A.md) | Compare two unmodified challengers with a fixed CONTROL on 1,000 public development cases. |
| **OCKHAM-001** · The Art of Doing Nothing | Examine proposed loop eliminations and the reasons for keeping a loop. |
| **OCKHAM-002–004** · Redundant Operations, Identity and Cancellation, Symmetry | Build the Python reference suite and the first independent Rust checks. |
| **OCKHAM-005–007** · Invariants, Conservation, Unnecessary Information | Identify what stays constant and which inputs can be discarded. |
| **OCKHAM-008–010** · Equivalent Representations, Dimensional Reduction, Algorithmic Complexity | Compare representations and measure how the work grows with input size. |
| **OCKHAM-011–012** · Dependency Elimination, The Cost of Abstraction | Remove dependencies and measure the resulting costs and trade-offs. |
| **OCKHAM-013–015** · Counterexamples, Proof of Equivalence, When Simplification Is Wrong | Challenge proposed shortcuts with rounding, overflow, boundary cases and observable side effects. |
| **OCKHAM-016–017** · Cross-Domain Discovery, Independent Research | Test transfer to unfamiliar fields and investigate original proposals. |
| **OCKHAM-018** · The Unseen Examination | Compare all four candidates on 1,000 held-out cases and publish the failures alongside the successes. |

## Local development

Python runs the audition and Bun provides an independent label check. The remaining components are planned.

| Toolchain | Responsibility |
| --- | --- |
| Python · uv | Curriculum generation, reference implementations, model training and evaluation |
| Rust · Cargo | RAZOR, finite-domain enumeration, counterexample replay and benchmarking |
| JavaScript · Bun | Development commands, integration tests, browser tests and local reports |

Python and Rust will exchange one JSON record per line so a failed case can be replayed without loading the model. Bun will orchestrate the native tools. The dashboard will use plain HTML, CSS and JavaScript and run offline without a server-side runtime.

Each qualification run will record the repository commit, model and adapter hashes, dataset split, tool versions, inference settings, seeds, raw outputs and verifier results. SHA-256 checksums will identify the exact artefacts used in each report.

## Contributing a problem

A useful first contribution is a pair of small examples where a single assumption changes the answer. Include the original computation, the proposed shortcut, the behaviour that must be preserved and the smallest failing input you can find.

## Licence

[Apache License 2.0](LICENSE) · QSOL-IMC
