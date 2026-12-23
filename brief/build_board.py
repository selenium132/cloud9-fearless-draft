"""Build the draft board: one HTML file that says what the opponent is likely to pick next.

Usage: python3 build_board.py <db.sqlite> <out.html> --us TEAM_ID [--last 8] [--next TEAM_ID] [--credit TEXT]

--last N   the N most recent series of our team, each seen as it stood before that series began
--next ID  add an upcoming series against this team, using every game in the data
The page holds only counts per player and the draft records of the listed series.
"""
from __future__ import annotations

import argparse
import base64
import collections
import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any

import bans
import next_pick as np
import pick_model as pm
import replay

HERE = Path(__file__).resolve().parent
PLANS = HERE / "plans_result.json"  # written by plans.py --save; read here without numpy


def side(past, five, us, them):
    """The five players of one team as they stood before a date, in role order. us, them: seen from the other side."""
    seat, signals = past.signals(five, us, them)
    weights, rows = pm.load("weights"), []
    fixed = {stage: pm.fixed_scores(signals, weights[stage]) for stage in pm.STAGES}
    for i in sorted(range(5), key=lambda k: seat[k]):
        pid, name = five[i][:2]
        games = past.own[pid]
        count, last, weight = collections.Counter(), {}, collections.Counter()
        for _, age, champ in games:  # in date order, so the latest date stays
            count[champ] += 1
            weight[champ] += .5 ** (age / 45)
            last[champ] = (past.before - dt.timedelta(days=age)).isoformat()
        rows.append({"name": name, "role": seat[i], "games": len(games),
                     "own": {c: [round(w, 3), count[c], last[c]] for c, w in weight.most_common()},
                     "fixed": [[round(fixed[stage][i][c], 3) if c in fixed[stage][i] else None for c in past.data.champions] for stage in pm.STAGES]})
    return rows


def matchup(data, ban_data, us, them, before, played):
    first, ban_rows = ban_data

    def five(team):
        games = played or [g for g in data.games if team in g[4:] and len(data.picks[g[1], team]) == 5][-1:]
        return data.picks[games[0][1], team]

    past = pm.Past(data, before)
    theirs, ours = side(past, five(them), us, them), side(past, five(us), them, us)

    def in_row_order(team, picks):
        """This game's champions in the order of the players on the page; a substitute takes the empty place."""
        seat, champ = np.line_up(five(team), past.role), {pid: c for pid, _, c in picks}
        order = [five(team)[k][0] for k in sorted(range(5), key=lambda k: seat[five(team)[k][0]])]
        spare = [c for pid, c in champ.items() if pid not in order]
        return [champ[pid] if pid in champ else spare.pop(0) for pid in order]

    record = []
    for g in played:
        entry = {}
        for key, team in (("us", us), ("them", them)):
            entry[key] = in_row_order(team, data.picks[g[1], team])
            entry[key + "Bans"] = data.bans(g[1], team)
        record.append(entry)
    their_games, their_bans = bans.team_bans(data.games, first, them, before)
    return {"date": before.isoformat() if played else "", "asof": before.isoformat(), "them": theirs, "us": ours,
            "share": [{c: round(v, 5) for c, v in row.items()} for row in past.share],
            "open": [{c: round(v, 5) for c, v in row.items()} for row in past.open[20]],
            "theirBans": {"games": their_games, "bans": dict(sorted(their_bans.items()))},
            "banShare": {c: round(v, 6) for c, v in sorted(bans.all_bans(ban_rows, before, bans.BAN_HALF_LIFE).items())},
            "record": record}


def collect(con, us, last=8, upcoming=None) -> dict[str, Any]:
    data = pm.Data(con)
    first = bans.first_bans(con)
    ban_data = first, bans.dated_bans(data.games, first)
    team_name = {}
    for a, an, b, bn in con.execute("SELECT team1_id, team1_name, team2_id, team2_name FROM games ORDER BY started_at"):
        team_name[a], team_name[b] = an, bn
    out = []
    if upcoming:
        before = np.day(data.games[-1][3]) + dt.timedelta(days=1)
        out.append({"opponent": team_name[upcoming], **matchup(data, ban_data, us, upcoming, before, [])})
    ours = [played for played in data.series.values() if us in played[0][4:]]
    for played in sorted(ours, key=lambda p: p[0][3], reverse=True)[:last]:
        them = next(t for t in played[0][4:] if t != us)
        if all(len(data.picks[g[1], t]) == 5 for g in played for t in (us, them)):
            out.append({"opponent": team_name[them], **matchup(data, ban_data, us, them, np.day(played[0][3]), played)})
    if not out:
        raise SystemExit(f"no series with full line-ups for team {us}")
    weights = pm.load("weights")
    return {"us": team_name[us], "champions": data.champions, "banPrior": bans.BAN_PRIOR, "curves": pm.load("curves"),
            "series": [[weights[stage][name] for name in pm.SERIES_SIGNALS] for stage in pm.STAGES],
            "track": track(), "plans": json.loads(PLANS.read_text(encoding="utf-8")), "matchups": out}


def track():
    """phase -> what the page says about its own record, from replay_result.json."""
    saved = json.loads(replay.RESULT.read_text(encoding="utf-8"))
    out = {"series": saved["series"], "row": saved["hits"]["all games/six"]["board_player"]}
    for phase in pm.PHASES:
        out[phase] = {key: {"n": r["shown"], "board": round(r["board"], 6), "role": round(r["role"], 6), "open": round(r["open"], 6),
                            "gap": [round(x, 6) for x in r["over_role"]], "gapOpen": [round(x, 6) for x in r["over_open"]]}
                      for key, games in (("all", "all games"), ("early", "games 1-2"), ("late", "games 3-5"))
                      for r in [saved["hits"][f"{games}/{phase}"]]}
    return out


def render(data, credit=""):
    page = (HERE / "board.html").read_text(encoding="utf-8")
    script = (HERE / "board_logic.js").read_text(encoding="utf-8").replace("export ", "")
    strip = (HERE / "series_strip.js").read_text(encoding="utf-8").replace("export ", "")
    view = (HERE / "board_view.js").read_text(encoding="utf-8")
    fonts = "".join('@font-face{font-family:"Barlow Semi Condensed";font-weight:%s;src:url(data:font/woff2;base64,%s)}'
                    % (w, base64.b64encode((HERE / "fonts" / f"bsc{w}.woff2").read_bytes()).decode()) for w in (500, 700))
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (page.replace("/*FONTS*/", fonts).replace("/*LOGIC*/", script).replace("/*STRIP*/", strip).replace("/*VIEW*/", view)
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
