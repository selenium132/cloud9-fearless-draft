"""Build 5-role champion pools from a local GRID starter clone. Bundles no data.
Usage: python3.14 role_pools_build.py <repo_dir> <out_json> [min_games=5]
Role = row order inside a team's 5 rows of meta/rosters.csv per game (Top, Jungle, Mid, Bot, Support) -- an inference, not stated in the README.
Output is a derivative of the GRID data: keep it outside any repository (license: no commit/redistribution)."""
import collections
import csv
import json
import sys
repo, out = sys.argv[1], sys.argv[2]
minimum = int(sys.argv[3]) if len(sys.argv) > 3 else 5
ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"]
cnt = {r: collections.Counter() for r in ROLES}
groups = collections.OrderedDict()
with open(f"{repo}/meta/rosters.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if row["title"] != "lol" or row["participation_status"] != "active":
            continue
        groups.setdefault((row["game_id"], row["team_id"], row["session"]), []).append(row["character_name"])
used = skipped = 0
for g in groups.values():
    if len(g) != 5:
        skipped += 1; continue
    used += 1
    for r, c in zip(ROLES, g):
        cnt[r][c] += 1
pools = {r: [{"id": c, "strength": n} for c, n in cnt[r].most_common() if n >= minimum] for r in ROLES}
json.dump({"min_games": minimum, "team_games_used": used, "team_games_skipped": skipped, "rolePools": pools}, open(out, "w"), ensure_ascii=False, indent=1)
print(f"team-games used={used} skipped={skipped} min_games={minimum}")
for r in ROLES:
    print(r, len(pools[r]), [p["id"] for p in pools[r][:3]])
