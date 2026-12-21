# Methodology: the brief

## Question

In a Fearless series no champion is picked twice, so games 3-5 are drafted from what is left. Does a team's past games 3-5 pick table help a coach predict what that team picks in games 3-5 of its next series?

## What the tool does

`coach_brief.py` reads a SQLite file made by `extract_draft.py` from the GRID session files. For one opponent it writes one HTML page: their first three bans, what opponents ban against them, what they pick in games 1-2 and in games 3-5, and each player's champion pool. Every count is shown as n/N. By default only games played by the opponent's latest five players count. Sessions GRID marked invalid are left out. `coach_brief_all.py` puts several teams on one page with a selector.

## Data

728 valid series and 1,697 valid games from the GRID starter data, 34,703 draft actions. The count was redone from the raw files on 2026-12-16: no champion repeats inside a series. The raw data and every page built from it stay outside the repository because of the data license. The demo in `brief/demo/` uses made-up teams, players and champion names made by `make_demo_data.py`.

## Backtest (2026-12-17)

Script `backtest_1217.py`, result `backtest_1217.md`. The per-row output carries GRID ids and is not in this repository.

- Series are sorted by the start of their first game. The oldest 509 (70%) are history; the newest 219 are scored.
- A scored unit is one team in one series with games 1 and 2 and at least one game 3-5: 196 units.
- For each unit the list is the team's top k champions in games 3-5 of its history, after dropping every champion either team picked in games 1-2 of that series.
- Score: share of the k champions the team picked in games 3-5. Baseline: the same list built from all teams.
- Difference: mean of per-unit differences, 95% bootstrap interval, 5,000 resamples, seed 1217.

Result: the team table did not beat the league-wide list. For k=3 the team list scored 0.109 and the league list 0.151 (difference -0.043, interval -0.075 to -0.012). For k=5, 0.115 against 0.143 (-0.028, -0.051 to -0.004). For teams with at least 30 history picks (169 units) there was no difference (k=3: -0.028, -0.063 to +0.008). For the "picked only in games 3-5" line of the brief (143 units) the hit rate was 0.059 against 0.186.

So the page presents games 3-5 as a record of what a team has done. The backtest does not support using it as a forecast.

Not done: bans are not scored; one time split only; team history is not limited to the latest roster as the page is.

## Code checks

- `test_brief.py` (3 checks), `test_coach_brief.py` (2), `test_demo.py` (1): all pass on Python 3.9. They use made-up data only.
- Mistakes found by recounting and viewing, not by the IDE: seven missing draft actions in the extraction (fixed, 34,703 now), three display errors, a demo footer that credited made-up data to GRID, a summary line that named a champion missing from its table.
- A headless browser run of the demo page at 1280 and 390 px width: the selector changes the page for all 6 teams, no console errors, no horizontal overflow.

## PyCharm inspection

PyCharm 2026.3.1 ran its inspector headless (`inspect.sh`, profile `.idea/inspectionProfiles/Fearless_Draft.xml`) over a clean copy of the tracked files. Counts are unique findings (file, line, text) in the brief/ code, not counting `backtest_1217.py`, which did not exist at the first run.

| Run | Findings in brief/ |
|---|---|
| 2026-12-17 before | 20 (raw output `inspection_results/2026-12-17_brief/`) |
| 2026-12-17 after | 5 (raw output `inspection_results/2026-12-17_brief_after/`) |

Fixed: 9 shadowed names, 1 redundant parentheses, 2 float-versus-int type warnings, 1 possibly missing value, 2 unchecked regex matches. Left: 2 duplicated-code notes, 1 wording note on a docstring, 1 format-spec warning that comes from the IDE's type guess, 1 type warning in `extract_draft.py`. None changed program output: the three test files pass before and after, and the demo page built after the change matches the earlier one except for the one line described below.

`backtest_1217.py` was inspected in the second run and has 12 findings (10 shadowed names, one list-literal note, one PEP 8 spacing note). They are not fixed, so the script that produced `backtest_1217.md` stays as it was run.

One page line changed. The old text under the brief told the coach to choose bans from the games 3-5 table. The backtest shows no gain from that, so the line now says the table is a record and did not beat the league-wide order in a held-out test.

## Not collected

- Inspection or tests run inside an open IDE window, and screenshots of them: only the headless runs exist.
- Any use of Junie or Air on brief/: none.
- Use of the brief by a real team or coach.
- A hosted demo URL and the demo video: not published.
