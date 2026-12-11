// Runs the Python search (fearless_search.py --json) and the JS port on the same seeded series; they must agree.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { planBaseline, planSearch, ROLES } from "./fearless_search.js";
const dir = fileURLToPath(new URL(".", import.meta.url));
const N = 25;
const fx = JSON.parse(execFileSync("python3", ["fearless_search.py", "--json", String(N)], { cwd: dir, maxBuffer: 1 << 28 }).toString());
assert.equal(fx.length, N);
let better = 0;
for (const f of fx) {
  const b = planBaseline(f.series), s = planSearch(f.series);
  assert.deepEqual(b.comfort, f.baseline, "baseline comfort seed " + f.seed);
  assert.deepEqual(b.picks, f.baselinePicks, "baseline picks seed " + f.seed);
  assert.deepEqual(b.objective, f.baselineObjective, "baseline objective seed " + f.seed);
  assert.deepEqual(s.comfort, f.search, "search plan seed " + f.seed);
  assert.deepEqual(s.picks, f.searchPicks, "search picks seed " + f.seed);
  assert.deepEqual(s.objective, f.objective, "search objective seed " + f.seed);
  for (const r of ROLES) assert.equal(s.picks[r].length, f.series.games);
  if (s.objective[0] > b.objective[0] || s.objective[1] > b.objective[1]) better++;
}
console.log(`ok: JS matches Python on ${N} seeds (search better than baseline on ${better})`);
