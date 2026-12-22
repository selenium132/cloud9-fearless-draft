# What's Left: a Fearless draft board

In a Fearless series, a champion picked once cannot be picked again by either team. By game 3, twenty are gone, and the notes a coach made before the series no longer match what the opponent can play. This page answers one question between games: **what will they pick now, and do we ban it or take it ourselves?**

**[Open the board](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/)** (runs in the browser; real Cloud9 series from the hackathon data)

Built for the Cloud9 x JetBrains hackathon, category 2 (League of Legends draft preparation).

![The board before game 3 against LYON with the first six bans in: three likely picks with a suggestion for each, and the reasons beside them](brief/demo/board_shot.png)

## How a coach uses it

1. Choose the opponent and the game. The page lists the three champions the opponent is most likely to pick among those still open, and who would pick each.
2. It names one to take and what to ban or expect. A pick removes the champion for the rest of the series; a ban lasts one game. The one to take is the champion a player on your side has played most, with recent games counting more. The suggestion follows the draft: six bans, six picks, four bans, four picks.
3. Under the names, two bars compare this board with a list that knows only what each role is playing, at the same point of the draft. For a played series, "Enter the first six real bans" moves the board to the moment before the first pick.
4. Click a champion to see where the number comes from. Type picks and bans as they happen, and copy the plan as text for the draft room. Lower down are five champions the opponent is likely to ban first.
5. For a series that has been played, press "Show the real picks" and see where the board was wrong.

## How good are the numbers?

Old drafts are played back in the order they happened (`brief/replay.py`). At each point the board gets only what was known then: games from earlier dates, the earlier games of the series, the five players, and the bans and picks so far. Every name shown counts, so one that is banned a minute later is a miss.

**Of the three names shown, how many did the team then pick?** Newest 219 of 728 series, 1,010 team drafts.

| Point of the draft | Board | Role popularity only | Difference, 95% interval | Games 3-5 only |
|---|---|---|---|---|
| Before any ban | 21.4% | 20.1% | +1.3 [-0.1, +2.5] | 18.8% / 19.0% |
| **First six bans in, before the first pick** | **31.0%** | **24.7%** | **+6.2 [+4.8, +7.6]** | **30.2% / 26.7%**, +3.5 [+1.0, +5.9] |
| They have started picking, last bans still to come | 23.6% | 21.5% | +2.1 [+1.0, +3.0] | 23.1% / 20.3% |
| All ten bans in | 19.6% | 18.1% | +1.6 [+0.6, +2.6] | 17.9% / 17.9% |

So the board is worth opening once the first six bans are in. Before any ban, and after all ten bans in games 3 to 5, it is no better than knowing what each role plays. After the last bans only two of their picks are left, so every list scores lower.

"Role popularity only" ranks champions by how much each role has been playing them in all teams, recent games counting more. The page shows its three names and its record next to the board's.

For one player's row with six bans in, the pick was among the three names 55.8% of the time (role only 51.2%). On the 24 games of the eight Cloud9 series on the page the board does worse: 37% in the rows, and 15 of the 72 large names were picked (role only 9).

**Likely first bans.** Share of a team's first three bans that were in a list of five names (1,012 team-games).

| The team's own last 20 games | All teams' recent bans | Both mixed (on the page now) |
|---|---|---|
| 36.9% | 46.5% | 48.4% |

The mixed list is 11.6 points above the team's own record (95% interval 9.5 to 13.6) and 1.9 points above the all-team list (0.5 to 3.4; in games 3-5 it is 1.7 points, -0.5 to 3.8, which includes zero). So most of the gain comes from looking at what everyone bans, and knowing the team adds about two points.

**Percentages.** A shown percentage is the chance that they pick the champion in this game, with later bans counted as "not picked".

| Large number shown | Before any ban: picked (cases) | First six bans in | Picking | All ten bans in |
|---|---|---|---|---|
| 15-20% | 18% (467) | 18% (33) | 18% (1,375) | 17% (797) |
| 20-25% | 20% (1,650) | 17% (174) | 21% (1,825) | 17% (804), too high |
| 25-30% | 25% (871) | 26% (562) | 28% (1,885) | 24% (1,255), too high |
| 30-35% | none | 32% (1,222) | 32% (749) | none |
| 35-40% | none | 36% (994) | none | none |

An earlier version of this page showed 30-35% before a ban and called it 34% correct. That left out names that were banned afterwards. Counting every name shown, it was 23%. The check, the model and the page were redone for that reason.

It does not estimate win rate, and no working coach has used it yet. Method, settings and intervals: [METHODOLOGY_board.md](brief/METHODOLOGY_board.md).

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
    python3 replay.py --made-up               # the replay on invented teams, no hackathon data needed
    python3 replay.py draft.sqlite            # first table
    python3 calibrate.py draft.sqlite         # percentages
    python3 bans.py draft.sqlite              # ban lists
    python3 pick_model.py draft.sqlite --parts  # what each part adds (needs numpy)

In PyCharm the replay is in the run configurations: "Replay drafts in order (made-up teams)", and "(draft.sqlite)" for a database at `brief/draft.sqlite`.

## What else is here

- `brief/coach_brief.py`: a printed summary of one opponent's bans and picks. [Example with made-up teams](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/brief_madeup.html).
- `web/`: the first version, a pool counter and series planner.
- [AI_SHOWCASE.md](AI_SHOWCASE.md): which JetBrains tools were used, for what, and what was not used. The board was inspected, fixed, tested and debugged in PyCharm ([session record](inspection_results/2026-12-22_ide/SUMMARY.md)), and the replay and the eleven board tests were run there ([record](inspection_results/2026-12-22_replay/SUMMARY.md)).

## Data and license

Code: MIT. The hosted page holds counts per player and the draft records of eight Cloud9 series, taken from the GRID data provided for the hackathon. The organizers confirmed on the hackathon forum that a public demo may show such results; the source files are not included and stay under their own license. Not made or endorsed by Cloud9, JetBrains, GRID or Riot Games.
