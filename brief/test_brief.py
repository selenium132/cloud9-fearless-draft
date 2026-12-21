"""Synthetic test: two series, games 1-4, made-up names. No GRID data."""
from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import extract_draft as ex
import make_brief as mb


def build(db: str) -> None:
    con = sqlite3.connect(db)
    con.executescript(ex.SCHEMA)
    games = [("s1", "g1", 1), ("s1", "g2", 2), ("s1", "g3", 3), ("s2", "h1", 1), ("s2", "h3", 3), ("s2", "h4", 4)]
    for s, g, n in games:
        con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (s, g, n, "15.1", "", "A", "A", "Alpha", "B", "Beta", "blue", "red", 1))
    early = {"g1": ["Ashe", "Bard"], "g2": ["Ashe", "Cleo"], "h1": ["Ashe", "Bard"]}
    late = {"g3": ["Dax", "Bard"], "h3": ["Dax", "Eve"], "h4": ["Fay", "Eve"]}
    for g, chars in {**early, **late}.items():
        for i, c in enumerate(chars):
            con.execute("INSERT INTO draft VALUES(?,?,?,?,?)", (g, i + 1, "A", "ban", c))
    con.commit()


def test_counts() -> None:
    with tempfile.TemporaryDirectory() as d:
        db = str(Path(d) / "t.sqlite")
        build(db)
        rows = mb.tendencies(sqlite3.connect(db), "A", 5)
        top_early = [r for r in rows if r["phase"] == "G1-2"][0]
        assert (top_early["character"], top_early["n"], top_early["N"]) == ("Ashe", 3, 3)
        top_late = [r for r in rows if r["phase"] == "G3-5"][0]
        assert (top_late["character"], top_late["n"], top_late["N"]) == ("Dax", 2, 3)
        assert all(r["low_sample"] == 1 for r in rows)
        out = Path(d) / "b.html"
        mb.main(db, "A", str(out))
        assert "Alpha" in out.read_text() and "2/3" in out.read_text()


def test_rollback_filter() -> None:
    msg = {"events": [{"type": "team-banned-character", "seriesState": {"games": [
        {"id": "kept", "draftActions": [{"sequenceNumber": 1, "type": "ban", "drafter": {"id": "7"}, "draftable": {"name": "Ashe"}}]},
        {"id": "rolled", "draftActions": [{"sequenceNumber": 1, "type": "ban", "drafter": {"id": "7"}, "draftable": {"name": "Bard"}}]}]}}]}
    assert ex.draft_rows([msg], {"kept"}) == [("kept", 1, "7", "ban", "Ashe")]


def test_first_ban_only_in_full_state() -> None:
    """R10: the first ban of game 1 can be missing from the ban event's own state."""
    first = {"events": [{"type": "team-banned-character", "seriesState": {"games": []}}]}
    full = {"events": [{"type": "game-started-game", "includesFullState": True, "seriesState": {"games": [
        {"id": "g", "draftActions": [{"sequenceNumber": 1, "type": "ban", "drafter": {"id": "7"}, "draftable": {"name": "Ashe"}}]}]}}]}
    assert ex.draft_rows([first, full], {"g"}) == [("g", 1, "7", "ban", "Ashe")]


if __name__ == "__main__":
    test_counts(); test_rollback_filter(); test_first_ban_only_in_full_state(); print("ok 3")
