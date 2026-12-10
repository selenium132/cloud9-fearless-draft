# Synthetic Fearless benchmark

Script: `web/bench_fearless.mjs` (`node web/bench_fearless.mjs 100`). All data is synthetic: 5 roles x 12 champions, each team has random per-role preferences (seed 20261211, series i uses seed+i). GRID data is not used. These numbers show what the logic does on a made-up population; they are not a claim about real teams.

Planners, both using the same `draft_state.js` state machine for the game itself:
- Baseline: before each game, plans bans (opponent's most-used champions) and picks (own most-used per role) in favorite order and ignores Fearless locks.
- Tool: same plan, but champions that `lockedFavorites`/the lock set mark as locked are removed from the plan, and no bans are spent on roles that `depletionAlert` (threshold 3) marks as nearly depleted.
When a planned entry is unavailable, both planners move to the next entry in the plan.

## Result (100 series, 5 games each)

| Metric (total over series; per-series mean) | Baseline | Tool |
|---|---|---|
| Steps whose first planned champion was locked (re-selection attempt) | 4954 (49.54) | 0 (0.00) |
| Steps whose first planned champion was already taken this game (ban/pick overlap) | 457 (4.57) | 881 (8.81) |
| Picks forced out of role (role exhausted) | 248 (2.48) | 248 (2.48) |
| Series with at least one exhausted role | 100/100 | 100/100 |
| Smallest remaining pool of a role at any game start (mean) | 3.86 | 3.86 |
| Depletion alerts raised (role-games at or below 3 left) | 0 (no alert) | 14 |

## Reading the table
- Locked re-selection: the baseline's first planned champion was locked at 4954 of 50,000 steps (about 10%); the tool removes these by construction, so 0 is expected, not a finding.
- Overlap within a game is higher with the tool (881 vs 457). With locked champions removed, both teams' plans point at the same remaining champions more often. This is a cost, not a gain.
- Role exhaustion (picks forced out of role) is identical: 248 events, all 100 series. The alert is raised (14 role-games) but the tool's ban filter did not change the outcome in this setup; pool size 12 per role with 2 locked per role per game leaves about 4 at game 5 before bans.
- The alert does not prevent depletion; it shows where it will happen before the game starts.
- Limits: the baseline is a simple planner chosen by the author; preferences are random, not real; all roles share one pool for both teams; no win rate is modeled.
