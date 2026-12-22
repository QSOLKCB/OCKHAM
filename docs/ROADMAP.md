# OCKHAM research roadmap

[Overview](../README.md) · [Architecture](ARCHITECTURE.md) · [Contribute a problem](../CONTRIBUTING.md)

The programme begins with a research protocol and 18 proposed labs. The [000A audition](OCKHAM-000A.md) adds a runnable public development set and a pinned control. No model scores are claimed. The separate 1,000-case examination in lab 018 remains reserved.

The [proposed curriculum](CURRICULUM.md) pairs five INVARIANT records with OPT techniques for teaching and development.

## Establish the baseline

| Mission | Research question | Evidence to retain |
| --- | --- | --- |
| [000 · The Principle of Parsimony](OCKHAM-000.md) | What counts as a correct simplification? | Contracts, study design and scoring rules |
| [001 · The Art of Doing Nothing](OCKHAM-001.md) | When can an entire computation disappear? | Paired decisions and the accompanying explanations |
| 002 · Redundant Operations | Can a repeated calculation be safely reused? | Operation counts and a case where the input changes |
| 003 · Identity and Cancellation | Which arithmetic assumptions permit cancellation? | Reference results and a rounding or overflow witness |
| 004 · Symmetry | Can equivalent cases be checked once? | A partition of the domain and a check of its coverage |

## Find what must be preserved

| Mission | Research question | Evidence to retain |
| --- | --- | --- |
| 005 · Invariants | What remains true after each update? | Initial condition, preservation argument and consequence |
| 006 · Conservation | Can a conserved total replace individual updates? | A closed example and a case with an external input |
| 007 · Unnecessary Information | Which inputs can change without changing the answer? | A dependency argument and a witness for each necessary input |
| 008 · Equivalent Representations | Can a smaller representation answer the same queries? | Agreed queries, round-trip checks where required and storage cost |
| 009 · Dimensional Reduction | Which coordinates are determined by the others? | Reconstruction rule and boundary cases |
| 010 · Algorithmic Complexity | How does work change as inputs grow? | Cost model, operation counts and measurements by size |

## Try to break the shortcut

| Mission | Research question | Evidence to retain |
| --- | --- | --- |
| 011 · Dependency Elimination | Can a dependency be removed without losing required behaviour? | Before-and-after contracts and compatibility checks |
| 012 · The Cost of Abstraction | Where does an abstraction add measurable work? | Matched workloads, raw timings and memory measurements |
| 013 · Counterexamples | What is the smallest input that exposes a difference? | Original witness, reduced witness and replay |
| 014 · Proof of Equivalence | Which assumptions make the argument hold? | A reviewable proof and its exact scope |
| 015 · When Simplification Is Wrong | Can the model explain why a shorter solution fails? | Justified rejections alongside missed valid changes |

## Test transfer

| Mission | Research question | Evidence to retain |
| --- | --- | --- |
| 016 · Cross-Domain Discovery | Can a principle transfer to an unfamiliar setting? | Results grouped by held-out family |
| 017 · Independent Research | Can the model propose a useful change without a suggested shortcut? | Original proposals, independent checks and failed attempts |
| 018 · The Unseen Examination | What did training and ablation each contribute? | Four matched runs on the same 1,000 held-out cases, with raw counts and failures |

The final examination needs its own reserved families. Practising transfer in lab 016 must leave those families unseen.
