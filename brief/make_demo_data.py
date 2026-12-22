"""Make a made-up draft database for the public demo. No GRID data is read or copied.

Usage: python3 make_demo_data.py <out.sqlite> [--seed N]

Teams, players and champions are invented names. Every series is Fearless: a champion
picked in one game is not picked again by either team in that series. Each team has a
few favourite bans so the brief has something to show.
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import sqlite3
from pathlib import Path

import extract_draft as ex

TEAMS = ["Harbor Foxes", "Ember Court", "Northgate Owls", "Violet Tide", "Iron Meadow", "Paper Comets"]
ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"]
CHAMPS = {r: [f"{n}{r[0]}" for n in ("Aster", "Brine", "Cinder", "Dusk", "Elm", "Fable", "Gale", "Hollow",
                                     "Ivy", "Juno", "Kestrel", "Lumen", "Moss", "Nox", "Opal", "Pike",
                                     "Quill", "Rune", "Sable", "Thorn")] for r in ROLES}
ALL = [c for cs in CHAMPS.values() for c in cs]


def make(path: str, seed: int = 7) -> None:
    rnd = random.Random(seed)
    p = Path(path)
    if p.exists():
        raise SystemExit(f"{p} exists; pick a new name")
    con = sqlite3.connect(p)
    con.executescript(ex.SCHEMA)
    ids = {t: f"T{i + 1}" for i, t in enumerate(TEAMS)}
    roster = {t: [f"{t.split()[0]}-{r}" for r in ROLES] for t in TEAMS}
    pools = {t: {r: rnd.sample(CHAMPS[r], 8) for r in ROLES} for t in TEAMS}
    fav = {t: rnd.sample(ALL, 3) for t in TEAMS}
    day = dt.date(2026, 2, 1)
    gid = 0
    for sid in range(1, 61):
        a, b = rnd.sample(TEAMS, 2)
        day += dt.timedelta(days=rnd.choice([0, 1, 1, 2]))
        best_of = rnd.choice([3, 5])
        used, wins = set(), {a: 0, b: 0}
        for num in range(1, best_of + 1):
            if max(wins.values()) > best_of // 2:
                break
            gid += 1
            g = f"g{gid}"
            sides = (a, b) if rnd.random() < .5 else (b, a)
            winner = rnd.choice([a, b])
            wins[winner] += 1
            con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (f"s{sid}", g, num, "16.%d" % (1 + sid // 12), f"{day.isoformat()}T12:00:00Z",
                         ids[winner], ids[sides[0]], sides[0], ids[sides[1]], sides[1], "blue", "red", 1))
            seq, picks = 0, {a: [], b: []}
            bans = {}
            for t in (a, b):
                bans[t] = [c for c in fav[t] if rnd.random() < .6 and c not in bans.get(a if t == b else b, [])][:2]
            for t in (a, b):
                while len(bans[t]) < 5:
                    c = rnd.choice(ALL)
                    if c not in used and c not in bans[a] + bans[b]:
                        bans[t].append(c)
            taken = set(bans[a] + bans[b])
            for t in (a, b):
                for r in ROLES:
                    opts = [c for c in pools[t][r] if c not in used and c not in taken] or \
                           [c for c in CHAMPS[r] if c not in used and c not in taken]
                    c = rnd.choice(opts)
                    taken.add(c)
                    picks[t].append((r, c))
            order = [(t, "ban", c) for x, y in zip(bans[a][:3], bans[b][:3]) for t, c in ((a, x), (b, y))]
            turns = [(t, "pick", c) for pair in zip(picks[a], picks[b]) for t, (_, c) in zip((a, b), pair)]
            late_bans = [(t, "ban", c) for x, y in zip(bans[a][3:], bans[b][3:]) for t, c in ((a, x), (b, y))]
            order += turns[:6] + late_bans + turns[6:]  # six bans, six picks, four bans, four picks
            for t, kind, c in order:
                seq += 1
                con.execute("INSERT INTO draft VALUES(?,?,?,?,?)", (g, seq, ids[t], kind, c))
            for t in (a, b):
                for (r, c), name in zip(picks[t], roster[t]):
                    con.execute("INSERT INTO roster VALUES(?,?,?,?,?)", (g, ids[t], f"{ids[t]}-{name}", name, c))
            used.update(c for t in (a, b) for _, c in picks[t])
    con.commit()
    print(f"demo db: {gid} games, {len(TEAMS)} teams")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    make(args.out, args.seed)
