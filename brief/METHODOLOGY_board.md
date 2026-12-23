# How the board works

## The problem

Preparation is done before a series. Fearless changes the board after every game: ten more champions are gone. A coach then has a few minutes to work out what each opposing player still has, and which of those picks to deal with. Two things help: the list of open champions per player, and the choice between a ban (one game) and a pick (rest of the series).

## The estimate (`pick_model.py`)

For each opposing player, every open champion gets a score, and the player's chances are exp(score) scaled to 100% over what is open. The five are added for the team. Champions picked earlier in the series, and the bans and picks entered for this game, are closed.

The score is a weighted sum of twelve signals:

- the champion's share of the role's picks in all teams (a game 10 days old counts half)
- how often teams picked it in that role **when it was open**, neither gone nor banned (5 and 20 days)
- the same rate among the two teams and their opponents of the last 120 days
- the player's own rate when it was open against the role's rate (over 45 and over 150 days), his recent games, and all his games
- how often each of the two teams bans it, and whether they banned it earlier in this series

There is one set of weights per stage (fewer than six bans, six to nine, ten), because a champion that is usually banned is a poor guess before the bans and a good one after them. A player who has picked leaves the list; a pick entered on the page is given to the player most likely to be on it.

**Roles.** In 21 of 1,012 team-games two known players get the same role, and one role stays empty; the board and both lists share this. The data has no role column. Roles are inferred from line-ups of games before the series date: start from the listed order, then let players who share champions vote. A player with no earlier game takes the role his team-mates leave free; if several are free, the one at his place in the listed line-up. The data does not say when a line-up was announced: the replay assumes the five players of a game are known before its draft. The page keeps the line-up of game 1 for the whole series. Only champions somebody had picked or banned before the series date can be listed.

Of the three names at the top, the page suggests one to take: the one a player on our side has played most, with at least three games and the last within 60 days. It says nothing about whether the pick is good in that draft.

## The check (`replay.py`)

The 728 valid series are in date order. Signals and weights were chosen and fitted on series 101 to 509; a series still running on the day the next slice starts is left out of the fit. Series 510 to 728 are played back action by action. Two team drafts with an incomplete record are left out. A test rewrites the later games, new champions included, and requires the shown names to stay the same.

Every name shown counts. The table with intervals is in the README; `replay.py` prints it for games 1-2 and 3-5 too. The page shows the record only at points the replay covers: before any ban, with six bans in and no pick, each time the opponent is about to pick again, in the second round of bans, and with ten bans in before the last four picks, with all earlier games entered and the draft typed in the official order. It shows the figures for games 1-2 or 3-5, whichever is being prepared.

"Role popularity" ranks by the first signal alone, "open rate" by the 20-day rate of the second. "Earlier" is the formula of the previous version (own recent games + 20 x role share): 27.0% with six bans in.

A player's row is empty when the page thinks he has picked. That guess can be wrong. A row left standing for a player who has picked counts as three misses in the percentages.

The newest slice is not untouched. The earlier versions had been scored on it, and this one was scored five times. After the first run a percentage curve was added for the phase in which they have started picking. After the second, an outside reviewer found that the list of champions included later releases, that one older series overlapped its fitting slice, and that open rate alone comes close to the board. These were fixed or added, and a curve for the second round of bans came with them. The signals were the same in those three runs (31.0% with six bans in each time). The fourth added the 150-day signal chosen on older series (next section); the fifth repeated it with rows for wrongly guessed players counted.

## Can it get further ahead of open rate?

Open rate alone is close to the board, so one more round of signals was tried on series 201-509 only, in the three rounds described below.

| Added signal | First six bans in | Each turn | Board - this board before, six bans |
|---|---|---|---|
| none (the board before this trial) | 33.5% | 25.8% | |
| the player's rate when open, 15 days | 33.9% | 25.8% | +0.4 [0.0, +0.9] |
| **the player's rate when open, 150 days** | **34.2%** | **26.0%** | **+0.7 [+0.2, +1.3]** |
| the team's rate when open, any role | 33.4% | 25.7% | -0.1 [-0.2, +0.1] |
| champions liked by players with a similar pool | 33.4% | 25.8% | -0.1 [-0.3, 0.0] |
| rates on the current patch only | 33.6% | 25.8% | +0.1 [-0.1, +0.3] |
| what opponents pick against this team | 33.4% | 25.8% | -0.1 [-0.4, +0.1] |
| left open and not picked earlier in the series | 33.6% | 25.8% | +0.1 [-0.1, +0.4] |

Only the 150-day rate was added. It was then scored once on the newest slice: 31.4% with six bans in against 31.0% before (+0.4 [-0.3, +1.2]), and 1.5 points above open rate [+0.4, +2.6] instead of 1.1 [-0.1, +2.2]. One of seven tries can look good by luck, and the likelihood of the real picks hardly moved, so this is a small gain at best. In games 3 to 5 the lead over open rate is 0.1 points. No further signals were tried.

## What each part adds (`pick_model.py --parts`)

Three rounds inside the older series: fit on everything before a cut, score the next hundred.

| Names shown that were picked, series 201-509 | Before any ban | First six bans in | All ten bans in |
|---|---|---|---|
| Full board | 22.7% | 34.2% | 23.1% |
| Without the role's share of picks | 22.6% | 34.1% | 23.1% |
| Without how often it is picked when open | 22.9% | 31.3% | 22.7% |
| Without the teams around these two | 22.7% | 33.2% | 22.7% |
| Without the player's own games | 21.9% | 32.4% | 22.3% |
| Without bans by the two teams | 21.9% | 33.8% | 23.1% |
| Only the counts over all teams (first two parts) | 20.6% | 31.8% | 21.9% |
| Open rate only | 15.3% | 30.9% | 21.6% |
| Role popularity only | 21.7% | 27.9% | 21.4% |
| Earlier version | 21.6% | 28.2% | 22.5% |

The earlier version barely beat role popularity because both counted picks and ignored whether a champion could be picked. Counting picks per open chance is the largest single gain. The player's own games add one to two points. Most of the gain is therefore a better reading of all teams, and a smaller part is knowledge of this opponent.

## Take it or ban it (`plans.py`, `ahead()` in `board_logic.js`)

A pick closes the champion for the series, a ban for one game. For one champion the page plays the rest of this game's picks 2,000 times, once with the champion picked by our player and once with it banned. Each player who has not picked draws a champion with the board's chances; a champion drawn once is closed for everybody. The random numbers are the same for both choices, so a difference between the two sides is not noise from the draw. Then the next game is read: which comfort picks are open (at least three games when the series began, the last within 60 days; called strong champions in the code), and the chance that the opponent picks the banned champion, before the bans of that game.

Not in it: later bans of this game, the order of the two sides, and which side gets to pick first. The page assumes that we get the champion, or that it is still there when we ban it.

Check on the newest 219 series, before the first ban of every game that had a next one:

| Forecast to be open in the next game | Cases | Forecast | Open |
|---|---|---|---|
| under 60% | 782 | 53.4% | 59.2% |
| 60-70% | 2,258 | 65.6% | 62.6% |
| 70-80% | 3,966 | 75.0% | 76.6% |
| 80-90% | 4,046 | 84.7% | 85.2% |
| over 90% | 3,072 | 94.1% | 93.3% |
| all | 14,124 | 79.2% | 79.5% (gap -0.2 to +0.8 points) |

With the first six bans in, leaving out the champions banned by then: 12,171 cases, forecast 76.1%, open 76.2% (gap -0.4 to +0.7 points).

A plain forecast needs no players: 1 - (twice the champion's open rates added over the five roles). Mean squared error, lower is better:

| | This forecast | Plain | Difference, 95% interval |
|---|---|---|---|
| Before any ban | 0.1504 | 0.1832 | -0.036 to -0.029 |
| First six bans in | 0.1505 | 0.1594 | -0.011 to -0.007 |

This checks the forecast for games as they were played. It does not check the difference between the two columns: nobody saw the game in which the other choice was made.

277 names on the board were then banned by the side reading it. In the next game 50% were banned again, 22% picked by the opponent (forecast 20.3%, gap -3.2 to +7.3 points), 16% picked by the side that had banned them and 12% left open.

## Likely first bans (`bans.py`)

    score = (team's first-three bans in its last 20 games + 120 x share of all teams' first-three bans) / (team's total + 120)

In the all-team share a game 5 days old counts half. Champions already picked in the series are removed, and the five highest are shown. The two constants were chosen on series 365 to 509 from 42 combinations (there: mixed 51.2%, all teams 48.7%, the earlier list 39.4%) and scored once on series 510 to 728. A mix of this kind had been tried once on that newest slice earlier the same day, before the constants were fixed this way, so the slice was not completely unseen. The counts are frozen at the start of a series, as on the page.

| First three bans found in five names | Team only | All teams | Mixed |
|---|---|---|---|
| Games 1-2 | 37.2% | 46.9% | 48.8% |
| Games 3-5 | 40.9% | 45.5% | 47.3% |
| All | 38.2% | 46.5% | 48.4% |

| Difference, 95% interval over series | All | Games 3-5 |
|---|---|---|
| Mixed - team only | +10.2 [+8.1, +12.3] | +6.3 [+2.8, +9.7] |
| Mixed - all teams | +1.9 [+0.5, +3.4] | +1.7 [-0.5, +3.8] |
| All teams - team only | +8.3 [+5.9, +10.8] | +4.6 [+0.7, +8.5] |

"Team only" used to be 36.9%: that list was cut to eight names before the closed ones were removed, so it was sometimes shorter than five.

## Shown percentages (`calibrate.py`)

The model's own chances run too high at the top (above 40% they came true about 38% of the time with six bans in). The page reads them through a rising curve per phase, fitted on series 201 to 509, where each series was predicted with weights from earlier series. Points are pooled so that each rests on at least 400 names. The curve changes the number, not the order.

On the newest 219 series, large numbers (shown / picked / cases; a star means the 95% interval of the gap leaves out zero):

| | Before any ban | First six bans in | Picking | Second round of bans | All ten bans in |
|---|---|---|---|---|---|
| 0-10% | 9.9 / 25.0 / 8 | 7.5 / 25.0 / 36 * | 5.3 / 18.4 / 87 * | 5.2 / 17.1 / 210 * | 9.0 / 24.2 / 33 * |
| 10-15% | 11.2 / 16.7 / 36 | 13.9 / 0.0 / 4 * | 13.6 / 12.1 / 157 | 13.7 / 13.3 / 1,132 | 13.7 / 10.9 / 110 |
| 15-20% | 18.5 / 19.1 / 467 | 17.9 / 24.0 / 25 | 17.9 / 18.3 / 1,167 | 17.7 / 16.9 / 10,778 | 18.0 / 17.4 / 864 |
| 20-25% | 22.4 / 21.0 / 1,823 | 23.2 / 24.1 / 112 | 22.7 / 20.3 / 1,806 * | - | 22.3 / 18.0 / 1,200 * |
| 25-30% | 26.5 / 25.4 / 696 | 27.9 / 26.8 / 441 | 27.1 / 27.7 / 2,119 | - | 27.2 / 25.5 / 823 |
| 30-35% | - | 31.8 / 31.0 / 1,404 | 31.8 / 32.6 / 724 | - | - |
| 35-40% | - | 37.5 / 35.4 / 1,008 | - | - | - |

With one to five bans entered the page uses the "before any ban" curve, which was not checked separately.

## What was wrong on the way

- The percentages were first checked without the names that were banned afterwards, and with roles inferred from all games, later ones included. Before a ban, the 30-35% band was reported as 34% correct; over every name shown it was 23%.
- The first version took each player's role from the roster order. The role list then looked far worse than it is (15%), and the board looked like a large improvement. Some teams are listed in another order; after inferring roles the role list reached 44%.
- A tester found that going back a game erased the picks entered by hand, that Enter in game 1 stored a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. Entries are now kept per game, and the page names one champion to take.
- The first window, 30 days, left players such as Team Liquid's with no games before their late-season series, so the board was only the role list. Older games now count with a falling weight.

## Limits

Counts of picks only. No win rate, no lane match-ups, no patch notes, no scrim data. A new patch is seen only through newer games. No coach has used it.
