"""Tests for the made-up demo data and the all-teams page. No GRID data."""
from __future__ import annotations

import os
import sqlite3
import tempfile

import coach_brief_all as ca
import make_demo_data as md


def test_demo_and_all_teams():
    path = os.path.join(tempfile.mkdtemp(), "d.sqlite")
    md.make(path)
    con = sqlite3.connect(path)
    # Fearless: no champion picked twice inside a series
    for (s,) in con.execute("SELECT DISTINCT series_id FROM games").fetchall():
        picks = [r[0] for r in con.execute(
            "SELECT character FROM draft WHERE action='pick' AND game_id IN "
            "(SELECT game_id FROM games WHERE series_id=?)", (s,))]
        assert len(picks) == len(set(picks)), s
    page = ca.build_all(con, notice="Made-up data")
    assert page.count("<template") == len(md.TEAMS) and "Made-up data" in page
    for name in md.TEAMS:
        assert name in page
    assert "/Users/" not in page


if __name__ == "__main__":
    test_demo_and_all_teams(); print("ok demo")
