"""Tests for the board on made-up data: Fearless locks, no look-ahead, and JS equal to Python."""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import bans
import board_check as bc
import build_board as bb
import calibrate
import make_demo_data as md
import next_pick as np

HERE = Path(__file__).resolve().parent


def made_up():
    path = os.path.join(tempfile.mkdtemp(), "d.sqlite")
    md.make(path)
    return sqlite3.connect(path)


def test_no_look_ahead():
    rows = [(dt.date(2026, 1, 1), "A"), (dt.date(2026, 1, 9), "B"), (dt.date(2026, 1, 10), "C")]
    assert set(np.weigh(rows, dt.date(2026, 1, 9), 45)) == {"A"}


def test_shares_drop_closed_and_sum_to_one():
    s = bc.shares({"A": .5, "B": .3, "C": .2}, {"A"})
    assert "A" not in s and abs(sum(s.values()) - 1) < 1e-9 and abs(s["B"] - .6) < 1e-9


def test_roles_are_recovered_when_the_order_is_mixed():
    games, picks = np.load(made_up())
    truth = {pid: np.ROLES.index(name.split("-")[1]) for five in picks.values() for pid, name, _ in five}
    for i, key in enumerate(sorted(picks)):
        if i % 5 == 0:
            picks[key] = picks[key][::-1]
    assert np.infer_roles(picks) == truth


def test_js_matches_python():
    data = bb.collect(made_up(), "T1", last=3, upcoming="T2")
    assert data["matchups"][0]["record"] == [] and len(data["matchups"]) == 4
    m = data["matchups"][1]
    closed = set(m["record"][0]["us"] + m["record"][0]["them"])
    scores = [{c: p["own"].get(c, [0])[0] + np.PRIOR * m["meta"][p["role"]].get(c, 0)
               for c in set(p["own"]) | set(m["meta"][p["role"]])} for p in m["them"]]
    expected = bc.board(scores, closed)
    code = ("import {board} from './board_logic.js';let t='';for await(const x of process.stdin)t+=x;"
            "const q=JSON.parse(t);console.log(JSON.stringify(board(q.m.them,q.m.meta,q.prior,new Set(q.closed))));")
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=HERE, text=True, check=True, capture_output=True,
                         input=json.dumps({"m": m, "prior": np.PRIOR, "closed": sorted(closed)}))
    got = {x["c"]: x["s"] for x in json.loads(run.stdout)}
    assert set(got) == set(expected) and not closed & set(got)
    assert all(abs(got[c] - expected[c]) < 1e-9 for c in got)


def test_tables_rise_and_read_between_points():
    table = calibrate.fit([(.1, 0), (.1, 1), (.2, 0), (.3, 0), (.4, 1), (.5, 1)], min_block=1)
    assert [y for _, y in table] == sorted(y for _, y in table) and [x for x, _ in table] == sorted(x for x, _ in table)
    points = [[.1, .2], [.3, .4]]
    assert calibrate.apply(points, 0) == 0 and abs(calibrate.apply(points, .05) - .1) < 1e-12
    assert abs(calibrate.apply(points, .2) - .3) < 1e-12 and calibrate.apply(points, .9) == .4


def test_ban_list_uses_only_earlier_games():
    games = [("s", g, 1, at, "T1", "T2") for g, at in (("a", "2026-01-01"), ("b", "2026-01-09"))]
    first = {("a", "T1"): ["A"], ("b", "T1"): ["B"]}
    assert bans.team_bans(games, first, "T1", dt.date(2026, 1, 9)) == (1, {"A": 1})
    assert bans.all_bans(bans.dated_bans(games, first), dt.date(2026, 1, 9), 5) == {"A": 1.0}


def test_js_percentages_and_ban_list_match_python():
    data = bb.collect(made_up(), "T1", last=3, upcoming="T2")
    m = data["matchups"][1]
    closed = set(m["record"][0]["us"] + m["record"][0]["them"])
    values = [0, 1e-6, .004, .05, .11, .2, .33, .47, .8, 2]
    code = ("import {chance,firstBans} from './board_logic.js';let t='';for await(const x of process.stdin)t+=x;"
            "const q=JSON.parse(t);console.log(JSON.stringify({player:q.values.map(v=>chance(q.cal.player,v)),"
            "team:q.values.map(v=>chance(q.cal.team,v)),bans:firstBans(q.m.theirBans,q.m.banShare,q.prior,new Set(q.closed))}));")
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=HERE, text=True, check=True, capture_output=True,
                         input=json.dumps({"m": m, "cal": data["cal"], "values": values, "prior": data["banPrior"], "closed": sorted(closed)}))
    got = json.loads(run.stdout)
    for kind in ("player", "team"):
        assert data["cal"][kind]
        assert all(abs(a - calibrate.apply(data["cal"][kind], v)) < 1e-12 for a, v in zip(got[kind], values))
    scores = bans.mix(m["theirBans"]["bans"], m["banShare"], bans.BAN_PRIOR)
    assert [x["c"] for x in got["bans"]] == bans.top(scores, closed)
    assert all(abs(x["s"] - scores[x["c"]]) < 1e-12 for x in got["bans"]) and not closed & {x["c"] for x in got["bans"]}


def test_a_player_who_has_picked_leaves_the_board():
    code = ("import {board,seats,toTake} from './board_logic.js';"
            "const p=(r,c)=>({role:r,games:9,own:{[c]:[5,9,'2026-01-01']}});const five=[p(0,'A'),p(1,'B')],meta=[{A:.5},{B:.5}];"
            "const s=seats(five,meta,20,['B']);const names=board(five,meta,20,new Set(['B']),s).map(x=>x.c);"
            "console.log(JSON.stringify([[...s],names,toTake(['A'],five,'2026-01-09').name===undefined,"
            "toTake(['A'],five,'2026-01-09',new Set([0])),toTake(['A'],five,'2026-06-01')]));")
    run = subprocess.run(["node", "--input-type=module", "-e", code], cwd=HERE, text=True, check=True, capture_output=True)
    assert json.loads(run.stdout) == [[1], ["A"], True, None, None]


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
    print("ok", len(tests))
