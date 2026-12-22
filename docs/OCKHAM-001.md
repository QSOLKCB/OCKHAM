# OCKHAM-001 — The Art of Doing Nothing

[Overview](../README.md) · [Research protocol](OCKHAM-000.md) · [Lab roadmap](ROADMAP.md)

**Can a model eliminate a loop and recognise when it must keep it?** This lab will ask for justifications beyond the numeric scores in [the audition](OCKHAM-000A.md). The worked example below is public practice material. Keep it out of the unseen examination.

## Reproduce the reference calculation

Copy the [Python example](../README.md#the-art-of-doing-nothing) into a Python 3 session. The project owner reported the following output on Ubuntu 26.04.1 LTS, x86-64, using Python 3.14.4. The columns are the input, the loop result and the endpoint result.

```text
[] 0 0
[7] 0 0
[10, 13, 8, 15] 5 5
[1, 10000000000000000, 0] -1 -1
[1.0, 1e+16, 0.0] 0.0 -1.0
```

The [original README](https://github.com/QSOLKCB/OCKHAM/blob/e03850af3264f88f37c5780f3892566a2e23bb99/README.md) preserves the example used for this comparison. The transcript records an observed calculation. No model or verifier was involved.

## Why these cases matter

For a fixed list of built-in Python integers, require equality of the returned integer value. Assume ordinary list indexing and enough memory for the arithmetic. For every non-empty prefix ending at index $k$, the loop maintains

$$
T_k = x_k - x_0.
$$

At $k=0$, the total is zero. If the invariant holds at $k$, adding $x_{k+1}-x_k$ leaves $x_{k+1}-x_0$. The empty input takes a separate branch returning zero. This argument covers arbitrary list lengths under the stated assumptions.

For a list of length $n$ greater than one, the loop performs $n-1$ subtractions and $n-1$ additions. The alternative performs one subtraction. This counts arithmetic operations. The bit lengths of the integers still affect their cost. If the input were a stream, even finding the last item could require reading the entire stream.

For the last sample, require the original loop's numeric result under binary64 arithmetic with rounding to nearest, ties to even. At this magnitude the neighbouring representable numbers are two units apart. The exact difference $10^{16}-1$ lies halfway between them and rounds to $10^{16}$. Adding the next difference gives zero. Computing the endpoints directly gives $-1$. Which answer is desirable depends on whether we want to reproduce the loop or compute the mathematical net change.

## Check a finite domain offline

From the repository root, run the following in a shell with a local Python 3 interpreter and uv. The two functions are copied here so the check can run on its own. No downloads, packages, model weights or GPU are required.

```bash
uv run --offline --no-project python - <<'PY'
from itertools import product


def accumulate(readings):
    total = 0
    for i in range(1, len(readings)):
        total += readings[i] - readings[i - 1]
    return total


def endpoints(readings):
    return readings[-1] - readings[0] if readings else 0


values = (-10**16, -1, 0, 1, 10**16)
count = 0
for length in range(7):
    for row in product(values, repeat=length):
        readings = list(row)
        actual = accumulate(readings), endpoints(readings)
        if actual[0] != actual[1]:
            raise SystemExit(f"Integer mismatch on {row} -> {actual}")
        count += 1

sample = [1.0, 1e16, 0.0]
pair = accumulate(sample), endpoints(sample)
if count != 19531 or pair != (0.0, -1.0):
    raise SystemExit(f"Unexpected run {count=} {pair=}")
print(f"{count} integer lists agree. Float witness {pair}")
PY
```

Expected output

```text
19531 integer lists agree. Float witness (0.0, -1.0)
```

There are five choices per position and lengths zero through six, so the count is $1+5+25+125+625+3125+15625$. Agreement covers exactly that finite set. The general integer argument comes from the invariant above. The single floating-point mismatch refutes the corresponding universal claim.

## Plan the explanation study

1. Prepare new paired cases. Give the model the reference computation and the required behaviour. Keep expected verdicts and witnesses separate from its prompt.
2. Freeze the stock checkpoint, cases, decoding settings and budget as described in [OCKHAM-000](OCKHAM-000.md).
3. Ask for a proposed simplification or a reason to keep the original, the assumptions needed, and a test that could expose a mistake. Score the first response.
4. Check each answer independently. Record missed opportunities and invalid transformations separately. Preserve unanswered cases and timeouts.
5. Publish the run manifest, counts and representative failures. Mark this study as unrun until those records exist.

A model that always keeps the loop avoids invalid changes but misses the integer opportunity. A model that always takes the shortcut fails the floating-point case. Report how often it gets **both sides** of a pair right.
