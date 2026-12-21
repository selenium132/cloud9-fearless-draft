"""One HTML file with a team selector: pick any team and read its draft brief.

Usage: python3 coach_brief_all.py <db.sqlite> <out.html> [--min-games 8] [--all-games] [--title TEXT]

Builds each team's brief with coach_brief.build and puts them in one page.
The page needs no server and sends nothing anywhere.
"""
from __future__ import annotations

import argparse
import html
import re
import sqlite3
from pathlib import Path

import coach_brief as cb


def teams(con, min_games):
    q = """SELECT t, MAX(n), COUNT(*) FROM (
             SELECT team1_id t, team1_name n FROM games WHERE session_valid=1
             UNION ALL SELECT team2_id, team2_name FROM games WHERE session_valid=1)
           GROUP BY t HAVING COUNT(*) >= ?"""
    return sorted(con.execute(q, (min_games,)).fetchall(), key=lambda r: r[1].lower())


def build_all(con, min_games=8, all_games=False, title="Draft brief", notice=""):
    css, items = "", []
    for tid, name, n in teams(con, min_games):
        try:
            page = cb.build(con, tid, all_games=all_games,
                            source="Data: made-up teams, players and champions." if notice else None)
        except SystemExit:
            continue
        m = re.search(r"<style>(.*?)</style>(.*)</html>", page, re.S)
        if m is None:
            continue
        css = css or m.group(1)
        items.append((tid, name, n, m.group(2)))
    if not items:
        raise SystemExit("no team has enough games")
    opts = "".join(f"<option value={i}>{html.escape(name)} ({n} games)</option>"
                   for i, (_, name, n, _) in enumerate(items))
    tpls = "".join(f"<template id=t{i}>{body}</template>" for i, (_, _, _, body) in enumerate(items))
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>{css}.pick{{max-width:980px;margin:16px auto 0;padding:0 16px}}.pick select{{font-size:16px;padding:4px 8px}}</style>
<div class=pick>{f"<p class=warn>{html.escape(notice)}</p>" if notice else ""}<label>Opponent <select id=team>{opts}</select></label></div>
<div id=out></div>{tpls}
<script>
const sel=document.getElementById('team'),out=document.getElementById('out');
function show(){{out.replaceChildren(document.getElementById('t'+sel.value).content.cloneNode(true));
history.replaceState(null,'','#'+sel.value);}}
sel.addEventListener('change',show);
const h=location.hash.slice(1);if(h&&document.getElementById('t'+h))sel.value=h;
show();
</script></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db"); ap.add_argument("out")
    ap.add_argument("--min-games", type=int, default=8)
    ap.add_argument("--all-games", action="store_true")
    ap.add_argument("--title", default="Draft brief")
    ap.add_argument("--notice", default="")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    Path(a.out).write_text(build_all(con, a.min_games, a.all_games, a.title, a.notice), encoding="utf-8")


if __name__ == "__main__":
    main()
