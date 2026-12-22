// Recompute from the question itself. Do not read the expected answer or pair ID.
export function reference({question, family, category}) {
  const numbers = question.match(/-?\d+/g)?.map(Number) ?? [];
  const [a,b,c,d,e] = numbers;

  if (question.endsWith("Answer 1 for yes or 0 for no.")) {
    switch (family) {
      case "identity": return Number(a === b);
      case "fanout": return Number(c % 2 === 0);
      case "cache": return Number(question.includes("sum of all entries"));
      case "mirror": return Number(a === -b);
      case "prefix": return Number(question.includes("are immutable"));
    }
  }
  switch (category + "/" + family) {
    case "opt/identity": return a*b;
    case "opt/fanout": return (a-1)*Math.max(0,b-c);
    case "opt/cache": return new Set(numbers).size;
    case "opt/mirror": return b+1;
    case "opt/prefix": return b*c + a-c;

    case "invariant/identity": return a+c*d;
    case "invariant/fanout": {
      const sum = (c-d+e)*(a%2 ? -1 : 1);
      // An odd starting index can turn exact integer cancellation into -0.
      return sum === 0 ? 0 : sum;
    }
    case "invariant/cache": return b-1;
    case "invariant/mirror": return -b;
    case "invariant/prefix": return b;

    case "transfer/displacement": return numbers.at(-1)-a;
    case "transfer/conservation": return a*b-d;
    case "transfer/pairing": return a*(a-1)/2;
    case "transfer/batching": return Math.ceil(b/a);
    case "transfer/period": return (d+e*numbers[5])%a;

    case "minimal/read": case "minimal/tree": return 0;
    case "minimal/comparisons": return a-1;
    case "minimal/output": return a;
    case "minimal/bits": return Math.ceil(Math.log2(a));

    case "counterexample/division": return b-1;
    case "counterexample/wrap": return 2**a-1;
    case "counterexample/clamp": case "counterexample/rounding": return a+1;
    case "counterexample/parity": return a;

    case "general/time": return (a+d)%24;
    case "general/ordering": return numbers.sort((x,y) => x-y)[2];
    case "general/logic": return b+1;
    case "general/arithmetic": return a*b-c;
    case "general/intervals": return Math.floor(b/3)-Math.floor((a-1)/3);
    default: throw new Error("Unknown question: "+question);
  }
}
