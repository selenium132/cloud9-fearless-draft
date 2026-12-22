"""Which champions is a team likely to ban first? The team's own record mixed with what all teams ban.

Usage: python3 bans.py <db.sqlite> [--search]
score = (team's first-three bans in its latest BAN_GAMES games + BAN_PRIOR * share of all teams' first-three bans)
        / (all of the team's first-three bans in those games + BAN_PRIOR)
The all-team share counts a game BAN_HALF_LIFE days old as half. Champions already picked in the
series are removed. --search chooses the two constants on series 365-509 only; without it the
newest 219 series are scored with the constants below.
"""
from __future__ import annotations

import collections
import itertools
import sqlite3
import sys

import next_pick as np

BAN_GAMES = 20
BAN_HALF_LIFE = 5
BAN_PRIOR = 120
SHOWN = 5


def first_bans(con):
    """(game, team) -> the first three champions that team banned."""
    out = collections.defaultdict(list)
    for game, team, champ in con.execute("SELECT game_id, team_id, character FROM draft WHERE action='ban' ORDER BY game_id, seq"):
        if len(out[game, team]) < 3:
            out[game, team].append(champ)
    return out


def team_bans(games, first, team, before):
    """(games counted, champion -> first-three bans) in the team's latest BAN_GAMES games before a date."""
    ids = [g[1] for g in games if team in g[4:] and np.day(g[3]) < before][-BAN_GAMES:]
    return len(ids), collections.Counter(c for i in ids for c in first.get((i, team), []))


def dated_bans(games, first):
    return [(np.day(g[3]), c) for g in games for team in g[4:] for c in first.get((g[1], team), [])]


def all_bans(rows, before, half_life):
    """champion -> share of all teams' first-three bans before a date, recent games counting more."""
    weight = np.weigh(rows, before, half_life)
    total = sum(weight.values())
    return {c: w / total for c, w in weight.items()} if total else {}


def mix(count, share, prior):
    total = sum(count.values())
    return {c: (count.get(c, 0) + prior * share.get(c, 0)) / (total + prior) for c in set(count) | set(share)
            if total + prior}


def top(scores, locked, k=SHOWN):
    return np.top_open(scores, locked, k)


def old_list(count, locked):
    """The list the page showed before 12/22: the team's eight most common, minus the closed ones."""
    return [c for c, _ in count.most_common(8) if c not in locked][:SHOWN]


def evaluate(games, picks, first, series_ids, half_life, prior):
    """One row per team-game: (series, game number, hits of old list, hits of all-team list,
    hits of mixed list, bans to find)."""
    rows = dated_bans(games, first)
    series = collections.defaultdict(list)
    for g in games:
        if g[0] in series_ids:
            series[g[0]].append(g)
    out = []
    for sid, played in series.items():
        start = min(np.day(g[3]) for g in played)
        share = all_bans(rows, start, half_life)
        count = {t: team_bans(games, first, t, start)[1] for g in played for t in g[4:]}
        locked = set()
        for _, game, number, _, *teams in played:
            for team in teams:
                real = first.get((game, team), [])
                if real:
                    lists = (old_list(count[team], locked), top(share, locked), top(mix(count[team], share, prior), locked))
                    out.append((sid, number, *(sum(c in names for c in real) for names in lists), len(real)))
            locked |= {c for team in teams for _, _, c in picks[game, team]}
    return out


def rate(rows, i):
    n = sum(r[5] for r in rows)
    return sum(r[i] for r in rows) / n if n else 0.0


def main(db, search=False):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    games, picks = np.load(con)
    first = first_bans(con)
    tune, test = np.split(games)
    if search:
        table = []
        for half, prior in itertools.product((3, 5, 10, 20, 40, 90), (3, 10, 20, 30, 60, 120, 240)):
            rows = evaluate(games, picks, first, tune, half, prior)
            table.append((round(rate(rows, 4), 5), half, prior, round(rate(rows, 3), 5), round(rate(rows, 2), 5)))
        print("tuning slice only (mixed, half-life, prior, all-team, old):")
        for row in sorted(table, reverse=True)[:8]:
            print(" ", row)
        print("best all-team half-life on the tuning slice:", max((r[3], r[1]) for r in table))
        return
    rows = evaluate(games, picks, first, test, BAN_HALF_LIFE, BAN_PRIOR)
    print(f"newest {len(test)} series, {len(rows)} team-games; share of the first three bans found in a list of {SHOWN}")
    for name, sub in (("games 1-2", [r for r in rows if r[1] < 3]), ("games 3-5", [r for r in rows if r[1] > 2]), ("all", rows)):
        print(f"{name:10} team only {rate(sub, 2):.3f}  all teams {rate(sub, 3):.3f}  mixed {rate(sub, 4):.3f}")
        for label, a, b in (("mixed - team only", 4, 2), ("mixed - all teams", 4, 3), ("all teams - team only", 3, 2)):
            lo, hi = np.interval(sub, lambda r: (r[a], r[5]), lambda r: (r[b], r[5]))
            print(f"           {label:22} {rate(sub, a) - rate(sub, b):+.3f} [{lo:+.3f}, {hi:+.3f}]")


if __name__ == "__main__":
    main(sys.argv[1], "--search" in sys.argv)
