"""Build the draft board: one HTML file that says what the opponent is likely to pick next.

Usage: python3 build_board.py <db.sqlite> <out.html> --us TEAM_ID [--last 8] [--next TEAM_ID] [--credit TEXT]

--last N   the N most recent series of our team, each seen as it stood before that series began
--next ID  add an upcoming series against this team, using every game in the data
The page holds only counts per player and the draft records of the listed series.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any

import next_pick as np

HERE = Path(__file__).resolve().parent
KEEP = 60  # role champions kept per role
BAN_GAMES = 20


def side(five, before, role, by_player, names):
    """The five players of one team as they stood before a date."""
    rows = []
    for pid in sorted(five, key=lambda p: role[p]):
        past = [(d, c) for d, c in by_player[pid] if d < before]
        count = collections.Counter(c for _, c in past)
        last = {c: d.isoformat() for d, c in past}  # rows are in date order, so the latest date stays
        weight = np.weigh(past, before, np.PLAYER_HALF_LIFE)
        rows.append({"name": names[pid], "role": role[pid], "games": len(past),
                     "own": {c: [round(w, 3), count[c], last[c]] for c, w in weight.most_common()}})
    return rows


def bans_by(con, games, team, before):
    """First three bans of a team in its latest BAN_GAMES games: champion -> games."""
    ids = [g[1] for g in games if team in g[4:] and np.day(g[3]) < before][-BAN_GAMES:]
    count = collections.Counter()
    for gid in ids:
        count.update(c for (c,) in con.execute(
            "SELECT character FROM draft WHERE game_id=? AND team_id=? AND action='ban' ORDER BY seq LIMIT 3", (gid, team)))
    return {"games": len(ids), "bans": dict(count.most_common(8))}


def matchup(con, ctx, us, them, before, played):
    games, picks, role, by_player, by_role, names = ctx

    def five(side_team):
        if played:
            return [p for p, _, _ in picks[played[0][1], side_team]]
        mine = [game for game in games if side_team in game[4:] and len(picks[game[1], side_team]) == 5]
        return [p for p, _, _ in picks[mine[-1][1], side_team]]

    meta = []
    for r in range(5):
        weight = np.weigh(by_role[r], before, np.ROLE_HALF_LIFE)
        total = sum(weight.values())
        meta.append({c: round(w / total, 5) for c, w in weight.most_common(KEEP)})
    record = []
    for g in played:
        entry = {"us": [c for _, _, c in sorted(picks[g[1], us], key=lambda x: role[x[0]])],
                 "them": [c for _, _, c in sorted(picks[g[1], them], key=lambda x: role[x[0]])]}
        for key, team in (("usBans", us), ("themBans", them)):
            entry[key] = [c for (c,) in con.execute("SELECT character FROM draft WHERE game_id=? AND team_id=? "
                                                    "AND action='ban' ORDER BY seq", (g[1], team))]
        record.append(entry)
    return {"date": before.isoformat() if played else "", "asof": before.isoformat(), "them": side(five(them), before, role, by_player, names),
            "us": side(five(us), before, role, by_player, names), "meta": meta,
            "theirBans": bans_by(con, games, them, before), "record": record}


def collect(con, us, last=8, upcoming=None) -> dict[str, Any]:
    games, picks = np.load(con)
    role = np.infer_roles(picks)
    by_player, by_role = np.history(games, picks, role)
    names = {pid: name for five in picks.values() for pid, name, _ in five}
    ctx = (games, picks, role, by_player, by_role, names)
    team_name = {}
    for a, an, b, bn in con.execute("SELECT team1_id, team1_name, team2_id, team2_name FROM games ORDER BY started_at"):
        team_name[a], team_name[b] = an, bn
    series = collections.defaultdict(list)
    for g in games:
        if us in g[4:]:
            series[g[0]].append(g)
    out = []
    if upcoming:
        before = np.day(games[-1][3]) + dt.timedelta(days=1)
        out.append({"opponent": team_name[upcoming], **matchup(con, ctx, us, upcoming, before, [])})
    for sid in sorted(series, key=lambda s: series[s][0][3], reverse=True)[:last]:
        played = sorted(series[sid], key=lambda game: game[2])
        them = next(t for t in played[0][4:] if t != us)
        if all(len(picks[g[1], t]) == 5 for g in played for t in (us, them)):
            out.append({"opponent": team_name[them], **matchup(con, ctx, us, them, np.day(played[0][3]), played)})
    if not out:
        raise SystemExit(f"no series with full line-ups for team {us}")
    return {"us": team_name[us], "prior": np.PRIOR, "matchups": out}


def render(data, credit=""):
    page = (HERE / "board.html").read_text(encoding="utf-8")
    script = (HERE / "board_logic.js").read_text(encoding="utf-8").replace("export ", "")
    view = (HERE / "board_view.js").read_text(encoding="utf-8")
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (page.replace("/*LOGIC*/", script).replace("/*VIEW*/", view)
            .replace("/*DATA*/null", blob).replace("<!--CREDIT-->", credit))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db"); ap.add_argument("out"); ap.add_argument("--us", required=True)
    ap.add_argument("--last", type=int, default=8); ap.add_argument("--next")
    ap.add_argument("--credit", default="")
    a = ap.parse_args(argv)
    data = collect(sqlite3.connect(f"file:{a.db}?mode=ro", uri=True), a.us, a.last, a.next)
    Path(a.out).write_text(render(data, a.credit), encoding="utf-8")
    print(f"{a.out}: {len(data['matchups'])} series")


if __name__ == "__main__":
    main()
