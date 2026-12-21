# How the board works

## The problem

Preparation is done before a series. Fearless changes the board after every game: ten more champions are gone. A coach then has a few minutes to work out what each opposing player still has, and which of those picks to deal with. Two things help: the list of open champions per player, and the choice between a ban (one game) and a pick (rest of the series).

## The estimate

For each opposing player and each champion:

    score = (own games, recent ones count more) + 20 x (share of the role's picks in all teams, last weeks count most)

An own game 45 days old counts half; a role pick 10 days old counts half. Champions already picked in the series, and bans entered on the page, are removed. The rest is scaled to 100% for each player. The number on the board is the sum over the five players, because some champions are played in two roles.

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

The three names at the top of the board, for a whole team: 29.0% were picked when not banned (role only 28.0%, interval of the difference -0.9 to +2.7 points), and 51.0% were picked or banned (role only 48.7%). The large numbers are set before the bans, so they are low for a champion that stays open: shown at 17.6%, 22.3% and 29.2% on average, picked 23.4%, 31.4% and 34.5% of the time.

What this means for a coach: the percentages match what happened up to about 34%, the gain from knowing the opponent is small, and a miss is common. In game 3 against LYON on 3 October 2026, the example that opens first, one of LYON's five picks was in the first three names after the real bans.

## What was wrong on the way

- The first version took each player's role from the roster order. The role list then looked far worse than it is (15%), and the board looked like a large improvement. Some teams are listed in another order; after inferring roles the role list reached 44%.
- A tester found that going back a game erased the picks entered by hand, that Enter in game 1 stored a pick under game 0, and that the advice said "you can pick it" for 62 of 75 names. Entries are now kept per game, and the page names one champion to take.
- The first window, 30 days, left players such as Team Liquid's with no games before their late-season series, so the board was only the role list. Older games now count with a falling weight.

## Limits

Counts of picks only. No win rate, no lane match-ups, no patch notes, no scrim data. A new patch is seen only through newer games. No coach has used it.
