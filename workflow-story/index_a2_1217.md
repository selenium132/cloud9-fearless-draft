# Workflow story, part 2: draft brief

Status: draft of 2026-12-17. Part 1 (`workflow-story/index.md`) covers the earlier tool in `web/`. This part covers `brief/`. The `brief/` code is not committed yet, so no commit links appear here; add them after the commit.

## What JetBrains tools did on this part (stated plainly)

One headless PyCharm inspection of `brief/`, run on 2026-12-17 after the four cycles below. No IDE window was opened, and Junie and Air have not been used. The `brief/` code itself was written and checked with a general-purpose AI coding assistant, Python 3.9 and 3.12, and a browser run by a test script.

JetBrains evidence that exists (3 items; each can be opened in the repository):

1. **Inspection result list for `brief/`, 2026-12-17.** PyCharm 2026.3.1, `inspect.sh` with the shared profile `.idea/inspectionProfiles/Fearless_Draft.xml`, over a clean copy of `brief/*.py`, `brief.sql` and the made-up demo page. 22 problems; raw XML in `inspection_results/2026-12-17_brief/`. By inspection: PyShadowingNames 9, PyUnresolvedReferences 5 (`None` members on `re.search` results and a dict lookup), PyTypeChecker 3, DuplicatedCode 2 (`coach_brief.py` 168-173 and 182-187), Grazie 1, PyRedundantParentheses 1, PyStringFormat 1. None of them is a wrong output; most are type-inference warnings on code that runs and passes its tests. Nothing was changed because of this run, and the 22 are listed unresolved.
2. **Shared `.idea/` folder.** `.idea/inspectionProfiles/Fearless_Draft.xml`, `misc.xml`, `modules.xml`, `runConfigurations/` are tracked and were used by item 1 without edits.
3. **Earlier inspection of `web/`, 2026-12-13.** 27 problems before, 6 after, with raw XML in `inspection_results/2026-12-13_before/` and `2026-12-13_after/` and the decisions in `JETBRAINS_INSPECTION_RESULTS.md`. This is the tool on the first part of the project, not on `brief/`.

Not captured: a test run from the IDE's run window, any screenshot of the IDE, and any Junie output. They are not claimed here.

## Cycles on `brief/` (design, build, fail, fix, verify)

| Cycle | Build | What failed or was found | Fix and check |
|---|---|---|---|
| 1. Extraction (12/15) | `extract_draft.py` reads the GRID event files into SQLite; first run: 1,741 games, 34,696 draft actions | A recount with a separate script found 7 actions from 5 games missing: the first bans of game 1 sit in an event that has no game state yet | The extractor now reads every event that has a state: 34,703 actions. The final state of all 1,741 games matched the database |
| 2. Brief page (12/15) | `coach_brief.py`: one HTML page per team, counts as n/N, share for other teams on the same dates | Three display errors with correct numbers: a top-3 cut hid ties; two rosters (113 games) were mixed; 44 games from invalid sessions were counted | Ties are kept; the default window is the current five players (FlyQuest: 47 games); invalid sessions are left out; each case has a test |
| 3. Public demo (12/16) | `make_demo_data.py` (made-up teams, no GRID rows) and `coach_brief_all.py` (team selector, one file, no server) | The demo footnote said "GRID esports data" and "Not endorsed by Riot Games" on made-up data; the usage line read "1 times" | `coach_brief.build(source=...)` prints "made-up" for the demo; plural fixed |
| 4. Tables against facts (12/16) | A games 3-5 pick table; a "Between game 2 and game 3" line | A leading fact named a champion (KestrelS) that was missing from the ban table; a fact with n=1 was shown as a pattern | The fact's champion is always added to its table; facts with n below 2 stay out of the lead and remain in the table |

Checks: `python3 brief/test_brief.py` prints `ok 3`, `test_coach_brief.py` prints `ok 2`, `test_demo.py` prints `ok demo` (Python 3.9, 2026-12-17). The demo was opened in headless Chromium at 1280 px and 390 px: six teams give six different pages, no horizontal overflow, no console error.

## Where each failure was caught

Cycles 1 and 2 were caught by counting the raw data a second time with a different script, not by an IDE. Cycles 3 and 4 were caught by a reviewer reading the rendered page. An IDE inspection would not have found any of the four. This is stated so the reader does not assume the IDE found them.

## Plan to put JetBrains tools on this part (not done)

1. (Run headless on 12/17, see above.) Decide which of the 22 problems to change, change them, and run the inspection again; record before and after as on 12/13.
2. Open `brief/coach_brief.py` in the IDE window and run `brief/test_*.py` from the run configurations (the existing configurations cover `web/` only).
3. Give Junie one scoped task (for example, a test for the `--us` option) when it is available. Keep the prompt, the diff and any failure in `AI_WORKFLOW_LOG.md`. Commit `.junie/` if it appears.
4. Take screenshots only of what happens: the inspection result list, the run window with the tests, and the `.idea` and `.junie` folders in the repository view. Save them under `workflow-story/shots/` with the date in the name.

Anything in this list that does not happen stays marked as not done.

## Sources

`AI_WORKFLOW_LOG.md`, `JETBRAINS_INSPECTION_RESULTS.md`, `workflow-story/index.md`, the test commands above.
