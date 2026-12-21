# Draft brief for coaches

One page that shows how an opponent drafts in Fearless series, read in about a minute.

**[Open the demo](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/)** (runs in the browser, made-up teams)

Built for the Cloud9 x JetBrains hackathon, category 2 (coach support).

![Demo page with made-up teams: the leading facts, the team's first three bans and the bans against it, split by games 1-2 and games 3-5](brief/demo/demo_shot.png)

## What the page answers

In a Fearless series a champion picked in one game is locked for the rest of the series. A coach scouting an opponent needs to know what that team bans first, what other teams ban against it, and what it only turns to in games 3 to 5. Every number is shown as n/N (games out of games), next to the share for other teams on the same dates.

The page leads with up to three facts picked by how far the team is from other teams (a fact appears only when its count is large enough: the ban facts need 5 games, the games 3-5 fact needs 2; the games 3-5 fact is a record of past picks, not a forecast; in the made-up demo, five teams show two facts and one shows three), then two tables (the team's first three bans, bans against the team), the games 3 to 5 picks, and each player's champion pool.

## Problem and audience

Before a series, a coach or analyst has to read many past drafts to learn what an opponent bans first and what it changes once Fearless locks its first picks. This page puts those counts next to the share for other teams on the same dates, so the team's own habits stand out from the common ones.

What the data shows about Fearless: none of the 728 valid series has a champion picked twice, by either team. Every Game 3 (307 games) starts with 20 champions locked and every Game 5 (30 games) with 40. The games 3 to 5 column lists what a team picked after its earlier choices were locked. A held-out check (below) found that this list did not predict the next series better than a league-wide list, so the page reports past picks and makes no forecast.

Checked so far: the extraction matches the raw event files (1,741 games, 34,703 draft actions), and the demo runs in a browser at 390 px and 1280 px wide with six made-up teams. Not checked: results with a real team, any effect on win rate, and use by an actual coach.

## Try it without any data

The [hosted demo](https://selenium132.github.io/cloud9-fearless-draft/brief/demo/) is `brief/demo/index.html`. It also opens from disk with no server. Pick a team in the selector. All teams, players and champions in it are made up; no match data is in this repository.

Rebuild the demo:

    cd brief
    python3 make_demo_data.py demo/new_demo.sqlite
    python3 coach_brief_all.py demo/new_demo.sqlite demo/new_all_teams.html --notice "Demo with made-up data"

## Use it on real data

The GRID data is not in this repository and must not be committed (see `.gitignore`). With a local copy:

    python3 extract_draft.py <grid_root> <draft.sqlite>
    python3 coach_brief.py <draft.sqlite> <team_id> <out.html> [--us TEAM_ID] [--all-games] [--min-n 8]
    python3 coach_brief_all.py <draft.sqlite> <out.html> [--min-games 8]

By default only games played by a team's latest five players count. Sessions GRID marked invalid are left out. Columns with fewer than 8 games carry a warning.

## Checks

    cd brief
    python3 test_brief.py
    python3 test_coach_brief.py
    python3 test_demo.py

The extraction was compared with the raw event files: 1,741 games and 34,703 draft actions matched. The first extraction missed 7 actions from 5 games; the fix is in `extract_draft.py`.

Held-out check (`brief/backtest_1217.md`): history = oldest 70% of the 728 series, scored = newest 30%, 196 team-series. A team's own games 3-5 pick list (top 3 or 5, Fearless-filtered) hit 0.109 / 0.115 of its later games 3-5 picks; a league-wide list hit 0.151 / 0.143.
Where the interval excludes zero the team list is lower, and for teams with at least 30 history picks it shows no difference. The "picked only in games 3-5" fact line hit 0.059 against 0.186 for a league-wide list of the same size. The table reports what a team has done.

## Limits

- The tool counts picks and bans. It does not model win rate and has not been tried by a working coach.
- Counts are per game, not per series.
- The earlier depletion alert and series planner stay in `web/`; their tests and limits are in `web/BENCH.md` and `METHODOLOGY.md`.

## License and disclaimer

MIT, see `LICENSE`. Not affiliated with or endorsed by Cloud9, JetBrains, GRID, or the game's publisher. The demo uses made-up teams, players and champions and contains no game assets.

## How it was built

`brief/METHODOLOGY_brief_1217.md` covers the method and the checks. `workflow-story/index_a2_1217.md` covers the AI-assisted workflow. PyCharm's headless inspection was run on the code before and after the fixes (`inspection_results/SUMMARY_1217_before_after.md`).
