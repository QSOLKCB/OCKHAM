# Learning from INVARIANT and OPT

[Overview](../README.md) · [Research protocol](OCKHAM-000.md) · [Lab roadmap](ROADMAP.md)

**Proposed curriculum.** INVARIANT gives us a reason a computation can change without altering its result. OPT describes how to exploit that fact and what it might cost. OCKHAM will ask a model to connect the two, then recognise when the connection breaks.

No repository contents have been ingested into a model. These are candidate sources for lessons. The examples below are public development material.

The [public audition](OCKHAM-000A.md) exercises these five mechanisms with synthetic tasks. Treat them as exposed development families.

## Five starting points

The [OPT transfer assessment](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/sources/INVARIANT-CONVERGENCE.md) already maps all five founding records. Follow the revisions used in that assessment so each pair can be reviewed together.

| Invariant | Optimisation | Question for the model | Boundary to test |
| --- | --- | --- | --- |
| [INV-001](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/invariants/INV-001.md) | [OPT-INV-001](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/optimizations/OPT-INV-001-invariant-driven-reuse.md) | When does a parameter eliminate an operation? | A value close to one can still change the result. |
| [INV-002](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/invariants/INV-002.md) | [OPT-FAN-001](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/optimizations/OPT-FAN-001-shared-materialization-fanout.md) | Which derived values can several windows share? | Moving the origin can invalidate a relative index. Precomputing a whole trace may waste work for a narrow window. |
| [INV-003](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/invariants/INV-003.md) | [OPT-ID-001](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/optimizations/OPT-ID-001-semantic-identity-before-reuse.md) | When may a cached answer be reused? | Flattening can hide a change of shape or type. Check validity before lookup. |
| [INV-004](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/invariants/INV-004.md) | [OPT-INV-003](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/optimizations/OPT-INV-003-symmetry-based-state-reconstruction.md) | Can a reflected state be reconstructed? | A changed initial state may break reflection. Numeric equality alone need not preserve signed zero. |
| [INV-005](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/invariants/INV-005.md) | [OPT-INV-004](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/optimizations/OPT-INV-004-monotonic-prefix-partition-refinement.md) | Which strings can leave a duplicate search early? | A changing source can invalidate an earlier prefix comparison. |

Source snapshots

- [QSOLKCB/INVARIANT catalogue](https://github.com/QSOLKCB/INVARIANT/blob/a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25/CATALOG.json) at `a9ab64ac2a4c9cf7eb4d94587f992e89cdf4ad25`, the revision cited by OPT.
- [QSOLKCB/OPT](https://github.com/QSOLKCB/OPT/tree/90ac117a0cf9473b48f8a045bdb02fffce5941c8) at `90ac117a0cf9473b48f8a045bdb02fffce5941c8`, containing the transfer assessment.

## A worked lesson from INV-005

**Prompt.** Four immutable three-byte strings arrive in a fixed batch. Identify every group of identical strings, including singletons. You may read one byte per string at a time. Which bytes can you skip while guaranteeing the correct groups?

| Index | Content |
| --- | --- |
| 0 | `cat` |
| 1 | `car` |
| 2 | `dog` |
| 3 | `cat` |

**Reference reasoning.** The first byte separates index 2 from all the others. Equal complete strings must have equal first bytes, so index 2 cannot join a duplicate group. Keep the singleton and skip its final two bytes. All three remaining strings share the prefix `ca`. Read their final bytes to separate `car` from the two copies of `cat`.

The groups are `{0, 3}`, `{1}` and `{2}`. This procedure inspects 4 + 3 + 3 = 10 bytes out of 12. The count describes logical byte inspections. Actual disk reads and wall time require separate measurements.

**Change one assumption.** Allow index 2 to change from `dog` to `cat` after the first pass and ask for the groups at the end. The old singleton now belongs with indices 0 and 3. The optimisation needs a stable snapshot or a reliable change check followed by re-evaluation. A model that merely repeats “skip singletons” has missed the contract.

## Turn a record into a lesson

1. Pin the source commit, path, record ID, source licence and any attribution or third-party restrictions. Review each record before selecting material. Keep the source's evidence limits.
2. Write a fresh problem with an explicit input domain and observation rule. Keep the record title, solution, proof and expected witness out of the discovery prompt.
3. Prepare a valid transformation, an altered assumption that breaks it and a case where the extra machinery costs more than it saves. Save the reference calculations alongside the lesson.
4. Check the answers independently before using them as training targets. A formal result for a mathematical model does not automatically cover a new implementation. Label synthetic examples and preserve negative findings.
5. Assign a shared family ID to the invariant, its OPT adaptation, related implementations and generated variants. Record the split and content hashes before training. Use the same reviewed curriculum for candidates C and D.

## Protect the examination

Training on INV-005 and testing on OPT-INV-004 would reward familiarity with the same idea. Keep the whole family together, including translations, proofs, examples and close variants. Check for overlap across other OPT records too.

Use new settings within taught families to measure **application**. Reserve separate, genuinely unseen families to measure **transfer**. Report those scores separately. The five mappings above supply a starting curriculum. They cannot by themselves establish generalisation to new principles.
