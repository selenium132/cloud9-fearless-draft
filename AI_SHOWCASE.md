# How AI and JetBrains tools were used

Project: What's Left, a Fearless draft board (category 2). Pen name author.

## The short version (2026-12-22)

| Tool | Used? | For what |
|---|---|---|
| PyCharm 2026.3.2, in its window | Yes, on 12/22 and 12/23 | Inspect Code on the whole project, fixes to the board's Python, a new test file, the pytest and Node.js runners, one debugger session, later the draft replay, and a syntax error found and fixed in the new file `plans.py`. On 12/23, tests and inspection of the redrawn board, with one quick fix. |
| PyCharm, command line | Yes, on 12/13 and 12/17 | Code inspection of the earlier parts (`web/`, `brief/coach_brief*.py`, `make_demo_data.py`, `extract_draft.py`). |
| Junie, JetBrains Air, WebStorm | No | Not used on any part. |
| General AI coding assistant | Yes | Wrote most of the code and text under the author's direction, and drove the PyCharm window on 12/22. |

The board was written on 12/22 with the general assistant. PyCharm was used on it afterwards, to check, fix and test it. Later the same day the list of likely first bans (`brief/bans.py`), the tables behind the shown percentages (`brief/calibrate.py`) and their tests were added with the general assistant outside the IDE, and so was the later comparison of one table with two; the session below does not cover them. The one-table comparison and `next_pick.py`'s old formula were later replaced by `pick_model.py` and `replay.py`, also written with the general assistant outside the IDE. The replay and the board tests were then run from PyCharm ([record](inspection_results/2026-12-22_replay/SUMMARY.md)).

The comparison of a pick with a ban (`brief/plans.py`, `ahead()` in `board_logic.js`) was also written outside the IDE. Its first run in PyCharm failed: the editor marked two lines that Python 3.10 cannot read, although the README promises 3.9. They were fixed in the editor and the 13 board tests passed there ([record](inspection_results/2026-12-22_next_game/SUMMARY.md)).

![PyCharm marks two lines of plans.py](inspection_results/2026-12-22_next_game/02_marked_lines.png)

On 12/23 the page was redrawn as a draft board (`board.html`, `board_view.js`, `series_strip.js`) with the general assistant, outside the IDE. It was then opened in PyCharm: the 13 board tests and the new `test_series_strip.mjs` passed in the IDE's runners. In `board_view.js` the inspection marked a redundant variable, and the "Inline variable" quick fix removed it. The other marks were left: CSS inside JavaScript text and method types the IDE could not work out ([record](inspection_results/2026-12-23_board/SUMMARY.md)).

![PyCharm offers to inline a redundant variable in board_view.js](inspection_results/2026-12-23_board/02_quick_fix.png)

The 12/22 session ran on a Linux display without a person at the screen: the AI agent worked the IDE with mouse and keyboard. The IDE started a Pro trial by itself, without a login.

## The board in PyCharm (2026-12-22)

| Inspect Code, project profile, spelling and grammar not counted | Before | After |
|---|---|---|
| Warnings | 15 | 9 |
| Weak warnings | 18 | 15 |

- Rename refactoring in `build_board.py` for names that shadowed outer ones.
- Return types on `collect` and `draft_rows`.
- A new `brief/test_board_logic.mjs` that calls `board`, `goneGames`, `seats` and `toTake` directly.
- The five tests in `test_board.py` passed in the IDE's runner.
- A breakpoint in `next_pick.weigh` showed that, of three games dated 1, 9 and 10 January with a cut-off of 9 January, only the first was counted.

The inspection did not find a wrong result on the board. The remaining warnings were left, with reasons, in [the session summary](inspection_results/2026-12-22_ide/SUMMARY.md). Screens and raw XML are in the same folder.

![A debugger stop in PyCharm, with the three made-up games and the counted result](inspection_results/2026-12-22_ide/screens/06_debugger.png)

## Problems on the board, and how they were found

1. **A result that was too good.** The first check said the board caught 39% of picks and a plain role list 15%. The role list was broken: roles were read from the roster order, and some teams are listed differently. After inferring roles, the role list reached 44% and the gain shrank to one point. That version reported the one point. The model was later rebuilt to count picks per open chance, and is now 6.7 points ahead of the role list once the first six bans are in. Counting picks per open chance without knowing the opponent comes within 1.5 points of it, and in games 3 to 5 it does as well. The page says so.
2. **Players without history.** With a fixed 30-day window, Team Liquid's five players had no games before their September series. Older games now count with a falling weight.
3. **Lost entries.** A second AI reviewer was told to use the page like an analyst and break it. It found that going back one game erased 13 entered picks, that Enter in game 1 filed a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. All three were changed. The same reviewer then ran the steps again and found that the advice ignored picks and bans already made in the current game; that was changed too.
4. **A check that knew too much.** A reviewer from another AI company's model recounted the percentages and found that names banned afterwards had been dropped from the check, and that roles were inferred from later games too. `brief/replay.py` now plays each draft back in order and counts every name shown. The reviewer then checked the new version too, and found that the champion list still held later releases, that a what-if pick was added on top of the real ones, and that a simpler list came close to the board. The first two were fixed; the third is shown on the page. A third round found that the record was shown for drafts typed in an impossible order, that loading the real bans mixed them with typed ones, and that the copied plan named picks for a player who had already picked. All three were changed.

The record of the first version (`web/`), as written on 2026-12-13, is in [AI_SHOWCASE_v1.md](AI_SHOWCASE_v1.md).
