# Workflow story: the draft state machine

Status: draft until the Pages build is checked. Links point to real commits in this repository.

## Design decisions
- Static web, no build step, so judges can open it from a Pages link.
- Fearless lock is a setting (`lockRule`: `pick` or `pickban`), because the contest text says "Fearless Draft rules" and nothing about whether bans are locked.
- Official data stays out of the repository. Its license forbids redistribution, so the repo ships a script and each user clones the data.
- Every count shows its denominator (n/N). Small N is flagged and no recommendation is given for it.

## Tools used
Node 23, Python 3.12/3.14 and a general-purpose AI coding assistant. On 12/13 PyCharm 2026.3.1 ran a headless code inspection over the repository (no IDE window, no sign-in, no IDE AI feature). Details and limits: `JETBRAINS_INSPECTION_RESULTS.md`. WebStorm, Junie and Air have not been used.

## Three cycles: design, build, fail, fix, verify
| Cycle | Design | Build | What failed or was found | Fix and check |
|---|---|---|---|---|
| 1. Series planner (12/11) | Pick champions for games 1 to 5 under the locks and compare with a frequency baseline | [`62f543f`](https://github.com/selenium132/cloud9-fearless-draft/commit/62f543f) Python search and baseline test | The panel needs the same search in the browser | [`1760438`](https://github.com/selenium132/cloud9-fearless-draft/commit/1760438) JS port plus `test_fearless_search_parity.mjs`, which compares JS and Python output |
| 2. Live draft panel (12/11) | Step through a series with undo and a turn display | [`fdb7d2e`](https://github.com/selenium132/cloud9-fearless-draft/commit/fdb7d2e) `nextStep`, `undo`, `seriesStatus`; [`32e0cd8`](https://github.com/selenium132/cloud9-fearless-draft/commit/32e0cd8) panel; [`7f34dff`](https://github.com/selenium132/cloud9-fearless-draft/commit/7f34dff) winner buttons | The panel kept accepting actions after the series ended; form controls had no accessible labels | [`33db3fe`](https://github.com/selenium132/cloud9-fearless-draft/commit/33db3fe) Act disabled and "Series over" shown; [`1730933`](https://github.com/selenium132/cloud9-fearless-draft/commit/1730933) labels |
| 3. IDE inspection (12/13) | Run PyCharm's inspector with a shared profile and record the result | [`e7a06a4`](https://github.com/selenium132/cloud9-fearless-draft/commit/e7a06a4) `.idea/` profile, run configurations and results file | 27 problems: missing form labels, an undocumented parameter type, 2 unused variables, style items | 21 changed, 6 judged false positives and left; the 6 test files and the benchmark gave the same output after the changes |

Earlier work (12/5 to 12/10) was done before git was set up, so it sits in [`c1ca2db`](https://github.com/selenium132/cloud9-fearless-draft/commit/c1ca2db) and cannot be split per step: `export` failing under Node (fixed with `web/package.json` `"type": "module"`), `endGame` accepting an unfinished draft (completeness guard and `bestOf` limit), ban handling (`opts.lockRule`), counts without denominators (`tendencyReport` n/N and `lowSample`). Style pass: [`6ed30c8`](https://github.com/selenium132/cloud9-fearless-draft/commit/6ed30c8). Benchmark: [`57bc441`](https://github.com/selenium132/cloud9-fearless-draft/commit/57bc441).

## Outside review scores (same rubric, two rounds, 12/10)
| Round | Implementation | Design | Impact | Idea |
|---|---|---|---|---|
| 03:05 | 4 | 3 | 3 | 5 |
| 03:35 | 4 | 3 | 3 | 5 |
Scores after the later changes have not been measured. The synthetic benchmark (`web/BENCH.md`) shows locked re-selection 4954 vs 0 of 50,000 steps, but overlap within a game rose (457 to 881) and role exhaustion did not change (248 vs 248). It is synthetic and does not show an effect on real teams.

## Tests
`node web/test_draft.mjs`, `test_tendency.mjs`, `test_panel.mjs`, `test_fearless_search_parity.mjs` and `python3 web/test_fearless_rank.py`, `test_fearless_search.py` pass (12/13). `node web/bench_fearless.mjs 100` repeats its output (fixed seed).

## Open points
- No IDE window session has happened; the inspection was headless.
- No result on a real coach or win rate is claimed.
