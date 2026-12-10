# Fearless draft depletion alert

A small browser tool for Fearless-format League of Legends drafts. It tracks which champions are locked after each game of a series, warns when a role's remaining pool falls to a threshold, ranks bans by how scarce the role already is, and shows an opponent's pick/ban tendencies per game number with denominators (n/N).

Built for the Cloud9 x JetBrains hackathon, category 2.

## What it does

- `web/draft_state.js`: series state machine (Bo3/Bo5). `lockRule` is `pick` (only picks lock) or `pickban` (bans lock too). `depletionAlert` and `banPriority` work per role.
- `web/tendency_report.js`: per game number, how many of N series an opponent used each champion. If N is below `minN`, the counts are shown with no recommendation. Champions the opponent favored earlier and that are now locked are flagged.
- `web/alert_view.html` + `alert_view.js`: the screen. Without input files it runs on synthetic data.
- `web/role_pools_build.py`: builds role pools from a local roster CSV (Python 3, standard library only). See `web/ROLEPOOLS.md`.

## Run

    cd web
    node test_draft.mjs
    node test_tendency.mjs
    python3 -m http.server 8000   # then open http://localhost:8000/alert_view.html

Requires Node 20 or later for the tests. Nothing is uploaded: JSON files are read in the browser only.

## Worked scenario (synthetic data, not a real team)

A coach prepares for a Bo5 and wants to know when the pools get thin. With the synthetic fixture (`web/fixtures_synth.mjs`: 5 roles x 14 champions, each game locks 2 picks per role) and threshold 6, `depletionAlert` gives:

| Games played | Remaining per role | Roles flagged |
|---|---|---|
| 2 | 10 | none |
| 3 | 8 | none |
| 4 | 6 | all five (Game 5 is the first draft where every role is at the threshold) |

At that point `banPriority` lists the scarcest roles first, so the coach sees before Game 5 that a ban in a flagged role removes one of the last 6 options. The numbers come from the fixture, not from real matches; a real pool needs the local GRID build. The tool does not predict a win rate.

## Benchmark (synthetic data)

On 100 simulated Fearless Bo5 series (synthetic champions and preferences, seed fixed, no GRID data; `node web/bench_fearless.mjs 100`), a plan that ignores locks had its first planned champion locked in 4954 of 50,000 steps; the tool's plan had 0.
Overlap within a game was higher with the tool (881 vs 457 steps), and role exhaustion was the same in both (248 forced out-of-role picks). Full table and limits: `web/BENCH.md`.

## Data

The GRID data is not included in this repository and must not be committed (see `.gitignore`). Build the role-pool JSON locally by following `web/ROLEPOOLS.md`. The tendency panel takes a local JSON of the form `{"rows":[{"series","game","team","kind":"pick|ban","champ"}]}`.

## Methodology

See `METHODOLOGY.md` (approach, data, checks run, benchmark limits, AI use).

## License

MIT, see `LICENSE`.

## Disclaimer

This project is not affiliated with or endorsed by Riot Games, Cloud9, or JetBrains. It is an unofficial tool created under Riot Games' "Legal Jibber Jabber" policy using assets owned by Riot Games; Riot Games does not endorse or sponsor this project. No Riot logos or trademarks are used, and champion names appear only as factual data labels.
