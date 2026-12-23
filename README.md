# What's Left: a Fearless draft board

A League of Legends draft board for coaches. In a Fearless series, a champion picked once cannot be picked again by either team, so a move in game 3 also decides what is left for game 4. This board shows that before you make the move: **take a champion, or ban it, and see both next games side by side.**

**[Open the board](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/)** (runs in the browser; real Cloud9 series from the hackathon data)

Built for the Cloud9 x JetBrains hackathon, category 2 (League of Legends draft preparation).

![The board before game 3 against LYON: ten of LYON's nineteen comfort picks are left, and 27 of Cloud9's 42](brief/demo/board_shot.png)

## How a coach uses it

1. Choose the opponent. Each player's comfort picks stand beside the draft: solid means open, empty means picked and gone for the series, striped means banned and back in the next game. A comfort pick is a champion the player had at least three games on when the series began, the last within 60 days.
2. "Replay the picks" plays the earlier games and shows what each pick took from both teams. The band below keeps the count for games 1 to 5.
3. Pick one of the three champions the opponent is most likely to choose, or any champion on the board, and press "See what each leaves". The next game opens twice, once after taking it and once after banning it.

   ![Take Wukong or ban it: what is left in game 4](brief/demo/plan_shot.png)
4. In this example, LYON's jungler Inspired has 0.8 comfort picks for game 4 if we take Wukong and 1.7 if we ban it. For the whole team it is about 6.6 against 7.5. Cloud9 has 20.8 or 21.0, and Blaber's Jarvan IV is open 94% or 84% of the time.
5. During the draft, enter picks and bans, on a phone too. The board follows, and the plan can be copied as text for the draft room.
6. The lists below the board open on a click: why a name is likely, what each opposing player tends to pick, how often the names were right, how the next game is worked out, likely first bans, and, for a played series, the real picks.

## How good are the numbers?

Old drafts are played back in the order they happened (`brief/replay.py`). At each point the board gets only what was known then: games from earlier dates, the earlier games of the series, the five players, and the bans and picks so far. Every name shown counts, so one that is banned a minute later is a miss.

**Of the three names shown, how many did the team then pick?** Newest 219 of 728 series, 1,010 team drafts.

| Point of the draft | Board | Role popularity only | Open rate only | Board - role, 95% interval | Board - open rate |
|---|---|---|---|---|---|
| Before any ban | 21.7% | 20.1% | 16.0% | +1.5 [+0.1, +2.8] | +5.7 [+4.1, +7.3] |
| First six bans in, before the first pick | **31.4%** | 24.7% | 29.9% | **+6.7 [+5.3, +8.2]** | +1.5 [+0.4, +2.6] |
| They have started picking | 23.7% | 21.5% | 22.7% | +2.2 [+1.2, +3.2] | +1.1 [+0.1, +2.0] |
| Second round of bans | 16.6% | 15.8% | 15.6% | +0.8 [0.0, +1.7] | +1.0 [+0.1, +1.8] |
| All ten bans in | 19.7% | 18.1% | 18.4% | +1.6 [+0.6, +2.6] | +1.3 [+0.3, +2.3] |

Two lists that do not know the opponent stand beside the board. "Role popularity" ranks champions by their share of the role's picks. "Open rate" ranks them by how often the role picks them when they are neither gone nor banned. Popularity is the better of the two before the bans, open rate after them.

**Most of the board's hits after the bans come from open rate, a count anyone can make.** The full board adds 1.5 points with six bans in, over all games. On older series, a version with only the counts over all teams got 31.8%, and adding what is known about these two teams and their players brought it to 34.2%.

**In games 3 to 5, the games this page is for, that extra is not there:** with six bans in, board 29.6%, open rate 29.5% (+0.1 [-1.3, +1.6]), role popularity 26.7%. Before any ban it is 19.2%, 15.0% and 19.0%. The line under the board says so for the games you are preparing. What the page offers there is what is left, and the comparison of a pick with a ban, not a sharper guess than open rate.

For one player's row with six bans in, the pick was among the three names 56.1% of the time (role popularity 51.2%, open rate 53.8%). On the 24 games of the eight Cloud9 series on the page it does worse: 38% in the rows, and 18 of the 72 large names were picked (open rate 14, role popularity 9).

**Take or ban: is the look at the next game right?** `brief/plans.py` plays the same series back. Before the first ban, a comfort pick was forecast to be open in the next game 79.2% of the time and was open 79.5% (14,124 cases); with six bans in, 76.1% and 76.2% (12,171). Its squared error is lower than that of a plain forecast from open rates (0.150 against 0.183, and 0.151 against 0.159). Of 277 names on the board that our side then banned, 22% were picked by the opponent in the next game (forecast 20%, gap -3 to +7 points), 16% by the side that had banned them, and 50% were banned again. The comparison itself, what would have happened with the other choice, cannot be checked on old games.

**Likely first bans.** Share of a team's first three bans that were in a list of five names (1,012 team-games).

| The team's own last 20 games | All teams' recent bans | Both mixed (on the page now) |
|---|---|---|
| 38.2% | 46.5% | 48.4% |

The mixed list is 1.9 points above the all-team list (95% interval 0.5 to 3.4; in games 3-5 it is 1.7 points, -0.5 to 3.8, which includes zero) and 10.2 above the team's own record (8.1 to 12.3). So most of the gain comes from looking at what everyone bans.

**Percentages.** A shown percentage is the chance that they pick the champion in this game, with later bans counted as "not picked".

| Large number shown | Before any ban: picked (cases) | First six bans in | Picking | Second round of bans | All ten bans in |
|---|---|---|---|---|---|
| 15-20% | 19% (467) | 24% (25) | 18% (1,167) | 17% (10,778) | 17% (864) |
| 20-25% | 21% (1,823) | 24% (112) | 20% (1,806), too high | none | 18% (1,200), too high |
| 25-30% | 25% (696) | 27% (441) | 28% (2,119) | none | 25% (823) |
| 30-35% | none | 31% (1,404) | 33% (724) | none | none |
| 35-40% | none | 35% (1,008) | none | none | none |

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
    node test_series_strip.mjs                # the band of games 1 to 5
    python3 replay.py --made-up               # the replay on invented teams, no hackathon data needed
    python3 replay.py draft.sqlite            # first table
    python3 calibrate.py draft.sqlite         # percentages
    python3 plans.py draft.sqlite             # take or ban: the next game (needs numpy)
    python3 bans.py draft.sqlite              # ban lists
    python3 pick_model.py draft.sqlite --parts  # what each part adds (needs numpy)

In PyCharm the replay is in the run configurations: "Replay drafts in order (made-up teams)", and "(draft.sqlite)" for a database at `brief/draft.sqlite`.

## What else is here

- `brief/coach_brief.py`: a printed summary of one opponent's bans and picks. [Example with made-up teams](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/brief_madeup.html).
- `web/`: the first version, a pool counter and series planner.
- [AI_SHOWCASE.md](AI_SHOWCASE.md): which JetBrains tools were used, for what, and what was not used. The board was inspected, fixed, tested and debugged in PyCharm ([session record](inspection_results/2026-12-22_ide/SUMMARY.md)), and the replay and the board tests were run there ([record](inspection_results/2026-12-22_replay/SUMMARY.md)). A syntax error in the next-game file was found and fixed there ([record](inspection_results/2026-12-22_next_game/SUMMARY.md)), and the new board was inspected and tested there on 12/23 ([record](inspection_results/2026-12-23_board/SUMMARY.md)).

## Data and license

Code: MIT. Typeface: Barlow Semi Condensed, SIL Open Font License (`brief/fonts/OFL-LICENSE`). The role marks are our own; no Riot Games artwork is used. The hosted page holds counts per player and the draft records of eight Cloud9 series, taken from the GRID data provided for the hackathon. The organizers confirmed on the hackathon forum that a public demo may show such results; the source files are not included and stay under their own license. Not made or endorsed by Cloud9, JetBrains or GRID.

What's Left isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
