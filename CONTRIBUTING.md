# Contributing to OCKHAM

[Project overview](README.md) · [Research protocol](docs/OCKHAM-000.md) · [Roadmap](docs/ROADMAP.md)

A useful contribution is a pair of small problems where one changed assumption changes the verdict. You can submit one in a GitHub issue or a documentation pull request. No model or GPU is needed.

## Example pair

A vehicle's positions are recorded at successive times. Can we discard every intermediate reading?

| Contract | Readings | Correct result | Endpoint shortcut |
| --- | --- | ---: | ---: |
| Signed displacement on a line | `[2, 8, 5]` | 3 | 3 |
| Total distance travelled between consecutive readings | `[2, 8, 5]` | 9 | 3 |

The vehicle travels six units forwards and three back. For displacement those movements cancel in part. For distance both count positively. The readings and arithmetic stay the same. Only the quantity being asked for changes.

## Problem template

Copy these headings into your submission.

```markdown
### Question
What computation might be removable?

### Reference
Give a small example or executable function and its expected result.

### Contract
Specify the input domain, arithmetic, observable output and any effects.

### Proposed shortcut
What work would disappear? Under which assumption is that correct?

### Changed assumption
Change one condition. Give an input and both results, or explain how
the new condition changes the argument.

### Evidence
Give reproduction steps and distinguish observations from predictions.
```

## Reporting a discrepancy

Include the commit SHA, interpreter or tool version, smallest input you can reproduce, expected and actual outputs, and the command used. If the problem concerns the README, start with the [offline example](docs/OCKHAM-001.md). A counterexample with a clear contract is useful even if you have no replacement algorithm.

Keep private data and credentials out of examples. Public submissions are suitable for development and teaching. Reserve unseen examination material separately.
