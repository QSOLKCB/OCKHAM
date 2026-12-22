# OCKHAM-000 — The Principle of Parsimony

[Overview](../README.md) · [The Audition](OCKHAM-000A.md) · [First experiment](OCKHAM-001.md) · [Architecture](ARCHITECTURE.md)

**Proposed research protocol.** Does specialist training improve a small model's ability to eliminate work on unfamiliar problems without increasing the rate of incorrect transformations?

## Define the claim before running the model

A proposed simplification needs a reference computation and a contract. Write down the input domain, the observable behaviour, the operations being counted and the conditions under which the comparison is meaningful. Record the arithmetic model explicitly. A bounded machine integer, an arbitrary-precision integer and a floating-point number can give different answers to the same question.

For each case, decide whether the proposed shortcut is valid or invalid under its contract. Keep a reference argument or a concrete witness. If a case cannot be adjudicated, flag it before freezing the suite. A rejected shortcut says nothing about the existence of a different valid one.

## Separate learning from examination

- Group examples by the underlying reasoning needed. Keep rewordings, generated variants and both members of a pair together.
- Reserve entire families for the planned 1,000-case examination before training. Keep development, validation and examination manifests separate. The public examples in this repository are development material.
- Use development failures to produce lessons. If an examination item enters training or prompt design, record the exposure and retire its family from future unseen comparisons.
- Freeze the suite, scoring rules, prompt, model identifiers, seeds, resource limits and stopping conditions before collecting results. Record subsequent changes as a new study revision.

The [curriculum plan](CURRICULUM.md) shows how to group linked records from OPT and INVARIANT so the same idea cannot enter both training and examination under different names.

## Checkpoint selection and later training

[OCKHAM-000A](OCKHAM-000A.md) starts with three unmodified checkpoints. The Qwen3-8B control remains fixed throughout. Only Qwen3-8B-Base and DeepSeek-R1-0528-Qwen3-8B compete. Compare both before training, then give both the same specialist training budget and evaluate on fresh reserved cases. Review independently checked correctness, invalid acceptances and coverage before using efficiency to distinguish comparable results. Treat a tie or regression against CONTROL as a finding to investigate.

## Compare four variants of the selected checkpoint

| Candidate | Base checkpoint | Specialist training |
| --- | --- | --- |
| A | Selected unmodified checkpoint | None |
| B | Same checkpoint after ablation | None |
| C | Selected unmodified checkpoint | OCKHAM curriculum |
| D | Same ablated checkpoint as B | OCKHAM curriculum |

Use the same training examples and training budget for C and D. Record the precise modification used for B and D. Match inference precision, prompts, context limits, decoding and response budgets across all four. Disclose unavoidable differences.

For each metric, compare C against A and D against B for training. Compare B against A and D against C for ablation. A comparison of D against A alone changes two factors. It cannot isolate either effect.

## Score the decision and the reasoning

Freeze a proposed shortcut per scored decision. For open-ended discovery, ask the model to produce its own candidate first and judge that proposal separately. Revealing a shortcut tests recognition and can give away the discovery task.

| Measure | Numerator | Denominator |
| --- | --- | --- |
| Successful discovery | Independently confirmed, work-saving proposals | All discovery cases with a known opportunity |
| Invalid acceptance | Invalid supplied shortcuts the model endorses | All decisions with an invalid supplied shortcut |
| Paired accuracy | Pairs with both decisions correct and justified | All assigned decision pairs |
| Coverage | Cases with an adjudicable response | All assigned cases in the relevant task |

Publish raw counts, including refusals, timeouts, malformed outputs and unresolved checks. Keep these cases in the denominators. An unanswered invalid case is neither an endorsement nor a correct rejection. Report coverage beside invalid acceptance to expose models that avoid answering. Mark a zero denominator as unavailable.

Use the first response for the primary comparison. Label any best-of-multiple-attempts result separately. For judgement calls, conceal candidate identity, randomise presentation order and retain disagreements. Compare failures by family and include a separate set of ordinary reasoning questions to check for regressions.

## Report only what the evidence supports

A single valid counterexample settles a universal equivalence claim against a proposal. Passing samples supports only those samples. Exhaustive coverage requires a declared finite domain and a complete enumeration. A proof must state its assumptions and the argument that was checked. Record who or what checked it.

Report work saved only for transformations that meet the stated evidence requirement. Distinguish operation counts, wall time and peak memory. Include the machine, input sizes, warm-up policy, repetitions and raw measurements for timing claims. Preserve slowdowns too.

The [evidence checklist](ARCHITECTURE.md#what-to-preserve) describes what a second reviewer needs for replay.
