"""Build a one-page HTML opponent brief from the SQLite made by extract_draft.py.

Usage: python3 make_brief.py <db.sqlite> <opponent_team_id> <out.html> [top=5] [min_n=5]
Answers two questions with sample sizes: which picks/bans repeat most, and how they
shift between games 1-2 and Fearless games 3-5.
"""
from __future__ import annotations

import html
import sqlite3
import sys
from pathlib import Path

SQL = (Path(__file__).with_name("brief.sql")).read_text(encoding="utf-8")


def tendencies(con, team: str, min_n: int):
    cur = con.execute(SQL, {"team": team, "min_n": min_n})
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def team_name(con, team: str) -> str:
    r = con.execute("SELECT team1_name FROM games WHERE team1_id=? UNION "
                    "SELECT team2_name FROM games WHERE team2_id=? LIMIT 1", (team, team)).fetchone()
    return r[0] if r else team


def render(name: str, rows, top: int) -> str:
    parts = [f"<h1>Opponent brief: {html.escape(name)}</h1>"]
    for phase in ("G1-2", "G3-5"):
        for action in ("ban", "pick"):
            sel = [r for r in rows if r["phase"] == phase and r["action"] == action][:top]
            parts.append(f"<h2>{phase} {action}s</h2>")
            if not sel:
                parts.append("<p>No games in this phase.</p>")
                continue
            flag = " (low sample)" if sel[0]["low_sample"] else ""
            parts.append(f"<p>N = {sel[0]['N']} games{flag}</p><table><tr><th>Champion</th>"
                         "<th>n/N</th><th>Series</th></tr>")
            for r in sel:
                parts.append(f"<tr><td>{html.escape(r['character'])}</td><td>{r['n']}/{r['N']}</td>"
                             f"<td>{html.escape(r['series'])}</td></tr>")
            parts.append("</table>")
    return "<!doctype html><meta charset=utf-8><title>Opponent brief</title>" + "\n".join(parts)


def main(db: str, team: str, out: str, top: int = 5, min_n: int = 5) -> None:
    con = sqlite3.connect(db)
    Path(out).write_text(render(team_name(con, team), tendencies(con, team, min_n), top),
                         encoding="utf-8")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], *(int(x) for x in a[3:5]))
