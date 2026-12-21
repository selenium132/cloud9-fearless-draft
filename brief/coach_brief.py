"""One-page opponent draft brief for a League of Legends coach (read in about a minute).

Usage: python3 coach_brief.py <db.sqlite> <opponent_team_id> <out.html>
                              [--us TEAM_ID] [--all-games] [--min-n 8]

Reads the SQLite made by extract_draft.py. By default only games played by the
opponent's latest five players count, so an old roster does not mix into the read.
Sessions GRID marked invalid are left out. Every number is shown as n/N.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import html
import sqlite3
from pathlib import Path

TOP = 5


DATA_NOTE = ("Data: GRID esports data from the Cloud9 x JetBrains hackathon; sessions GRID marked "
             "invalid are left out. Not endorsed by Riot Games.")


def team_games(con, team):
    q = """SELECT game_id, series_id, game_number, started_at, patch, winner_team_id,
                  CASE WHEN team1_id=? THEN team2_id ELSE team1_id END,
                  CASE WHEN team1_id=? THEN team2_name ELSE team1_name END,
                  CASE WHEN team1_id=? THEN team1_side ELSE team2_side END
           FROM games WHERE session_valid=1 AND ? IN (team1_id, team2_id)
           ORDER BY started_at"""
    keys = ("game", "series", "num", "at", "patch", "winner", "opp", "opp_name", "side")
    return [dict(zip(keys, r)) for r in con.execute(q, (team, team, team, team))]


def lineup(con, game, team):
    return {r[0] for r in con.execute(
        "SELECT player_name FROM roster WHERE game_id=? AND team_id=?", (game, team))}


def window(con, team, games, all_games):
    """Latest contiguous run of games played by the latest five players."""
    if all_games or not games:
        return games, None
    end = len(games) - 1
    while end >= 0 and len(lineup(con, games[end]["game"], team)) != 5:
        end -= 1  # skip latest games that have no full roster rows
    if end < 0:
        return games, None
    five = lineup(con, games[end]["game"], team)
    games = games[:end + 1]
    start = end
    while start > 0 and lineup(con, games[start - 1]["game"], team) == five:
        start -= 1
    return games[start:], sorted(five)


def drafts(con, ids):
    out = collections.defaultdict(list)
    marks = ",".join("?" * len(ids))
    for g, seq, t, a, c in con.execute(
            f"SELECT game_id, seq, team_id, action, character FROM draft "
            f"WHERE game_id IN ({marks}) ORDER BY game_id, seq", ids):
        out[g].append((seq, t, a, c))
    return out


def count(games, pred):
    """Champion -> number of games where pred(game, actions) yields it (once per game)."""
    c = collections.Counter()
    for g in games:
        c.update(set(pred(g)))
    return c


def top_with_ties(counter, k=TOP):
    items = sorted(counter.items(), key=lambda x: (-x[1], x[0]))
    if len(items) <= k:
        return items, 0
    cut = items[k - 1][1]
    shown = [x for x in items if x[1] > cut] + [x for x in items if x[1] == cut]
    if len(shown) > k + 3:  # many ties at the cut: show above-cut only and say how many tie
        above = [x for x in items if x[1] > cut]
        return above, len(shown) - len(above)
    return shown, 0


def league_rates(con, team, start, end):
    """Share of team-games (other teams, same dates) with a champion in their first three bans,
    and banned against them by the other side."""
    rows = con.execute("SELECT game_id, team1_id, team2_id FROM games WHERE session_valid=1 "
                       "AND started_at BETWEEN ? AND ?", (start, end)).fetchall()
    d = drafts(con, [r[0] for r in rows])
    first, against, n = collections.Counter(), collections.Counter(), 0
    for g, t1, t2 in rows:
        for me, other in ((t1, t2), (t2, t1)):
            if me == team or other == team:
                continue
            n += 1
            first.update(set(own_bans(d[g], me, 1)))
            against.update({c for _, t, a, c in d[g] if a == "ban" and t == other})
    return {c: v / n for c, v in first.items()}, {c: v / n for c, v in against.items()}, n


def own_bans(d, team, phase):
    bans = [c for _, t, a, c in d if a == "ban" and t == team]
    return bans[:3] if phase == 1 else bans[3:]


def pct(v, n):
    return v / n * 100 if n else 0.0


def esc(s):
    return html.escape(str(s))


def table(title, note, rows, league, cols, league_n):
    """rows: (champion, [count per column]); cols: [(label, N)]; league: champion -> share."""
    head = "".join(f"<th>{esc(lab)}<small>N={n}</small></th>" for lab, n in cols)
    head += f"<th>Other teams<small>N={league_n}</small></th>"
    body = []
    for champ, vals in rows:
        cells = "".join(
            f"<td><span class=bar style='--w:{pct(v, n):.0f}%'></span>{v}/{n}</td>"
            for v, (_, n) in zip(vals, cols))
        cells += f"<td class=lg>{league.get(champ, 0) * 100:.0f}%</td>"
        body.append(f"<tr><th scope=row>{esc(champ)}</th>{cells}</tr>")
    tie = f"<p class=note>{esc(note)}</p>" if note else ""
    return (f"<section><h2>{esc(title)}</h2>{tie}<table><tr><th></th>{head}</tr>"
            + "".join(body) + "</table></section>")


def build(con, team, us=None, all_games=False, min_n=8, source=None):
    allg = team_games(con, team)
    if not allg:
        raise SystemExit(f"no valid games for team {team}")
    games, five = window(con, team, allg, all_games)
    d = drafts(con, [g["game"] for g in games])
    early = [g for g in games if g["num"] <= 2]
    late = [g for g in games if g["num"] >= 3]
    name = con.execute("SELECT CASE WHEN team1_id=? THEN team1_name ELSE team2_name END "
                       "FROM games WHERE ? IN (team1_id, team2_id) ORDER BY started_at DESC "
                       "LIMIT 1", (team, team)).fetchone()[0]

    def by_phase(pred):
        return [count(early, pred), count(late, pred)]

    def rows_for(cs, limit=TOP):
        both = cs[0] + cs[1]
        top, rest = top_with_ties(both, limit)
        return [(champ, [cs[0][champ], cs[1][champ]]) for champ, _ in top], rest

    pools = {}
    for p in five or []:
        pools[p] = collections.Counter(
            r[0] for r in con.execute(
                f"SELECT character FROM roster WHERE team_id=? AND player_name=? AND game_id IN "
                f"({','.join('?' * len(games))})", (team, p, *[g['game'] for g in games])))
    player_top = {}
    for p, pool in pools.items():
        for c, k in pool.items():
            if k > player_top.get(c, ("", 0))[1]:
                player_top[c] = (p, k)
    cols = [("Games 1-2", len(early)), ("Games 3-5", len(late))]
    lg_first, lg_against, lg_n = league_rates(con, team, games[0]["at"][:10], games[-1]["at"][:10] + "T23:59:59")
    order_note = "Sorted by all games. Other teams: share of their team-games on the same dates."
    sections, facts = [], []

    p1 = by_phase(lambda g: own_bans(d[g["game"]], team, 1))
    r, more = rows_for(p1)
    own = p1[0] + p1[1]
    gap1 = sorted(((own[ch] / len(games) - lg_first.get(ch, 0.0), ch) for ch in own if own[ch] >= 5),
                  reverse=True)
    if gap1 and gap1[0][0] > 0 and gap1[0][1] not in [x for x, _ in r]:  # the lead fact's champion is always in its table
        r.append((gap1[0][1], [p1[0][gap1[0][1]], p1[1][gap1[0][1]]]))
    sections.append(table("Their first three bans", order_note + (f" {more} more tie at the cut."
                          if more else ""), r, lg_first, cols, lg_n))
    if gap1 and gap1[0][0] > 0:
        c = gap1[0][1]
        facts.append(f"They spend a first-phase ban on <b>{esc(c)}</b> in {own[c]}/{len(games)} "
                     f"games; other teams do in {lg_first.get(c, 0.0) * 100:.0f}%.")

    vs = by_phase(lambda g: [x for _, t, a, x in d[g["game"]] if a == "ban" and t != team])
    r, more = rows_for(vs)
    total = vs[0] + vs[1]
    gap = sorted(((total[ch] / len(games) - lg_against.get(ch, 0.0), ch) for ch in total
                  if total[ch] >= 5), reverse=True)
    if gap and gap[0][0] > 0 and gap[0][1] not in [x for x, _ in r]:
        r.append((gap[0][1], [vs[0][gap[0][1]], vs[1][gap[0][1]]]))
    sections.append(table("What opponents ban against them", order_note + (f" {more} more tie at the cut."
                          if more else ""), r, lg_against, cols, lg_n))
    if gap and gap[0][0] > 0:
        c = gap[0][1]
        who = ""
        if c in player_top:
            pname, times = player_top[c]
            who = f" ({esc(pname)} played it {times} time{'' if times == 1 else 's'} here)"
        facts.append(f"Opponents ban <b>{esc(c)}</b> against them in {total[c]}/{len(games)} games; "
                     f"other teams lose it in {lg_against.get(c, 0.0) * 100:.0f}% of games{who}.")

    picks = by_phase(lambda g: [x for _, t, a, x in d[g["game"]] if a == "pick" and t == team])
    held = {c: n for c, n in picks[1].items() if picks[0][c] == 0}
    big = {ch: k for ch, k in held.items() if k >= 2}  # a count of 1 is not a pattern: keep it out of the read
    if big:
        shown, _ = top_with_ties(collections.Counter(big), 4)
        facts.append("Picked only in games 3-5 (never in games 1-2 here): "
                     + ", ".join(f"<b>{esc(c)}</b> {n}/{len(late)}" for c, n in shown) + ".")
    if late:
        shown3, more3 = top_with_ties(collections.Counter({ch: k for ch, k in picks[1].items() if k}), 8)
        r3 = [(c, [picks[0][c], n]) for c, n in shown3]
        if r3:
            tie3 = " " + f"{more3} more tie at the cut." if more3 else ""
            sections.append(table("What they pick in games 3-5",
                                  "Sorted by games 3-5." + tie3,
                                  r3, {}, cols, 0).replace("<th>Other teams<small>N=0</small></th>", "")
                            .replace("<td class=lg>0%</td>", ""))
    use = ("<p class=use><b>Games 3-5:</b> a record of what this team picked after its first "
           "choices were used. In a held-out test it did not beat the league-wide pick order.</p>")

    cards = []
    for p, pool in pools.items():
        n = sum(pool.values())
        tops = ", ".join(f"{esc(c)} {k}" for c, k in pool.most_common(4))
        cards.append(f"<div class=card><h3>{esc(p)}</h3><p>{tops}</p>"
                     f"<small>{len(pool)} champions in {n} games</small></div>")
    if cards:
        sections.append("<section><h2>Player pools (games played in this window)</h2>"
                        "<div class=cards>" + "".join(cards) + "</div></section>")

    if us:
        ser = collections.OrderedDict()
        for g in games:
            if g["opp"] == us:
                s = ser.setdefault(g["series"], {"at": g["at"][:10], "w": 0, "l": 0})
                s["w" if g["winner"] == team else "l"] += 1
        if ser:
            us_name = next(g["opp_name"] for g in games if g["opp"] == us)
            li = "".join(f"<li>{v['at']}: {esc(name)} {v['w']}-{v['l']} {esc(us_name)}</li>"
                         for v in ser.values())
            sections.append(f"<section><h2>Series against {esc(us_name)} in this window</h2>"
                            f"<ul>{li}</ul></section>")

    low = [lab for lab, n in cols if n < min_n]
    span = f"{games[0]['at'][:10]} to {games[-1]['at'][:10]}"
    patches = sorted({g['patch'] for g in games}, key=lambda v: tuple(int(x) for x in v.split('.')))
    scope = ("latest lineup: " + ", ".join(esc(p) for p in five)) if five else "all games"
    warn = (f"<p class=warn>Small sample in {', '.join(low)} (under {min_n} games): "
            "read those columns as hints.</p>") if low else ""
    css = """body{font:15px/1.45 system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#1b1b1f}
h1{font-size:24px;margin:0}h2{font-size:16px;margin:18px 0 6px}.meta{color:#555;margin:4px 0 12px}
.read{background:#f3f6fb;border-left:4px solid #2f6fdf;padding:8px 14px 8px 34px}.read li{margin:4px 0}
table{border-collapse:collapse;width:100%}th,td{padding:3px 8px;text-align:left;border-bottom:1px solid #e4e4e8}
td{position:relative;width:34%}.bar{position:absolute;left:0;top:4px;bottom:4px;width:var(--w);background:#dfe8fa;z-index:-1}
th small{display:block;font-weight:400;color:#666}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px}
.card{border:1px solid #e0e0e6;border-radius:6px;padding:6px 10px}.card h3{margin:0;font-size:15px}.card p{margin:4px 0}
.use{margin:6px 0 0;font-size:14px}.lg{color:#555;width:auto}.note,.warn,footer{color:#555;font-size:13px}.warn{color:#8a4b00}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}@media print{body{margin:0}}"""
    ban_sections = "<div class=grid>" + "".join(sections[:2]) + "</div>"
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Draft brief: {esc(name)}</title>
<style>{css}</style>
<h1>Draft brief: {esc(name)}</h1>
<p class=meta>{len({g['series'] for g in games})} series, {len(games)} games, {span}, patches {patches[0]} to {patches[-1]}. Scope: {scope}.</p>
{warn}
<ol class=read>{''.join(f'<li>{f}</li>' for f in facts)}</ol>
{use}
{ban_sections}
{''.join(sections[2:])}
<footer><p>Every series in this data is Fearless: no champion is picked twice in a series, so games 3-5 show what a team turns to once its first choices are used.
n/N counts games, not series. {source or DATA_NOTE}
Built {dt.date.today().isoformat()}.</p></footer></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db"); ap.add_argument("team"); ap.add_argument("out")
    ap.add_argument("--us"); ap.add_argument("--all-games", action="store_true")
    ap.add_argument("--min-n", type=int, default=8)
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    Path(a.out).write_text(build(con, a.team, a.us, a.all_games, a.min_n), encoding="utf-8")


if __name__ == "__main__":
    main()
