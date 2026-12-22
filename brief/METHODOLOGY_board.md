# How the board works

## The problem

Preparation is done before a series. Fearless changes the board after every game: ten more champions are gone. A coach then has a few minutes to work out what each opposing player still has, and which of those picks to deal with. Two things help: the list of open champions per player, and the choice between a ban (one game) and a pick (rest of the series).

## The estimate (`pick_model.py`)

For each opposing player, every open champion gets a score, and the player's chances are exp(score) scaled to 100% over what is open. The five are added for the team. Champions picked earlier in the series, and the bans and picks entered for this game, are closed.

The score is a weighted sum of eleven signals:

- the champion's share of the role's picks in all teams (a game 10 days old counts half)
- how often teams picked it in that role **when it was open**, neither gone nor banned (5 and 20 days)
- the same rate among the two teams and their opponents of the last 120 days
- the player's own rate when it was open against the role's rate, his recent games, and all his games
- how often each of the two teams bans it, and whether they banned it earlier in this series

There is one set of weights per stage (fewer than six bans, six to nine, ten), because a champion that is usually banned is a poor guess before the bans and a good one after them. A player who has picked leaves the list; a pick entered on the page is given to the player most likely to be on it.

**Roles.** The data has no role column. Roles are inferred from line-ups of games before the series date: start from the listed order, then let players who share champions vote. A player with no earlier game takes the role his team-mates leave free; if several are free, the one at his place in the listed line-up. The data does not say when a line-up was announced: the replay assumes the five players of a game are known before its draft. The page keeps the line-up of game 1 for the whole series. Only champions somebody had picked or banned before the series date can be listed.

Of the three names at the top, the page suggests one to take: the one a player on our side has played most, with at least three games and the last within 60 days. It says nothing about whether the pick is good in that draft.

## The check (`replay.py`)

The 728 valid series are in date order. Signals and weights were chosen and fitted on series 101 to 509; a series still running on the day the next slice starts is left out of the fit. Series 510 to 728 are played back action by action. Two team drafts with an incomplete record are left out. A test rewrites the later games, new champions included, and requires the shown names to stay the same.

Every name shown counts. The table with intervals is in the README; `replay.py` prints it for games 1-2 and 3-5 too. The page shows the record only at points the replay covers: before any ban, and from the sixth ban on in the official order.

"Role popularity" ranks by the first signal alone, "open rate" by the 20-day rate of the second. "Earlier" is the formula of the previous version (own recent games + 20 x role share): 27.0% with six bans in.

The newest slice is not untouched. The earlier versions had been scored on it, and this one was scored three times. After the first run a percentage curve was added for the phase in which they have started picking. After the second, an outside reviewer found that the list of champions included later releases, that one older series overlapped its fitting slice, and that open rate alone comes close to the board. These were fixed or added, and a curve for the second round of bans came with them. The signals were not changed after any run; the board's rate with six bans in was 31.0% each time.

## What each part adds (`pick_model.py --parts`)

Three rounds inside the older series: fit on everything before a cut, score the next hundred.

| Names shown that were picked, series 201-509 | Before any ban | First six bans in | All ten bans in |
|---|---|---|---|
| Full board | 22.8% | 33.5% | 23.1% |
| Without the role's share of picks | 22.5% | 33.5% | 23.1% |
| Without how often it is picked when open | 22.9% | 30.9% | 22.9% |
| Without the teams around these two | 22.4% | 32.9% | 22.9% |
| Without the player's own games | 21.9% | 32.4% | 22.3% |
| Without bans by the two teams | 21.9% | 33.7% | 23.2% |
| Open rate only | 15.3% | 30.9% | 21.6% |
| Role popularity only | 21.7% | 27.9% | 21.4% |
| Earlier version | 21.6% | 28.2% | 22.5% |

The earlier version barely beat role popularity because both counted picks and ignored whether a champion could be picked. A champion that is banned in most games has few picks, so both ranked it low in the games where it was left open. Counting picks per open chance is the largest single gain. The player's own games add about one point. Most of the gain is therefore a better reading of all teams, and a smaller part is knowledge of this opponent.

## Likely first bans (`bans.py`)

    score = (team's first-three bans in its last 20 games + 120 x share of all teams' first-three bans) / (team's total + 120)

In the all-team share a game 5 days old counts half. Champions already picked in the series are removed, and the five highest are shown. The two constants were chosen on series 365 to 509 from 42 combinations (there: mixed 51.2%, all teams 48.7%, the earlier list 39.4%) and scored once on series 510 to 728. A mix of this kind had been tried once on that newest slice earlier the same day, before the constants were fixed this way, so the slice was not completely unseen. The counts are frozen at the start of a series, as on the page.

| First three bans found in five names | Team only (earlier page) | All teams | Mixed |
|---|---|---|---|
| Games 1-2 | 36.7% | 46.9% | 48.8% |
| Games 3-5 | 37.3% | 45.5% | 47.3% |
| All | 36.9% | 46.5% | 48.4% |

| Difference, 95% interval over series | All | Games 3-5 |
|---|---|---|
| Mixed - team only | +11.6 [+9.5, +13.6] | +10.0 [+6.5, +13.5] |
| Mixed - all teams | +1.9 [+0.5, +3.4] | +1.7 [-0.5, +3.8] |
| All teams - team only | +9.7 [+7.1, +12.0] | +8.2 [+4.3, +12.4] |

## Shown percentages (`calibrate.py`)

The model's own chances run too high at the top (above 40% they came true about 38% of the time with six bans in). The page reads them through a rising curve per phase, fitted on series 201 to 509, where each series was predicted with weights from earlier series. Points are pooled so that each rests on at least 400 names. The curve changes the number, not the order.

On the newest 219 series, large numbers (shown / picked / cases; a star means the 95% interval of the gap leaves out zero):

| | Before any ban | First six bans in | Picking | Second round of bans | All ten bans in |
|---|---|---|---|---|---|
| 0-10% | - | 7.1 / 25.0 / 36 * | 5.3 / 20.0 / 85 * | 5.4 / 14.2 / 247 * | 8.6 / 25.7 / 35 * |
| 10-15% | 11.1 / 22.0 / 41 * | 13.9 / 8.3 / 12 | 13.4 / 14.4 / 153 | 13.4 / 12.3 / 1,540 | 13.7 / 13.5 / 171 |
| 15-20% | 18.7 / 18.1 / 287 | 18.5 / 17.5 / 40 | 18.2 / 18.7 / 1,217 | 17.8 / 17.0 / 10,333 | 17.8 / 17.0 / 849 |
| 20-25% | 21.9 / 20.2 / 1,827 * | 23.3 / 18.3 / 191 | 22.3 / 18.8 / 1,626 * | - | 22.4 / 17.2 / 802 * |
| 25-30% | 27.5 / 24.7 / 875 | 27.9 / 26.1 / 748 | 27.3 / 27.9 / 2,330 | - | 27.4 / 23.9 / 1,173 * |
| 30-35% | - | 32.7 / 34.4 / 1,247 | 31.7 / 33.3 / 649 | - | - |
| 35-40% | - | 36.9 / 34.9 / 756 | - | - | - |

With one to five bans entered the page uses the "before any ban" curve, which was not checked separately.

## What was wrong on the way

- The percentages were first checked without the names that were banned afterwards, and with roles inferred from all games, later ones included. Before a ban, the 30-35% band was reported as 34% correct; over every name shown it was 23%.
- The first version took each player's role from the roster order. The role list then looked far worse than it is (15%), and the board looked like a large improvement. Some teams are listed in another order; after inferring roles the role list reached 44%.
- A tester found that going back a game erased the picks entered by hand, that Enter in game 1 stored a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. Entries are now kept per game, and the page names one champion to take.
- The first window, 30 days, left players such as Team Liquid's with no games before their late-season series, so the board was only the role list. Older games now count with a falling weight.

## Limits

Counts of picks only. No win rate, no lane match-ups, no patch notes, no scrim data. A new patch is seen only through newer games. No coach has used it.
