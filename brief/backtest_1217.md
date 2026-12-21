# Backtest of the games 3-5 table

Script: `brief/backtest_1217.py`. The per-row output carries GRID series and team ids, so it is not in this repository.
Data: 728 valid series, 1,697 games. Series sorted by first game start: oldest 509 (70%) are history, newest 219 are scored.
A scored unit is one team in one series that has games 1 and 2 and at least one game 3-5: 196 units.

Question: from a team's past games 3-5 picks, which champions does it pick in games 3-5 of a later series, given games 1-2 of that series?
List per unit: top k champions, after dropping every champion picked by either team in games 1-2 of that series (every series here is Fearless).
Score: share of the k champions that the team picked in games 3-5 (any of the games 3-5 played).
Baseline: the same list built from all teams' history (also Fearless-filtered), plus an unfiltered all-games popularity list.
Difference: mean of per-unit (team list - global list), 95% bootstrap interval, 5,000 resamples, seed 1217.

| k | Team list | Global, Fearless-filtered | Global, plain | Team - global, 95% interval |
|---|---|---|---|---|
| 3 | 0.109 | 0.151 | 0.099 | -0.043 [-0.075, -0.012] |
| 5 | 0.115 | 0.143 | 0.104 | -0.028 [-0.051, -0.004] |

Teams with at least 30 history picks in games 3-5 (169 units):

| k | Team list | Global, Fearless-filtered | Difference, 95% interval |
|---|---|---|---|
| 3 | 0.126 | 0.154 | -0.028 [-0.063, +0.008] (no difference) |
| 5 | 0.134 | 0.148 | -0.014 [-0.040, +0.011] (no difference) |

The brief's own fact line ("picked in games 3-5 at least twice and never in games 1-2"), 143 units with such a fact:
hit rate 0.059 against 0.186 for a global list of the same size; difference -0.127 [-0.182, -0.076].

## Reading

- The team's games 3-5 table did not beat a league-wide games 3-5 list. Where the interval excludes zero, the team list is lower.
- Hit rates are 0.11 to 0.15 for k=3 and k=5. Most of what separates the Fearless-filtered global list from the plain one is the filter itself (0.151 vs 0.099 at k=3).
- The "picked only in games 3-5" fact line predicts worse than a global list. It should not be read as a forecast.
- What the table does show is what a team has done; this check does not support using it to predict the next series.
- Limits: one split by time, 196 units, picks only (bans not scored), team history is not restricted to the latest lineup as the brief is, and the plain list ignores that games 3-5 happen after depletion.
