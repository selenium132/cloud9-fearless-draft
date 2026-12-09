# Building rolePools from the GRID starter data (no data bundled)

The GRID data license forbids committing the data or any derivative to a repository, so this repo ships only the script. Each user builds the pools locally.

1. Clone the official starter yourself: `git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter` then `git sparse-checkout set lol meta`. Keep it outside this repo.
2. Run (Python 3.14, standard library only): `python3.14 -I web/role_pools_build.py <clone_dir> <out_json_outside_repo> [min_games=5]`
3. In the app, pass the `rolePools` key of the output to `depletionAlert` / `banPriority`, or open `web/alert_view.html` and load the JSON with the file picker. The browser reads the file locally; nothing is uploaded.

Role assignment: `meta/rosters.csv` lists the five players of a team per game in a fixed order. The script reads that order as Top, Jungle, Mid, Bot, Support. The README does not state this; a spot check of the first game (K'Sante, Skarner, Yone, Miss Fortune, Rell) matches. Treat it as an assumption.
`meta/characters.csv` has no role column, so it is not enough alone for per-role pools.

Disclaimer: This project is unofficial and is not affiliated with, endorsed by, or sponsored by Riot Games. No Riot logos or trademarks are used, and champion names appear only as factual data labels.
