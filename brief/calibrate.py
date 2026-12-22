"""Turn the board's raw scores into "how often this was picked", using older series only.

Usage: python3 calibrate.py <db.sqlite>            # the newest 219 series, shown against what happened
       python3 calibrate.py <db.sqlite> --choose   # which form of table, using older series only

Two tables are fitted on series 365-509 (of 728): one for a single player's share, one for the large
number (the five shares added). A table is a rising curve, so it changes the number and not the order.
Both fits mix the two states the page can be in, before the bans are entered and after.
--choose compares that with a table per state and with no table, inside series 365-509.
"""
from __future__ import annotations

import collections
import sqlite3
import sys

import board_check as bc
import next_pick as np

MIN_BLOCK = 200  # samples behind each point of a table


def banned_by_game(con):
    out = collections.defaultdict(set)
    for game, champ in con.execute("SELECT game_id, character FROM draft WHERE action='ban'"):
        out[game].add(champ)
    return out


def samples(games, picks, role, banned, series_ids):
    """Yield (kind, bans known, series, raw value, happened, rank from 0) for champions left open.
    A champion banned in the game is skipped, since the ban hides the answer."""
    setting = (np.PLAYER_HALF_LIFE, np.ROLE_HALF_LIFE, np.PRIOR)
    for sid, game, _, five, locked, cache in np.scored(games, picks, role, series_ids, setting):
        if len(five) != 5:
            continue
        took = {c for _, _, c in five}
        for known in (False, True):
            closed = locked | banned[game] if known else locked
            for pid, _, champ in five:
                share = bc.shares(cache[pid][0], closed)
                for rank, c in enumerate(sorted(share, key=lambda c: (-share[c], c))):
                    if c not in banned[game]:
                        yield "player", known, sid, share[c], c == champ, rank
            total = bc.board([cache[p][0] for p, _, _ in five], closed)
            for rank, c in enumerate(sorted(total, key=lambda c: (-total[c], c))):
                if c not in banned[game]:
                    yield "team", known, sid, total[c], c in took, rank


def fit(pairs, min_block=MIN_BLOCK):
    """Points [(raw, rate)] of a rising curve: pool neighbors until rates rise and blocks are large enough."""
    blocks = []  # [count, sum of raw, hits]
    for raw, hit in sorted(pairs):
        blocks.append([1, raw, int(hit)])
        while len(blocks) > 1 and blocks[-2][2] * blocks[-1][0] >= blocks[-1][2] * blocks[-2][0]:
            last = blocks.pop()
            blocks[-1] = [a + b for a, b in zip(blocks[-1], last)]
    out = []
    for block in blocks:
        if out and (block[0] < min_block or out[-1][0] < min_block):
            out[-1] = [a + b for a, b in zip(out[-1], block)]
        else:
            out.append(block)
    return [[round(x / n, 5), round(hit / n, 5)] for n, x, hit in out]


def apply(points, value):
    """Read the curve at a raw value: straight lines between points, starting at (0, 0), flat after the last."""
    if value <= 0:
        return 0.0
    if not points:
        return value
    x0 = y0 = 0.0
    for x, y in points:
        if value <= x:
            return y0 + (y - y0) * (value - x0) / (x - x0)
        x0, y0 = x, y
    return y0


STATES = (("open", False), ("banned", True))  # the page before a ban is entered, and after


def pairs_of(rows):
    """{(kind, bans known): [(raw, hit)]} for fitting, from samples()."""
    out = collections.defaultdict(list)
    for kind, known, _, raw, hit, _ in rows:
        if raw > 0:
            out[kind, known].append((raw, hit))
    return out


def two_tables(pairs):
    return {(kind, known): fit(v) for (kind, known), v in pairs.items()}


def one_table(pairs):
    """The earlier form: one table per kind, the two states put together."""
    joined = {kind: fit(pairs[kind, False] + pairs[kind, True]) for kind in ("player", "team")}
    return {(kind, known): joined[kind] for kind in joined for _, known in STATES}


STATES = (("open", False), ("banned", True))  # the page before a ban is entered, and after


def pairs_of(rows):
    """{(kind, bans known): [(raw, hit)]} for fitting, from samples()."""
    out = collections.defaultdict(list)
    for kind, known, _, raw, hit, _ in rows:
        if raw > 0:
            out[kind, known].append((raw, hit))
    return out


def two_tables(pairs):
    return {cell: fit(v) for cell, v in pairs.items()}


def one_table(pairs):
    """The form on the page: one table per kind, the two states put together."""
    joined = {kind: fit(pairs[kind, False] + pairs[kind, True]) for kind in ("player", "team")}
    return {(kind, known): joined[kind] for kind in joined for _, known in STATES}


def tables(games, picks, role, banned):
    """The tables on the page, fitted on series 365-509."""
    fitted = one_table(pairs_of(samples(games, picks, role, banned, np.split(games)[0])))
    return {kind: fitted[kind, False] for kind in ("player", "team")}


def measure(rows, table, kind):
    """(Brier sum, sum over bands of cases x |shown - happened|, cases) for rows [(raw, hit)]."""
    edges = TEAM_EDGES if kind == "team" else PLAYER_EDGES
    shown = [(apply(table, raw) if table else raw, hit) for raw, hit in rows]
    brier = sum((v - hit) ** 2 for v, hit in shown)
    gap = 0.0
    for lo, hi in zip(edges, edges[1:]):
        sub = [(v, hit) for v, hit in shown if lo <= v < hi]
        if sub:
            gap += abs(sum(v for v, _ in sub) - sum(hit for _, hit in sub))
    return brier, gap, len(shown)


def choose(games, picks, role, banned):
    """Pick the form of the tables using series 365-509 only: fit on the first half in date order,
    compare on the second. Rule, written before the first run:
    two tables replace one if, for the large numbers (first three) and for a player's three names, both
    states added up, both Brier and the band gap are lower. A player's state then stays uncorrected if
    no correction is lower than the chosen table on both."""
    tune = np.split(games)[0]
    order = [s for s in dict.fromkeys(g[0] for g in games) if s in tune]
    first, second = set(order[:len(order) // 2]), set(order[len(order) // 2:])
    pairs = pairs_of(samples(games, picks, role, banned, first))
    schemes = {"none": {cell: [] for cell in pairs}, "one": one_table(pairs), "two": two_tables(pairs)}
    held = list(samples(games, picks, role, banned, second))
    print(f"fit on {len(first)} series, compared on the next {len(second)} (both inside series 365-509)")
    result = {}
    for title, kind, depth in (("large numbers, first three", "team", 3), ("one player, three names", "player", 3),
                               ("one player, any open champion (not used to decide)", "player", 10 ** 6)):
        print(f"\n{title}\n  state    cases   " + "".join(f"{name + ': Brier / gap':>24}" for name in schemes))
        total = {name: [0.0, 0.0, 0] for name in schemes}
        for state, known in STATES:
            rows = [(raw, hit) for k, b, _, raw, hit, rank in held if k == kind and b == known and rank < depth and raw > 0]
            line = []
            for name, table in schemes.items():
                got = measure(rows, table[kind, known], kind)
                total[name] = [a + b for a, b in zip(total[name], got)]
                result[title, state, name] = (got[0] / got[2], got[1] / got[2])
                line.append(f"{got[0] / got[2]:.5f} / {got[1] / got[2]:6.2%}")
            print(f"  {state:7} {len(rows):6}   " + "".join(f"{x:>24}" for x in line))
        for name, (brier, gap, n) in total.items():
            result[title, "both", name] = (brier / n, gap / n)
        print("  both             " + "".join(f"{f'{b / n:.5f} / {g / n:6.2%}':>24}" for b, g, n in total.values()))
    return result


def band_rows(rows, edges, show):
    """Per band of the shown value: (label, n, mean shown, share that happened, 95% interval of the gap)."""
    out = []
    for lo, hi in zip(edges, edges[1:]):
        sub = [(sid, hit, show(raw)) for sid, raw, hit in rows if lo <= show(raw) < hi]
        if not sub:
            continue
        gap = np.interval(sub, lambda r: (r[1], 1), lambda r: (r[2], 1))
        label = f"{lo:.0%}-{hi:.0%}" if hi <= 1 else f"{lo:.0%}+"
        out.append((label, len(sub), sum(r[2] for r in sub) / len(sub), sum(r[1] for r in sub) / len(sub), gap))
    return out


PLAYER_EDGES = (0, .05, .1, .15, .2, .25, .3, .35, .4, 1.01)
TEAM_EDGES = (0, .15, .2, .25, .3, .35, .4, .5, 1.01)


def main(db, search=False):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    games, picks = np.load(con)
    role, banned = np.infer_roles(picks), banned_by_game(con)
    if search:
        choose(games, picks, role, banned)
        return
    cal = tables(games, picks, role, banned)
    test = list(samples(games, picks, role, banned, np.split(games)[1]))
    print("tables (raw -> shown):", cal)
    views = (("one player, bans entered", "player", True, 10**6, PLAYER_EDGES),
             ("one player, bans not entered", "player", False, 10**6, PLAYER_EDGES),
             ("one player, bans entered, his three names", "player", True, 3, PLAYER_EDGES),
             ("large numbers (first three), bans not entered", "team", False, 3, TEAM_EDGES),
             ("large numbers (first three), bans entered", "team", True, 3, TEAM_EDGES))
    for title, kind, known, depth, edges in views:
        rows = [(sid, raw, hit) for k, b, sid, raw, hit, rank in test if k == kind and b == known and rank < depth and raw > 0]
        for stage, show in (("before correction", lambda v: v), ("corrected", lambda v, k=kind: apply(cal[k], v))):
            print(f"\n{title}, {stage}")
            for label, n, shown, happened, (lo, hi) in band_rows(rows, edges, show):
                off = "" if lo <= 0 <= hi else "  OFF"
                print(f"  {label:8} n={n:6}  shown {shown:6.1%}  picked {happened:6.1%}  gap {happened - shown:+.1%} [{lo:+.1%}, {hi:+.1%}]{off}")


if __name__ == "__main__":
    main(sys.argv[1], "--choose" in sys.argv)
