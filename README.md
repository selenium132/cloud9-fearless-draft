# What's Left: a Fearless draft board

In a Fearless series, a champion picked once cannot be picked again by either team. By game 3, twenty are gone, and the notes a coach made before the series no longer match what the opponent can play. This page answers one question between games: **what will they pick now, and do we ban it or take it ourselves?**

**[Open the board](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/)** (runs in the browser; real Cloud9 series from the hackathon data)

Built for the Cloud9 x JetBrains hackathon, category 2 (League of Legends draft preparation).

![The board before game 3 against LYON: three likely picks with a suggestion for each, and the reasons beside them](brief/demo/board_shot.png)

## How a coach uses it

1. Choose the opponent and the game. The page lists the three champions the opponent is most likely to pick among those still open, and who would pick each.
2. It names one to take and two to ban. A pick removes the champion for the rest of the series; a ban lasts one game. The one to take is the champion a player on your side has played most, with recent games counting more. Once a player has picked, or the bans are used up, the suggestion changes.
3. Click a champion to see where the number comes from: the player's own games, the date of the last one, what the role has been playing across all teams, and what to expect if it is gone.
4. Ban something and the list changes. Lower down, the page lists five champions the opponent is likely to ban first. Type a pick or a ban as it happens. Copy the plan as text for the draft room.
5. For a series that has been played, press "Show the real picks" and see where the board was wrong.

## How good are the numbers?

Checked on the newest 219 of 728 series, using only games from before each series.

**Player picks.**

| | Board | Same board without knowing the opponent |
|---|---|---|
| A pick was among the three names shown for that player | 46.0% | 44.9% |
| The same, once the bans of that game are known | 56.5% | 56.0% |

Knowing the opponent adds about one point over a list of what each role is playing.

**Likely first bans.** Share of a team's first three bans that were in a list of five names (1,012 team-games).

| The team's own last 20 games | All teams' recent bans | Both mixed (on the page now) |
|---|---|---|
| 36.9% | 46.5% | 48.4% |

The mixed list is 11.6 points above the team's own record (95% interval 9.5 to 13.6) and 1.9 points above the all-team list (0.5 to 3.4; in games 3-5 it is 1.7 points, -0.5 to 3.8, which includes zero). So most of the gain comes from looking at what everyone bans, and knowing the team adds about two points.

**Percentages.** The number shown is read from a table of how often such a score came true in older series (series 365 to 509). The table does not change the order of the names. Before a ban is entered, the large numbers now match what happened; once bans are entered they run high.

| Large number shown | Before any ban: picked (cases) | Bans entered: picked (cases) |
|---|---|---|
| 20-25% | 24% (471) | 20% (193) |
| 25-30% | 26% (565) | 24% (555), too high |
| 30-35% | 34% (655) | 29% (989), too high |
| 35-40% | 32% (245) | 33% (717), too high |
| 40% and up | 40% (77) | 35% (580), too high |

For one player's percentage it is the same picture: before a ban, within about 3 points up to 35% (6 points high at 35-40%); with bans entered, 2 to 8 points high from 10% up. That second case is worse than the uncorrected numbers between 10% and 35%, where those were already close; above 40% the correction helps (shown 42%, picked 34%; before, shown 46%, picked 32%). One table is used for both states of the page.

A separate table for each state was tried afterwards. The newest series had already been seen, so the choice was made on series 365 to 509 only: fitted on the first 72, compared on the next 73. For the large numbers, two tables did not beat one (Brier score 0.23313 against 0.23310, mean band gap 7.57% against 7.09%), so the page is unchanged. For a player's three names they did better (band gap 2.31% against 3.80%), but the rule, written before the run, asked for both. All bands: `python3 calibrate.py draft.sqlite`; the comparison: add `--choose`.

It does not estimate win rate, and no working coach has used it yet. The use of the board is keeping up with what is gone and showing the reasons, more than out-guessing the league. Method, settings and intervals: [METHODOLOGY_board.md](brief/METHODOLOGY_board.md).

## Run it for another team

The hackathon data is not in this repository. With your own copy:

    cd brief
    python3 extract_draft.py <data folder> draft.sqlite
    python3 build_board.py draft.sqlite board.html --us TEAM_ID --next OPPONENT_ID

The result is one HTML file that works without a network. Python 3.9 or later, no packages (`zstd` for the extraction).

## Checks

    cd brief
    python3 test_board.py                     # locks, no look-ahead, JavaScript equal to Python
    node test_board_logic.mjs                 # the page's functions on their own
    python3 next_pick.py draft.sqlite         # first table
    python3 board_check.py draft.sqlite       # pick tables
    python3 bans.py draft.sqlite              # ban lists
    python3 calibrate.py draft.sqlite         # percentages, before and after the correction

## What else is here

- `brief/coach_brief.py`: a printed summary of one opponent's bans and picks. [Example with made-up teams](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/brief_madeup.html).
- `web/`: the first version, a pool counter and series planner.
- [AI_SHOWCASE.md](AI_SHOWCASE.md): which JetBrains tools were used, for what, and what was not used. The board was inspected, fixed, tested and debugged in PyCharm ([session record](inspection_results/2026-12-22_ide/SUMMARY.md)).

## Data and license

Code: MIT. The hosted page holds counts per player and the draft records of eight Cloud9 series, taken from the GRID data provided for the hackathon. The organizers confirmed on the hackathon forum that a public demo may show such results; the source files are not included and stay under their own license. Not made or endorsed by Cloud9, JetBrains, GRID or Riot Games.
