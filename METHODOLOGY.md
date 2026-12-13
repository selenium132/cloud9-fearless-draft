# Methodology

## Question

In a Fearless-format League of Legends series, champions picked in earlier games are locked for the rest of the series. A coach needs to know which roles are running out of options before the next draft, and what the opponent tends to pick and ban in each game number. This tool answers both from a series state and, optionally, from local match rows.

## Approach

1. Series state machine (`web/draft_state.js`). Tracks 20 draft steps per game, Bo3 or Bo5, and the locked set. Lock rule is `pick` (default) or `pickban`; the official rule for bans is not stated in the Rules or README, so it is a setting.
2. Depletion alert (`depletionAlert`, `banPriority`). Per role, counts champions not yet locked. A role at or below a threshold is flagged; bans are listed with the scarcest role first.
3. Tendency report (`web/tendency_report.js`). Per game number, counts in how many of N series the opponent used each champion. If N is below `minN`, counts are shown with no recommendation. Champions the opponent favored earlier and that are now locked are flagged.
4. Screen (`web/alert_view.html`, `alert_view.js`, `draft_panel.js`). Runs in the browser; JSON files are read locally and not uploaded. Includes a live draft panel (turn label, undo, winner buttons, "Series over").
5. Role pools (`web/role_pools_build.py`). Builds per-role pools from the GRID starter data cloned locally. The data is not committed (`.gitignore`) because of its license.

## Data

The GRID starter data was used once to build role pools (3,477 team-games read on 2026-12-07) and is not in this repository. Tests, the worked scenario and the benchmark use synthetic data only (`web/fixtures_synth.mjs`, 5 roles x 14 champions; benchmark 5 roles x 12 champions). Tendency tables from real GRID rows are not measured yet; the panel code and its tests run on small synthetic rows.

## Verification (run 2026-12-11)

| Check | Result |
|---|---|
| `node web/test_draft.mjs` | passed |
| `node web/test_tendency.mjs` | passed |
| `node web/test_panel.mjs` | passed |
| `python3 web/test_fearless_rank.py` | passed |
| Headless browser run of `alert_view.html` (local server): 3 picks, undo, 20 steps, winner buttons, 3-0 series | 0 page errors; found and fixed one bug (turn label and Act button stayed active after the series ended) |
| `node web/bench_fearless.mjs 100` twice | identical output |

## Benchmark result and its limits

100 simulated Bo5 series, synthetic preferences, fixed seed (details in `web/BENCH.md`):

A plan that ignores locks had its first planned champion locked in 4,954 of 50,000 steps. The tool's plan had 0, which follows from how the tool is built and is not a finding. Overlap within a game was higher with the tool (881 vs 457 steps), which is a cost. Picks forced out of role were the same in both (248), so the benchmark gives no evidence that the tool reduces role exhaustion.

The baseline planner was chosen by the author, preferences are random, and no win rate is modeled. Not measured: effect on real teams, accuracy on real GRID rows, usability with a coach.

## Development process and AI use

Code was written with a general-purpose AI coding assistant and Node 23, one function and its test at a time, run, then fix. Each cycle is in `AI_WORKFLOW_LOG.md`, including two failures: the missing `"type": "module"` on 2026-12-05, and a first benchmark version that counted 19,630 skipped plan entries and inflated the baseline (changed to one event per step).

JetBrains tools: PyCharm 2026.3.1 was used once, as a headless code inspector (2026-12-13; `JETBRAINS_INSPECTION_RESULTS.md`). WebStorm, Junie and Air were not used. `AI_SHOWCASE.md` lists each tool with Yes/No, and `JETBRAINS_USAGE_PROTOCOL.md` describes how use is recorded. Nothing in this document claims use that has not happened.

## Reproduce

    cd web
    node test_draft.mjs && node test_tendency.mjs && node test_panel.mjs
    node bench_fearless.mjs 100
    python3 -m http.server 8000   # open http://localhost:8000/alert_view.html

Requires Node 20 or later.

## Disclaimer

Not affiliated with or endorsed by Riot Games, Cloud9 or JetBrains. See `README.md`.
