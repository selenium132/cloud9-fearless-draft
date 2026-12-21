"""Synthetic test for coach_brief.py: made-up teams and champions, no GRID data."""
from __future__ import annotations

import sqlite3

import coach_brief as cb
import extract_draft as ex


def build():
    con = sqlite3.connect(":memory:")
    con.executescript(ex.SCHEMA)
    old = ["P1", "P2", "P3", "P4", "Old5"]
    new = ["P1", "P2", "P3", "P4", "New5"]
    games = [("s1", "a1", 1, "2026-01-01", old, 1), ("s1", "a2", 2, "2026-01-02", old, 1),
             ("s2", "b1", 1, "2026-02-01", new, 1), ("s2", "b2", 2, "2026-02-01", new, 1),
             ("s2", "b3", 3, "2026-02-01", new, 1), ("s3", "c1", 1, "2026-02-02", new, 0),
             ("s4", "d1", 1, "2026-02-01", None, 1), ("s5", "e1", 1, "2026-02-03", [], 1)]
    for s, g, n, at, five, valid in games:
        t1, t2 = ("X", "Y") if five is None else ("A", "B")
        con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (s, g, n, "16.1", at + "T10:00:00Z", t1, t1, t1 + "lpha", t2, t2 + "eta", "blue", "red", valid))
        for p in five or []:
            con.execute("INSERT INTO roster VALUES(?,?,?,?,?)", (g, "A", p, p, "Zed" if p == "New5" else "Lux"))
        bans_a = ["Ashe", "Bard", "Cleo"] if g != "b3" else ["Dax", "Bard", "Cleo"]
        bans_b = ["Eve", "Fay", "Gus"]
        if five is None:
            bans_a, bans_b = ["Eve", "Ashe", "Hal"], ["Ivo", "Jin", "Kai"]
        seq = 0
        for x, y in zip(bans_a, bans_b):
            seq += 1; con.execute("INSERT INTO draft VALUES(?,?,?,?,?)", (g, seq, t1, "ban", x))
            seq += 1; con.execute("INSERT INTO draft VALUES(?,?,?,?,?)", (g, seq, t2, "ban", y))
        con.execute("INSERT INTO draft VALUES(?,?,?,?,?)", (g, 7, t1, "pick", "Moe" if n >= 3 else "Lux"))
    return con


def test_window_and_counts():
    con = build()
    page = cb.build(con, "A", us="B", min_n=8)
    assert "1 series, 3 games" in page          # old lineup, invalid c1 and rosterless latest e1 are out
    assert "New5" in page and "Old5" not in page
    assert "Zed 3" in page
    assert "<b>Moe</b>" not in page              # n=1 stays out of the read
    assert "What they pick in games 3-5" in page and "<th scope=row>Moe</th>" in page
    assert "Games 3-5:" in page and "did not beat" in page
    assert "Small sample" in page
    first, against, n = cb.league_rates(con, "A", "2026-02-01", "2026-02-01T23:59:59")
    assert n == 2 and first["Eve"] == 0.5 and against["Ivo"] == 0.5   # X-Y game only


def test_ties_at_cut():
    from collections import Counter
    shown, more = cb.top_with_ties(Counter({"a": 5, "b": 4, "c": 3, "d": 3, "e": 2, "f": 2, "g": 2}), 5)
    assert [c for c, _ in shown] == ["a", "b", "c", "d", "e", "f", "g"] and more == 0
    many = Counter({"a": 5, **{chr(98 + i): 1 for i in range(12)}})
    shown, more = cb.top_with_ties(many, 5)
    assert [c for c, _ in shown] == ["a"] and more == 12


if __name__ == "__main__":
    test_window_and_counts(); test_ties_at_cut(); print("ok 2")
