import {expect, test} from "bun:test";
import {reference} from "./reference.mjs";

test("independent reading of every audition question", async () => {
  const text = await Bun.file(new URL("../data/audition.jsonl", import.meta.url)).text();
  const rows = text.trimEnd().split("\n").map(JSON.parse);
  expect(rows.length).toBe(1000);
  for (const row of rows) {
    expect(reference(row), row.question).toBe(row.answer);
  }
});
