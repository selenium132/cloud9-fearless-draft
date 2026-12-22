# What's Left: a Fearless draft board

In a Fearless series, a champion picked once cannot be picked again by either team. By game 3, twenty are gone, and the notes a coach made before the series no longer match what the opponent can play. This page answers one question between games: **what will they pick now, and do we ban it or take it ourselves?**

**[Open the board](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/)** (runs in the browser; real Cloud9 series from the hackathon data)

Built for the Cloud9 x JetBrains hackathon, category 2 (League of Legends draft preparation).

![The board before game 3 against LYON with the first six bans in: three likely picks with a suggestion for each, and the reasons beside them](brief/demo/board_shot.png)

## How a coach uses it

1. Choose the opponent and the game. The page lists the three champions the opponent is most likely to pick among those still open, and who would pick each.
2. It names one to take and what to ban or expect. A pick removes the champion for the rest of the series; a ban lasts one game. The one to take is the champion a player on your side has played most, with recent games counting more. The suggestion follows the draft: six bans, six picks, four bans, four picks.
3. Under the names, three bars compare this board with two lists that do not know the opponent, at the same point of the draft. For a played series, "Enter the first six real bans" moves the board to the moment before the first pick.
4. Click a champion to see where the number comes from. Type picks and bans as they happen, and copy the plan as text for the draft room. Lower down are five champions the opponent is likely to ban first.
5. For a series that has been played, press "Show the real picks" and see where the board was wrong.

## How good are the numbers?

Old drafts are played back in the order they happened (`brief/replay.py`). At each point the board gets only what was known then: games from earlier dates, the earlier games of the series, the five players, and the bans and picks so far. Every name shown counts, so one that is banned a minute later is a miss.

**Of the three names shown, how many did the team then pick?** Newest 219 of 728 series, 1,010 team drafts.

| Point of the draft | Board | Role popularity only | Open rate only | Board - role, 95% interval | Board - open rate |
|---|---|---|---|---|---|
| Before any ban | 21.3% | 20.1% | 16.0% | +1.2 [-0.2, +2.4] | +5.3 [+3.8, +6.9] |
| First six bans in, before the first pick | **31.0%** | 24.7% | 29.9% | **+6.3 [+4.8, +7.7]** | +1.1 [-0.1, +2.2] |
| They have started picking | 23.7% | 21.5% | 22.7% | +2.2 [+1.1, +3.2] | +1.1 [0.0, +2.0] |
| Second round of bans | 16.4% | 15.8% | 15.6% | +0.6 [-0.3, +1.4] | +0.7 [-0.1, +1.6] |
| All ten bans in | 19.6% | 18.1% | 18.4% | +1.5 [+0.5, +2.6] | +1.2 [+0.2, +2.2] |

Two lists that do not know the opponent stand beside the board. "Role popularity" ranks champions by their share of the role's picks. "Open rate" ranks them by how often the role picks them when they are neither gone nor banned. Popularity is the better of the two before the bans, open rate after them. The board matches or beats the better one at each point, by about one point. That point is what knowing the teams and players adds; over every turn on which the opponent picks it is +1.0 against open rate [+0.3, +1.6].

In games 3 to 5 with six bans in: board 30.0%, role popularity 26.7% (+3.2 [+0.8, +5.6]), open rate 29.5% (+0.5 [-1.0, +2.1]). After the last bans only two of their picks are left, so every list scores lower.

For one player's row with six bans in, the pick was among the three names 55.9% of the time (role popularity 51.2%, open rate 53.8%). On the 24 games of the eight Cloud9 series on the page it does worse: 37% in the rows, and 15 of the 72 large names were picked (open rate 14, role popularity 9).

**Likely first bans.** Share of a team's first three bans that were in a list of five names (1,012 team-games).

| The team's own last 20 games | All teams' recent bans | Both mixed (on the page now) |
|---|---|---|
| 36.9% | 46.5% | 48.4% |

The mixed list is 11.6 points above the team's own record (95% interval 9.5 to 13.6) and 1.9 points above the all-team list (0.5 to 3.4; in games 3-5 it is 1.7 points, -0.5 to 3.8, which includes zero). So most of the gain comes from looking at what everyone bans, and knowing the team adds about two points.

**Percentages.** A shown percentage is the chance that they pick the champion in this game, with later bans counted as "not picked".

| Large number shown | Before any ban: picked (cases) | First six bans in | Picking | Second round of bans | All ten bans in |
|---|---|---|---|---|---|
| 15-20% | 18% (287) | 18% (40) | 19% (1,217) | 17% (10,333) | 17% (849) |
| 20-25% | 20% (1,827), too high | 18% (191) | 19% (1,626), too high | none | 17% (802), too high |
| 25-30% | 25% (875) | 26% (748) | 28% (2,330) | none | 24% (1,173), too high |
| 30-35% | none | 34% (1,247) | 33% (649) | none | none |
| 35-40% | none | 35% (756) | none | none | none |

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
