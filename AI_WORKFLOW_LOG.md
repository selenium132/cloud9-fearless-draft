# AI workflow log

Purpose: raw record for the bonus entry ("Best AI-Powered Workflow Story"). Judged on how clearly and completely the use of JetBrains IDEs, Junie or Air is shown (Rules). Each entry: time, tool, input, output diff, failure and fix. Facts only.

## 2026-12-05
- Tool: a general-purpose AI coding assistant (not a JetBrains tool) + Node 23 + the existing draft_state.js skeleton. JetBrains tools: not yet used (trial codes not yet confirmed; WebStorm/Junie sessions start after that).
- Input: the Fearless Draft state machine written 12/4 (`web/draft_state.js`, ES module, no tests).
- Check: ran it under Node; found `.js` with `export` fails without `"type":"module"`.
- Output diff: added `web/package.json` (`type: module`); `endGame` now rejects an unfinished draft (step < 20) and a game past `bestOf`; added `poolSize(s)` (unlocked pool count for the shrinking-pool display); added `web/test_draft.mjs` (pick lock, ban not locked, locked champion rejected, pool 60→50→40→30→20→10 over 5 games, tendency count). Previous version kept as `web/draft_state_v1_1204.js.txt`.
- Failure and fix: none in the logic; the module-type gap and the missing completeness guard were the two fixes. Test result: passed.
- Data: found the GRID starter data is a public repository (no registration page); sparse-cloned the `lol` and `meta` folders outside the project (license forbids committing it). Inspected one match file to confirm pick/ban event fields.

## To record when JetBrains tools start (rule: only what really happened)
- IDE used, Junie/Air prompts (verbatim), the diff each produced, what failed, how it was fixed; keep screenshots of `.idea` / `.junie` folders committed to the repo.

## 2026-12-05 (depletion alert)
- Tool: general-purpose AI coding assistant (not a JetBrains tool). Added `depletionAlert`, `banPriority`, `loadSeriesJson`, `web/fixtures_synth.mjs` and tests. `node web/test_draft.mjs` passed on the first run; no failure occurred in this cycle (nothing to record as fail-fix).

## 2026-12-07
- Tools: general-purpose AI coding assistant (not a JetBrains tool). JetBrains IDE / Junie / Air: not used in this cycle; nothing to record.
- Added `web/role_pools_build.py`, `web/ROLEPOOLS.md`, `web/alert_view.html/.js`. `node web/test_draft.mjs` passed. Ran the script once on the local GRID clone (3477 team-games).

## 2026-12-07 (evening)
- Tools: general-purpose AI coding assistant (not a JetBrains tool). JetBrains IDE / Junie / Air: not used today; nothing to record.
- Added `opts.lockRule` ("pick" default, "pickban") to `newSeries`; tests added; `node web/test_draft.mjs` passed on the first run. Previous version: `web/draft_state_v2_1207.js.txt`.

## 2026-12-10
- Tools: general-purpose AI coding assistant (not a JetBrains tool). JetBrains IDE / Junie / Air: not used; nothing to record.
- Added `web/tendency_report.js` and `web/test_tendency.mjs` (per-game pick/ban counts as n/N, low-sample flag, locked favorites). Both test files passed on the first run.

## 2026-12-11
- Tools: general-purpose AI coding assistant (not a JetBrains tool). JetBrains IDE / Junie / Air: not used; nothing to record.
- Input: outside-review scores 12/10 (implementation 4, Design 3, Impact 3, Idea 5). Impact was addressed with a synthetic benchmark.
- Output: `web/bench_fearless.mjs`, `web/BENCH.md`, README section. First version counted every skipped plan entry (19,630 "attempts" per 100 series), which inflated the baseline; changed to one event per step when the first planned champion is unavailable (4954). A second change added a ban filter on alerted roles; it did not change role exhaustion.
- Check: `node web/test_draft.mjs`, `node web/test_tendency.mjs` passed; the benchmark output was identical on a second run.

## 2026-12-13 (first JetBrains tool use: PyCharm headless inspection)
- Tool: PyCharm 2026.3.1 (build PY-263.8311.194), `inspect.sh`, headless. No sign-in, no Junie, no Air, no AI feature of the IDE. A general-purpose AI coding assistant wrote the profile and made the code changes below.
- Input (command, verbatim pattern): `/Applications/PyCharm.app/Contents/bin/inspect.sh <project> <project>/.idea/inspectionProfiles/Fearless_Draft.xml <output> -v2`. Profile: `.idea/inspectionProfiles/Fearless_Draft.xml`.
- Output: run 2 (baseline) 27 problems: 6 missing form labels, 1 parameter-type mismatch, 2 unused variables, 3 `process` unresolved, 9 style, 6 false positives. Raw XML: `inspection_results/2026-12-13_before/`.
- What changed: `web/alert_view.html` (labels), `web/fearless_search.js` (JSDoc), `web/test_draft.mjs` and `web/bench_fearless.mjs` (unused variables, `process` import), `web/role_pools_build.py`, `web/test_fearless_rank.py`, `web/fearless_search.py` (style), `README.md` and `web/BENCH.md` (wording). Run 3 (after the changes): 6 problems, all false positives. Raw XML: `inspection_results/2026-12-13_after/`.
- Test result: all six test files pass; `node web/bench_fearless.mjs 100` prints the same numbers as before (4954 vs 0; 457 vs 881; 248 and 248).
- Failure and fix: the first inspection run (112 results) was mostly unresolved Python built-ins because the interpreter was not indexed yet. It was discarded after the interpreter was indexed. The run configurations in `.idea/runConfigurations/` were written by hand and were not executed from the IDE.
- Evidence file in repo: `JETBRAINS_INSPECTION_RESULTS.md`.
