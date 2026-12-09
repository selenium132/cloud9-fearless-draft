# AI workflow log (Cloud9 x JetBrains hackathon, Category 2)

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
