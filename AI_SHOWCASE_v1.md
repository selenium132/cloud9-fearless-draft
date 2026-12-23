# Record of the first version

Project: a Fearless Draft organizer with a champion-pool depletion alert (Category 2, League of Legends). Author: pen name only.

## Status of JetBrains tool use (stated plainly)

As of 2026-12-13, **one JetBrains tool has been used: PyCharm 2026.3.1, as a headless code inspector** (`inspect.sh`, no IDE window). It checked the Python, JavaScript and HTML files, reported 27 problems, and 21 were changed (details and the 6 left alone: `JETBRAINS_INSPECTION_RESULTS.md`). **Junie and Air have not been used, WebStorm was not used, and no IDE window was opened.** Apart from that inspection, every change was made with a general-purpose AI coding assistant and Node 23. This file records only what happened.

## What was built and tested (facts from the project log)

- `web/draft_state.js`: Fearless Draft state machine. 20 actions per game in fixed order. Picked champions are locked for the rest of the series; bans are not (default). Option `lockRule: "pickban"` also locks banned champions, because the contest text does not say which rule applies.
- `depletionAlert`: remaining champions per role and the roles at or below a threshold. `banPriority`: bans ordered by scarcity of the role, then strength.
- `web/role_pools_build.py`: builds per-role champion pools from the public GRID starter data, which each user clones on their own. The data is not in this repository (license).
- `web/alert_view.html/.js`: a small page that shows the alert table and ban priority for a chosen number of games played, plus a Live draft panel (turn label, Act, Undo, winner buttons, series score). The panel was driven end to end in headless Chromium on 2026-12-11 (3 actions, undo, 20 actions, winner, a 3-0 series); that run found that Act stayed enabled after the series ended, which was fixed.
- Tests: `node web/test_draft.mjs` passes. It covers pick lock, ban not locked, locked champion rejected, pool size 60, 50, 40, 30, 20, 10 over five games, tendency counts, alerts, and the lock-rule option.
- One run of the pool builder on the local GRID clone: 3,477 team-games, Top 93, Jungle 88, Mid 93, Bot 89, Support 83 champions with at least 5 games.

## Problems found and fixed

- An ES module with `export` failed under Node until `package.json` set `"type": "module"`.
- `endGame` accepted an unfinished draft and a game past `bestOf`; both are now rejected.
- A planned data source (`characters.csv`) has no role column; roles are taken from the five-player order in `rosters.csv`. That order is checked on one match only and is not verified across all matches.

## What the PyCharm inspection did (2026-12-13)

- Command: `inspect.sh <project> .idea/inspectionProfiles/Fearless_Draft.xml <output> -v2`, run on a clean copy of the tracked files plus `.idea/`.
- Run 1 gave 112 results, 81 of them unresolved Python built-ins because the interpreter was not indexed yet; it was discarded. Run 2 (baseline): 27 problems. Run 3 (after the changes): 6 problems, all false positives.
- Real defects found: 6 form controls without a label in `web/alert_view.html` (all 8 controls are now labeled), an undocumented parameter type of `makeSyntheticSeries` (JSDoc added), and 2 unused variables (removed). The other 12 changed findings were an explicit `process` import (3) and style cleanups (9); 6 findings were false positives and were not changed. No wrong output or logic error was found.
- After the changes all six test files pass and the benchmark prints the same numbers as `web/BENCH.md`.
- Committed evidence: `.idea/` (inspection profile, project files, run configurations), `inspection_results/`, `JETBRAINS_INSPECTION_RESULTS.md`.
- Not shown by this: the run configurations were written by hand and not executed from the IDE.

## Next steps (not done yet)

1. Run Junie on a scoped task, for example adding the lock-rule switch to the unit tests, and keep the prompt, the diff, and any failure in `AI_WORKFLOW_LOG.md`.
2. Try Air on a second small task and commit `.junie` / `.air` files if they are created.
3. Open the project in the IDE window and run the run configurations from there (needs an interactive session).
4. Update this file with what each tool actually did. Anything not done stays marked as not done.

## Tool-by-tool status (as of 2026-12-13)

| Tool | Used? | Evidence in repo |
|---|---|---|
| WebStorm | No | none |
| PyCharm | Yes, headless inspection only (no IDE window, no Junie, no AI feature) | `.idea/`, `inspection_results/`, `JETBRAINS_INSPECTION_RESULTS.md`, `AI_WORKFLOW_LOG.md` entry of 2026-12-13 |
| Junie | No | none (`.junie` not committed) |
| Air | No | none (`.air` not committed) |
| General-purpose AI assistant + Node 23 | Yes | commit history, `AI_WORKFLOW_LOG.md`, `web/BENCH.md` (synthetic benchmark, reproducible with a fixed seed) |

A row changes to "Yes" only after the tool was run and its prompt, diff or failure is in `AI_WORKFLOW_LOG.md`.
