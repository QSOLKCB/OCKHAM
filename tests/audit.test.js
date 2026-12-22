import {expect, test} from "bun:test";
import {reference} from "./reference.mjs";

test("odd-index fanout cancellation returns positive integer zero", () => {
  for (const question of [
    "At absolute indices 11 through 13, samples are 11, 13, 2.",
    "At absolute indices 7 through 9, samples are 7, 12, 5.",
  ]) {
    expect(reference({category: "invariant", family: "fanout", question})).toBe(0);
  }
});

test("independent reading of every audition question", async () => {
  const text = await Bun.file(new URL("../data/audition.jsonl", import.meta.url)).text();
  const rows = text.trimEnd().split("\n").map(JSON.parse);
  expect(rows.length).toBe(1000);
  for (const row of rows) {
    expect(reference(row), row.question).toBe(row.answer);
  }
});
