"""Extract LoL draft actions (picks and bans) from GRID event files into SQLite.

Usage: python3 extract_draft.py <starter_dir> <out.sqlite>
Only games listed in meta/games.csv are kept, so rolled-back game starts drop out.
Every event that carries seriesState is read (not only pick/ban events): in 5 of 1,741
games the first ban of game 1 appears only in later full states (R10 check, 12/15).
games.session_valid keeps GRID's valid flag; the brief leaves invalid sessions out.
The output holds GRID-derived data: keep it out of the repository (see README Data).
"""
from __future__ import annotations

import csv
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

SCHEMA = """
CREATE TABLE games(series_id TEXT, game_id TEXT PRIMARY KEY, game_number INT, patch TEXT,
                   started_at TEXT, winner_team_id TEXT, team1_id TEXT, team1_name TEXT,
                   team2_id TEXT, team2_name TEXT, team1_side TEXT, team2_side TEXT,
                   session_valid INT);
CREATE TABLE roster(game_id TEXT, team_id TEXT, player_id TEXT, player_name TEXT,
                    character TEXT, PRIMARY KEY(game_id, player_id));
CREATE TABLE draft(game_id TEXT, seq INT, team_id TEXT, action TEXT, character TEXT,
                   PRIMARY KEY(game_id, seq));
"""


def read_lines(path: Path):
    out = subprocess.run(["zstd", "-dc", str(path)], capture_output=True, check=True).stdout
    for line in out.splitlines():
        if line.strip():
            yield json.loads(line)


def draft_rows(messages, keep: set[str]) -> list[tuple]:
    """Return (game_id, seq, team_id, action, character) from draftActions in seriesState."""
    seen = {}
    for msg in messages:
        for ev in msg.get("events", []):
            for g in (ev.get("seriesState") or {}).get("games") or []:
                if g.get("id") not in keep:
                    continue
                for a in g.get("draftActions") or []:
                    key = (g["id"], int(a["sequenceNumber"]))
                    seen[key] = (g["id"], key[1], str(a["drafter"]["id"]), a["type"],
                                 a["draftable"]["name"])
    return sorted(seen.values())


def main(starter: str, out: str) -> None:
    root = Path(starter)
    con = sqlite3.connect(out)
    con.executescript(SCHEMA)
    keep = set()
    with open(root / "meta" / "games.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] != "lol":
                continue
            keep.add(r["game_id"])
            con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (r["series_id"], r["game_id"], int(r["game_number"]), r["patch"],
                         r["started_at"], r["winner_team_id"], r["team1_id"], r["team1_name"],
                         r["team2_id"], r["team2_name"], r["team1_side"], r["team2_side"],
                         int(r["session_valid"] == "True")))
    with open(root / "meta" / "rosters.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] == "lol" and r["game_id"] in keep:
                con.execute("INSERT OR REPLACE INTO roster VALUES(?,?,?,?,?)",
                            (r["game_id"], r["team_id"], r["player_id"], r["player_name"],
                             r["character_name"]))
    n = 0
    for p in sorted((root / "lol").glob("events_*_grid.jsonl.zst")):
        rows = draft_rows(read_lines(p), keep)
        con.executemany("INSERT OR REPLACE INTO draft VALUES(?,?,?,?,?)", rows)
        n += len(rows)
    con.commit()
    print(f"games={len(keep)} draft_actions={n}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
