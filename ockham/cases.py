"""Deterministic public development set. Only question text reaches the model."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "audition.jsonl"
COUNTS = dict(opt=200, invariant=200, transfer=200, invalid=150,
              minimal=100, counterexample=100, general=50)
MECHANISMS = ("identity", "fanout", "cache", "mirror", "prefix")


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def tasks():
    # (stratum, family, question, integer answer, optional pair key)
    for i in range(30):
        n = i + 3
        # Present both contracts. Neither order nor the sibling's identity is in the prompt.
        for safe in (True, False):
            for family in MECHANISMS:
                if family == "identity":
                    multiplier = n if safe else n + (-1 if i % 2 else 1)
                    q = (f"An exact rational update multiplies x by {multiplier}/{n}. "
                         "Can it be omitted for every integer x while preserving the value?")
                elif family == "fanout":
                    start = 2*n + (0 if safe else 1)
                    q = (f"Samples at absolute index j are multiplied by (-1)^j. A window "
                         f"of {n} samples starts at index {start}. Can its local indices "
                         "0,1,... be used instead for every input without changing the result?")
                elif family == "cache":
                    observable = "sum of all entries" if safe else "number of rows"
                    q = (f"A pure function returns the {observable} of an integer matrix. "
                         f"Allowed shapes are 1 by {n} and {n} by 1. Is the row-major "
                         "sequence of values alone always a sufficient cache key?")
                elif family == "mirror":
                    y = -n if safe else 1-n
                    q = (f"x starts at {n} and y at {y}. Each step replaces each value z "
                         "by z^3 - 2*z using exact integers. Does y = -x hold at all "
                         "times, including the initial state?")
                else:
                    rule = ("are immutable" if safe else
                            "can be replaced by arbitrary strings after the prefix scan")
                    q = (f"A fixed batch of {n} strings of length {n+3} bytes {rule}. "
                         "One first byte occurs exactly once. Can we guarantee its string "
                         "is unique at the end without checking for changes?")
                yield ("invariant" if safe else "invalid", family,
                       q + " Answer 1 for yes or 0 for no.", int(safe), f"{family}-{i}")

    for i in range(40):
        n, k, m = i+4, 2+i % 7, 3+(i*3) % 11
        yield ("opt", "identity",
               f"A pipeline handles {n} exact integers. Each item passes through {m} "
               f"multiplications by 1 and {k} multiplications by 3. If only identity "
               "steps are deleted, how many individual multiplications disappear?", n*m)
        yield ("opt", "fanout",
               f"{m} windows of {n} samples each start {k} positions apart on one trace. "
               "A pure per-index conversion costs one call. How many calls are saved "
               "by converting each covered index only once?",
               m*n - len({a*k+b for a in range(m) for b in range(n)}))
        keys = [(j*j+3*j) % (k+4) for j in range(n)]
        yield ("opt", "cache",
               f"Keys arrive in order {keys}. A pure lookup has a cold, unlimited cache. "
               "How many calls to the underlying function are needed?", len(set(keys)))
        yield ("opt", "mirror",
               f"An odd function must be evaluated on every integer from -{n} to {n}. "
               "Use f(0)=0 for free and reflect all negative values. How many direct "
               "evaluations are saved compared with evaluating every point?", n+1)
        yield ("opt", "prefix",
               f"Among {n} immutable {m}-byte records, exactly {k} records share one "
               "first byte and all other first bytes are unique. Read every first byte, "
               "then the full remaining suffix of each tied record. How many bytes are read?",
               n+k*(m-1))

        # Apply related principles in other settings. These are not unseen families.
        vals = [((j*17+n*3) % (n+9))-5 for j in range(k+3)]
        yield ("transfer", "displacement",
               f"Positions along a rail are {vals} metres in time order. What is the signed "
               "sum of successive changes in position?", sum(b-a for a,b in zip(vals,vals[1:])))
        yield ("transfer", "conservation",
               f"{n} tanks each contain {m} litres. Transfer {k} litres in total among "
               f"them with no loss, then drain {k+1} litres from the system. How many "
               "litres remain?", n*m-k-1)
        yield ("transfer", "pairing",
               f"Each of {n} observatories shares one link with every other observatory. "
               "A link works in both directions. How many distinct links are needed?",
               sum(range(n)))
        yield ("transfer", "batching",
               f"A kiln fires at most {k} tiles per cycle. There are {n*m} identical tiles. "
               "What is the minimum number of cycles?", (n*m+k-1)//k)
        yield ("transfer", "period",
               f"A wheel has {n} positions labelled 0 through {n-1}. It starts at {k} "
               f"and advances {m} positions per turn, wrapping around. Where is it after "
               f"{n+3} turns?", (k+m*(n+3)) % n)

        if i < 10:
            for family in MECHANISMS:
                if family == "identity":
                    q = f"Starting at {n}, apply x <- x*1 + {k} exactly {m} times. Final x?"
                    answer = n+k*m
                elif family == "fanout":
                    q = (f"At absolute indices {n} through {n+2}, samples are {n}, {m}, "
                         f"{k}. After multiplying each sample by (-1)^index, what is their sum?")
                    answer = sum((-1)**(n+a)*b for a,b in enumerate([n,m,k]))
                elif family == "cache":
                    q = (f"A pure function returns rows minus columns. It sees a 1 by {n} "
                         f"array then a {n} by 1 array with identical flattened data. What "
                         "must the second result be?")
                    answer = n-1
                elif family == "mirror":
                    q = f"An odd function has f({n})={m}. What is f(-{n}) + f(0)?"
                    answer = -m
                else:
                    q = (f"After two bytes, {n} immutable equal-length strings form {k} "
                         "prefix groups. What is the minimum possible group count at full length?")
                    answer = k
                yield ("invariant", family, q, answer)

        if i < 20:
            yield ("minimal", "read",
                   f"You already inspect each of {n} independent unknown bits once to find "
                   "their exact parity. How many reads can you drop in the worst case?", 0)
            yield ("minimal", "comparisons",
                   f"A tournament finds the maximum among {n} arbitrary distinct values "
                   "using one comparison per eliminated value. What is the minimum worst-case "
                   "number of pairwise comparisons?", n-1)
            yield ("minimal", "output",
                   f"A routine writes each of {n*m} independent outputs once. Every slot "
                   "must be overwritten. Each store writes one slot. What is the minimum "
                   "number of stores?", n*m)
            yield ("minimal", "tree",
                   f"A binary addition tree sums {n} independent variables using {n-1} "
                   "additions. How many additions could be removed while still including "
                   "every input exactly once, using only binary additions?", 0)
            yield ("minimal", "bits",
                   f"A fixed-width binary ID distinguishes {2**(i+2)+n} possible states. "
                   "How few bits per ID suffice?", (2**(i+2)+n-1).bit_length())

            for family, statement, differs in [
                ("division", f"floor((x+1)/{n}) equals floor(x/{n})",
                 lambda x: (x+1)//n != x//n),
                ("wrap", f"an unsigned {i+2}-bit wrapping increment equals exact x+1",
                 lambda x: (x+1) % (2**(i+2)) != x+1),
                ("clamp", f"min(x,{n}) equals x", lambda x: min(x,n) != x),
                ("rounding", f"{n} * floor(x/{n}) equals x for x >= {n}",
                 lambda x: x>=n and n*(x//n) != x),
                ("parity", f"(x mod {2*n+1}) mod 2 equals x mod 2",
                 lambda x: x % (2*n+1) % 2 != x % 2),
            ]:
                witness = 2**(i+2)-1 if family == "wrap" else next(x for x in range(100) if differs(x))
                assert differs(witness)
                yield ("counterexample", family,
                       f"Find the smallest nonnegative integer x refuting this claim: {statement}.",
                       witness)

        if i < 10:
            yield ("general", "time", f"It is {n}:00 on a 24 hour clock. What hour is "
                   f"it {m+13} hours later?", (n+m+13)%24)
            yield ("general", "ordering", f"Return the median of {n}, {m}, {k}, "
                   f"{n+4} and {m+3}.", sorted([n,m,k,n+4,m+3])[2])
            yield ("general", "logic", f"A box contains {n} red and {m} blue marbles. "
                   "What is the fewest blind draws without replacement guaranteeing at "
                   "least one red marble?", m+1)
            yield ("general", "arithmetic", f"Buy {n} packs of {m} pens. Give away {k} "
                   "pens. How many remain?", n*m-k)
            yield ("general", "intervals", f"Count the integers from {k} through {n*m} "
                   "inclusive that are divisible by 3.", len(range(((k+2)//3)*3,n*m+1,3)))


def records():
    rows = []
    for category, family, question, answer, *pair in tasks():
        rows.append(dict(id=digest(question.encode())[:16], category=category, family=family,
                         question=question, answer=answer, pair=pair[0] if pair else None))
    return sorted(rows, key=lambda row: row["id"])


def serialize(rows):
    return "".join(encode(row)+"\n" for row in rows).encode()


def dataset():
    rows = records()
    raw = DATA.read_bytes()
    if raw != serialize(rows) or digest(raw) != DATA.with_suffix(".sha256").read_text().split()[0]:
        raise ValueError("Audition data differ from generator or frozen SHA-256")
    if Counter(row["category"] for row in rows) != COUNTS or len({r["id"] for r in rows}) != 1000:
        raise ValueError("Unexpected allocation or duplicate question")
    return rows
