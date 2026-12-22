# How the board works

## The problem

Preparation is done before a series. Fearless changes the board after every game: ten more champions are gone. A coach then has a few minutes to work out what each opposing player still has, and which of those picks to deal with. Two things help: the list of open champions per player, and the choice between a ban (one game) and a pick (rest of the series).

## The estimate

For each opposing player and each champion:

    score = (own games, recent ones count more) + 20 x (share of the role's picks in all teams, last weeks count most)

An own game 45 days old counts half; a role pick 10 days old counts half. Champions already picked in the series, and bans entered on the page, are removed. The rest is scaled to 100% for each player; this is the raw score. The five raw scores are added for the team, because some champions are played in two roles. Names are ordered by raw score. The percentages shown are read from two tables (below), so a player's numbers no longer add up to 100%.

The data has no role column, and the roster order is not always top to support. Roles are inferred: start from the order, then let players who share champions vote. In 27 of 3,482 line-ups the result is not five different roles.

Of the three names at the top, the page suggests one to take: the one a player on our side has played most, recent games counting more, with at least three games and the last within 60 days. One, because the opponent can pick or ban the others before the next turn. The rest are marked as bans. A pick entered for the current game is given to the player most likely to be on it, and that player leaves the list. After ten bans the page stops suggesting bans. It says nothing about whether the pick is good in that draft.

## The check

The 728 valid series were put in date order. The three constants (45 days, 10 days, 20) were chosen on series 365 to 509 out of 27 combinations. Series 510 to 728 were then scored, 5,060 player-games. Every estimate uses only games from before the series, plus the picks already made in it. An earlier form of the estimate, with a fixed 30-day window, had been scored on the same later slice, so that slice was not completely unseen. Role inference uses the whole data set.

| Picks among the player's three names | Board | Role only | Difference, 95% interval |
|---|---|---|---|
| Games 1-2 (3,720) | 46.2% | 45.1% | +1.1 points [0.0, +2.2] |
| Games 3-5 (1,340) | 45.2% | 44.3% | +0.9 points [-0.9, +2.7] |
| All (5,060) | 46.0% | 44.9% | +1.0 point [+0.1, +2.0] |

"Role only" is the same board without the player's own games. The interval resamples whole series.

The three names at the top of the board, for a whole team: 29.0% were picked when not banned (role only 28.0%, interval of the difference -0.9 to +2.7 points), and 51.0% were picked or banned (role only 48.7%). For a coach: the gain from knowing the opponent is small, and a miss is common. In game 3 against LYON on 3 October 2026, the example that opens first, one of LYON's five picks was in the first three names after the real bans.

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

Two rising curves turn a raw score into "how often this happened": one for a player's score, one for the team sum. Each is fitted on series 365 to 509, over champions not banned in that game, with the two states of the page (bans not yet entered, bans entered) put together. Points are pooled so that each rests on at least 200 cases and the curve never falls. Above the last point it is flat, so no player number exceeds 42% and no large number exceeds 41%.

Checked on series 510 to 728, one table for both states fits one of them better than the other. "Gap" is what happened minus what was shown; a star means the 95% interval leaves out zero.

| Large number, first three | Before a ban: shown / picked / cases | Bans entered: shown / picked / cases |
|---|---|---|
| 15-20% | 17.9 / 23.8 / 84 | 19.2 / 50.0 / 2 |
| 20-25% | 23.2 / 24.0 / 471 | 23.6 / 20.2 / 193 |
| 25-30% | 27.5 / 25.5 / 565 | 27.7 / 24.1 / 555 * |
| 30-35% | 32.2 / 33.7 / 655 | 32.6 / 28.9 / 989 * |
| 35-40% | 37.0 / 32.2 / 245 | 37.2 / 32.5 / 717 * |
| 40% and up | 40.6 / 40.3 / 77 | 40.6 / 34.7 / 580 * |

| One player, any open champion | Before a ban | Bans entered |
|---|---|---|
| 0-5% | 0.5 / 0.7 / 192,240 * | 0.5 / 0.6 / 187,190 * |
| 5-10% | 7.4 / 9.1 / 8,409 * | 7.4 / 6.6 / 8,512 * |
| 10-15% | 12.5 / 13.9 / 5,228 * | 12.5 / 10.2 / 5,524 * |
| 15-20% | 17.5 / 18.4 / 4,112 | 17.5 / 14.5 / 4,604 * |
| 20-25% | 22.6 / 22.9 / 2,617 | 22.6 / 17.5 / 3,550 * |
| 25-30% | 27.7 / 24.5 / 1,757 * | 27.9 / 21.6 / 3,050 * |
| 30-35% | 32.6 / 34.1 / 642 | 32.7 / 27.2 / 1,370 * |
| 35-40% | 37.3 / 30.8 / 295 * | 37.4 / 29.2 / 886 * |
| 40% and up | 41.3 / 40.4 / 114 | 41.6 / 34.3 / 728 * |

Without the tables, a player's score with bans entered was close up to 35% (33.8 shown, 33.0 picked) and far off above 40% (46.4 shown, 32.0 picked, 175 cases); before a ban, scores from 10% to 30% were 4 to 8 points low, and large numbers 3 to 13 points off, mostly low. So the tables help the view a coach sees first and the highest numbers, and make the middle of the bans-entered view worse.

### One table or two (`calibrate.py --choose`)

A table per state was tried after the newest series had been seen once. The decision used only series 365 to 509: each form was fitted on the first 72 series in date order and compared on the next 73. The rule, written before the run: two tables replace one only if, for the large numbers (first three) and for a player's three names, with both states added up, both the Brier score and the case-weighted mean of the gap per band are lower. A player's state may stay uncorrected if that is lower on both.

| Brier / mean band gap, series 437-509 | No table | One table | Two tables |
|---|---|---|---|
| Large numbers, before a ban (914) | 0.25952 / 16.63% | 0.24197 / 9.89% | 0.23780 / 7.65% |
| Large numbers, bans entered (1,386) | 0.23411 / 9.06% | 0.22725 / 5.24% | 0.23004 / 7.51% |
| Large numbers, both | 0.24421 / 12.07% | 0.23310 / 7.09% | 0.23313 / 7.57% |
| Player's three names, before a ban (4,844) | 0.18940 / 9.37% | 0.18177 / 4.31% | 0.18040 / 2.78% |
| Player's three names, bans entered (6,930) | 0.16488 / 3.97% | 0.16415 / 3.45% | 0.16358 / 1.98% |
| Player's three names, both | 0.17497 / 6.19% | 0.17140 / 3.80% | 0.17050 / 2.31% |

Two tables were better for players and not for the large numbers, so one table stays. No correction was never the best for a player. The newest series were not scored again.

## What was wrong on the way

- The first version took each player's role from the roster order. The role list then looked far worse than it is (15%), and the board looked like a large improvement. Some teams are listed in another order; after inferring roles the role list reached 44%.
- A tester found that going back a game erased the picks entered by hand, that Enter in game 1 stored a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. Entries are now kept per game, and the page names one champion to take.
- The first window, 30 days, left players such as Team Liquid's with no games before their late-season series, so the board was only the role list. Older games now count with a falling weight.

## Limits

Counts of picks only. No win rate, no lane match-ups, no patch notes, no scrim data. A new patch is seen only through newer games. No coach has used it.
