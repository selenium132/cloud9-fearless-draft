"""Tests for the board and its replay on made-up data: Fearless locks, no look-ahead, and JS equal to Python."""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import bans
import build_board as bb
import calibrate
import make_demo_data as md
import next_pick as np
import pick_model as pm
import replay

HERE = Path(__file__).resolve().parent


def made_up():
    path = os.path.join(tempfile.mkdtemp(), "d.sqlite")
    md.make(path)
    return sqlite3.connect(path)


def test_no_look_ahead():
    rows = [(dt.date(2026, 1, 1), "A"), (dt.date(2026, 1, 9), "B"), (dt.date(2026, 1, 10), "C")]
    assert set(np.weigh(rows, dt.date(2026, 1, 9), 45)) == {"A"}


def test_shares_drop_closed_and_sum_to_one():
    s = pm.shares({"A": 2.0, "B": 1.0, "C": 0.0}, {"A"})
    assert "A" not in s and abs(sum(s.values()) - 1) < 1e-9 and abs(s["B"] / s["C"] - 2.718281828) < 1e-6


def test_a_new_player_takes_the_free_role():
    five = [("a", "", "x"), ("b", "", "x"), ("new", "", "x"), ("d", "", "x"), ("e", "", "x")]
    assert np.line_up(five, {"a": 0, "b": 2, "d": 3, "e": 4}) == {"a": 0, "b": 2, "new": 1, "d": 3, "e": 4}


def test_later_games_do_not_change_what_was_shown():
    """Rewrite every game from a series' date on (roles, picks, bans); the look before its first ban must stay the same."""
    con = made_up()
    data = pm.Data(con)
    sid = list(data.series)[40]
    first = data.series[sid][0]
    day = first[3][:10]
    weights = {"board": pm.load("weights")}
    shown = [r.names for r in replay.run(data, {sid}, weights, ("before",))[0]["board"] if r.game == 1]
    con.execute("UPDATE roster SET character='Opal' || substr(character, -1) WHERE game_id IN "
                "(SELECT game_id FROM games WHERE substr(started_at, 1, 10) >= ?)", (day,))
    con.execute("DELETE FROM games WHERE substr(started_at, 1, 10) > ?", (day,))
    con.execute("UPDATE draft SET character='Later release ' || seq WHERE game_id IN "
                "(SELECT game_id FROM games WHERE substr(started_at, 1, 10) >= ?)", (day,))
    changed = pm.Data(con)
    assert any(c.startswith("Later release") for c in changed.champions)
    again = [r.names for r in replay.run(changed, {sid}, weights, ("before",))[0]["board"] if r.game == 1]
    assert len(shown) == 2 and shown == again
    past = pm.Past(data, np.day(first[3]))
    assert past.games and all(np.day(g[3]) < np.day(first[3]) for g, _ in past.games)


def test_a_name_banned_later_counts_as_a_miss():
    data = pm.Data(made_up())
    rows, _ = replay.run(data, set(list(data.series)[-3:]), {"board": pm.load("weights")}, ("before",))
    assert all(len(r.names) == 3 for r in rows["board"])
    result = replay.compare(rows, "before")
    assert result["shown"] == 3 * len(rows["board"])
    assert abs(result["board"] * result["shown"] - sum(c in r.picked for r in rows["board"] for c, _ in r.names)) < 1e-9


def test_roles_are_recovered_when_the_order_is_mixed():
    games, picks = np.load(made_up())
    truth = {pid: np.ROLES.index(name.split("-")[1]) for five in picks.values() for pid, name, _ in five}
    for i, key in enumerate(sorted(picks)):
        if i % 5 == 0:
            picks[key] = picks[key][::-1]
    assert np.infer_roles(picks) == truth


def run_js(code, data):
    run = subprocess.run(["node", "--input-type=module", "-e", "let t='';for await(const x of process.stdin)t+=x;const q=JSON.parse(t);" + code],
                         cwd=HERE, text=True, check=True, capture_output=True, input=json.dumps(data))
    return json.loads(run.stdout)


def test_js_matches_python():
    """The page's board for game 2 of a played series, at every stage, against the board that replay.py scores."""
    con = made_up()
    page, data = bb.collect(con, "T1", last=3, upcoming="T2"), pm.Data(con)
    assert page["matchups"][0]["record"] == [] and len(page["matchups"]) == 4
    m = page["matchups"][1]
    played = max((p for p in data.series.values() if "T1" in p[0][4:]), key=lambda p: p[0][3])
    them, two = next(t for t in played[0][4:] if t != "T1"), played[1]
    rows, _ = replay.run(data, {played[0][0]}, {"board": pm.load("weights")}, ("before", "six", "ten"))
    mine = [i for i, team in enumerate(two[4:]) if team == them][0]
    draft = data.draft[two[1]]
    for at, (moment, known) in enumerate(replay.KNOWN.items()):
        want = [r for r in rows["board"] if r.game == 2 and r.moment == moment][mine]
        closed = sorted(data.gone[two[1]] | {c for _, _, c in draft[:known]})
        theirs = [c for a, team, c in draft[:known] if a == "pick" and team == them]
        got = run_js("""const {board, scores, seats} = await import('./board_logic.js');
            const n = l => Object.fromEntries(l.map(c => [c, 1]));
            const s = scores(q.m.them, q.champions, q.at, q.series, n(q.m.record[0].usBans), n(q.m.record[0].themBans));
            console.log(JSON.stringify(board(s, new Set(q.closed), seats(s, q.theirs)).slice(0, 3).map(x => [x.c, x.s])));""",
                     {"m": m, "champions": page["champions"], "at": at, "series": page["series"][at], "closed": closed, "theirs": theirs})
        assert [c for c, _ in got] == [c for c, _ in want.names]
        assert all(abs(a - b) < 2e-3 for (_, a), (_, b) in zip(got, want.names))  # the page keeps three decimals


def test_js_plain_lists_match_the_replay():
    """The two lists without the opponent, before the bans and after ten bans with three picks in."""
    con = made_up()
    page, data = bb.collect(con, "T1", last=1), pm.Data(con)
    m = page["matchups"][0]
    played = max((p for p in data.series.values() if "T1" in p[0][4:]), key=lambda p: p[0][3])
    them, two = next(t for t in played[0][4:] if t != "T1"), played[1]
    rows, _ = replay.run(data, {played[0][0]}, {}, ("before", "ten"))
    mine = [i for i, team in enumerate(two[4:]) if team == them][0]
    for moment, known in (("before", 0), ("ten", 16)):
        draft = data.draft[two[1]][:known]
        for name, key in (("role", "share"), ("open", "open")):
            want = [r for r in rows[name] if r.game == 2 and r.moment == moment][mine]
            got = run_js("const {plainList} = await import('./board_logic.js');"
                         "console.log(JSON.stringify(plainList(q.rates, q.them, new Set(q.closed), q.theirs)));",
                         {"rates": m[key], "them": m["them"], "closed": sorted(data.gone[two[1]] | {c for _, _, c in draft}),
                          "theirs": [c for a, t, c in draft if a == "pick" and t == them]})
            assert got == [c for c, _ in want.names], (moment, name)


def test_js_next_game_matches_python():
    """The rest of a game played with the same noise in both languages: what is open next, and what they pick."""
    try:
        import numpy
        import plans
    except ModuleNotFoundError:
        print("test_js_next_game_matches_python left out: it needs numpy")
        return
    con = made_up()
    page, data = bb.collect(con, "T1", last=1), pm.Data(con)
    m, names = page["matchups"][0], page["champions"]
    noise = numpy.random.default_rng(3).gumbel(size=(30, 10, len(names)))
    five = {key: [dict(zip(names, p["fixed"][0])) for p in m[key]] for key in ("them", "us")}
    five = {key: [{c: s for c, s in p.items() if s is not None} for p in v] for key, v in five.items()}
    closed, locked = set(names[:4]), set(names[:3])
    want = plans.ahead([(five["them"], five["us"], {2}), (five["us"], five["us"], {0, 4})], names, closed, locked, noise)
    got = run_js("""const {ahead, scores} = await import('./board_logic.js');
        const s = five => scores(five, q.names, 0, [0, 0]);
        const teams = [{now: s(q.m.them), next: s(q.m.us), seated: new Set([2])}, {now: s(q.m.us), next: s(q.m.us), seated: new Set([0, 4])}];
        const r = ahead(teams, q.names, new Set(q.closed), new Set(q.locked), Float64Array.from(q.noise));
        console.log(JSON.stringify([Object.fromEntries(r.open), Object.fromEntries(r.theirs)]));""",
                 {"m": m, "names": names, "closed": sorted(closed), "locked": sorted(locked), "noise": noise.ravel().tolist()})
    for a, b in zip(got, want):
        assert all(abs(a[c] - b[c]) < 1e-9 for c in names)
    assert all(want[0][c] == 0 for c in locked) and abs(sum(want[0].values()) - (len(names) - 3 - 7)) < 1e-9


def test_a_row_shown_for_a_player_who_has_picked_is_a_miss():
    """The page guesses who has picked. A wrong guess leaves a row standing: its names count as misses."""
    scores = [{"A": 3.0, "B": 0.0, "C": 0.0}, {"A": 0.0, "B": 1.0, "C": 0.0}]
    five = [("p", "", "B"), ("q", "", "A")]  # q really picked A; the page gives A to p
    _, rows = replay.look(five, scores, {"A"}, ["A"], {"B"})
    assert rows[0] == (True, []) and not rows[1][0] and [hit for _, hit in rows[1][1]] == [False, False]


def test_tables_rise_and_read_between_points():
    table = calibrate.curve([(.1, 0), (.1, 1), (.2, 0), (.3, 0), (.4, 1), (.5, 1)], min_block=1)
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
    page = bb.collect(made_up(), "T1", last=3, upcoming="T2")
    m = page["matchups"][1]
    closed = set(m["record"][0]["us"] + m["record"][0]["them"])
    points = [(0, 0, 0), (5, 0, 0), (6, 0, 0), (6, 0, 1), (6, 1, 2), (6, 3, 6), (9, 3, 6), (10, 3, 6)]
    values = [0, 1e-6, .004, .05, .11, .2, .33, .47, .8, 2]
    got = run_js("""const {chance, firstBans, phase} = await import('./board_logic.js');
        const read = Object.entries(q.curves).map(([k, v]) => [k, v.team, v.player]);
        console.log(JSON.stringify({read: read.map(([k, a, b]) => [k, q.values.map(x => chance(a, x)), q.values.map(x => chance(b, x))]),
          phases: q.points.map(x => phase(...x)),
          bans: firstBans(q.m.theirBans, q.m.banShare, q.prior, new Set(q.closed))}));""",
                 {"m": m, "curves": page["curves"], "values": values, "prior": page["banPrior"], "closed": sorted(closed), "points": points})
    assert [k for k, *_ in got["read"]] == list(pm.PHASES)
    for name, team, player in got["read"]:
        for kind, line in (("team", team), ("player", player)):
            assert all(abs(a - calibrate.apply(page["curves"][name][kind], v)) < 1e-12 for a, v in zip(line, values))
    assert got["phases"] == [pm.phase(*x) for x in points] == ["before", "before", "six", "six", "picking", "second", "second", "ten"]
    scores = bans.mix(m["theirBans"]["bans"], m["banShare"], bans.BAN_PRIOR)
    assert [x["c"] for x in got["bans"]] == bans.top(scores, closed)
    assert all(abs(x["s"] - scores[x["c"]]) < 1e-12 for x in got["bans"]) and not closed & {x["c"] for x in got["bans"]}


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
    print("ok", len(tests))
