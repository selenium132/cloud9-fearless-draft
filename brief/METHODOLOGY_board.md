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

**Roles.** The data has no role column. Roles are inferred from line-ups of games before the series date: start from the listed order, then let players who share champions vote. A player with no earlier game takes the role his team-mates leave free; if several are free, the one at his place in the listed line-up. The line-up is taken as announced before the draft.

Of the three names at the top, the page suggests one to take: the one a player on our side has played most, with at least three games and the last within 60 days. It says nothing about whether the pick is good in that draft.

## The check (`replay.py`)

The 728 valid series are in date order. Signals and weights were chosen and fitted on series 101 to 509. Series 510 to 728 are played back action by action; two team drafts with an unusual record are left out. A test rewrites the later games and requires the shown names to stay the same.

Every name shown counts. The table with intervals is in the README; the full output, for games 1-2 and 3-5, comes from `replay.py`.

"Role only" ranks by the first signal alone. "Earlier" is the formula of the previous version (own recent games + 20 x role share), which scored 27.0% with six bans in, against 24.7% for role only and 31.0% now.

The newest slice is not untouched: the earlier versions had been scored on it. The signals of this one were chosen without it. After its first run there, the hit rates were final; one change followed, a separate percentage curve for the phase in which they have started picking, because numbers there read 4 to 6 points high. That curve is also fitted on older series only.

## What each part adds (`pick_model.py --parts`)

Three rounds inside the older series: fit on everything before a cut, score the next hundred.

| Names shown that were picked, series 201-509 | Before any ban | First six bans in | All ten bans in |
|---|---|---|---|
| Full board | 22.7% | 33.5% | 23.2% |
| Without the role's share of picks | 22.5% | 33.5% | 23.1% |
| Without how often it is picked when open | 22.9% | 30.9% | 23.1% |
| Without the teams around these two | 22.4% | 32.9% | 22.8% |
| Without the player's own games | 21.9% | 32.3% | 22.2% |
| Without bans by the two teams | 21.9% | 33.5% | 23.1% |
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

| | Before any ban | First six bans in | Picking | All ten bans in |
|---|---|---|---|---|
| 0-10% | 9.8 / 30.0 / 10 * | 7.0 / 25.0 / 36 * | 5.1 / 20.5 / 83 * | 8.9 / 26.5 / 34 * |
| 10-15% | 11.0 / 18.8 / 32 * | 13.9 / 0.0 / 9 * | 13.5 / 13.3 / 143 | 13.7 / 11.4 / 140 |
| 15-20% | 18.7 / 18.4 / 467 | 18.1 / 18.2 / 33 | 18.2 / 17.8 / 1,375 | 17.8 / 17.1 / 797 |
| 20-25% | 22.4 / 20.4 / 1,650 * | 23.2 / 17.2 / 174 | 23.3 / 20.7 / 1,825 * | 22.7 / 16.8 / 804 * |
| 25-30% | 26.3 / 25.0 / 871 | 27.8 / 25.8 / 562 | 27.4 / 28.2 / 1,885 | 27.2 / 23.8 / 1,255 * |
| 30-35% | - | 32.1 / 31.9 / 1,222 | 31.5 / 32.2 / 749 | - |
| 35-40% | - | 37.4 / 36.0 / 994 | - | - |

With one to five bans entered the page uses the "before any ban" curve, which was not checked separately.

## What was wrong on the way

- The percentages were first checked without the names that were banned afterwards, and with roles inferred from all games, later ones included. Before a ban, the 30-35% band was reported as 34% correct; over every name shown it was 23%.
- The first version took each player's role from the roster order. The role list then looked far worse than it is (15%), and the board looked like a large improvement. Some teams are listed in another order; after inferring roles the role list reached 44%.
- A tester found that going back a game erased the picks entered by hand, that Enter in game 1 stored a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. Entries are now kept per game, and the page names one champion to take.
- The first window, 30 days, left players such as Team Liquid's with no games before their late-season series, so the board was only the role list. Older games now count with a falling weight.

## Limits

Counts of picks only. No win rate, no lane match-ups, no patch notes, no scrim data. A new patch is seen only through newer games. No coach has used it.
