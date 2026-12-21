"""Which champions is each opposing player likely to pick next, once Fearless has locked some?

Usage: python3 next_pick.py <db.sqlite> [--search]   # held-out check, prints a table

estimate() blends two recency-weighted counts:
  player: this player's own games on the champion (a game PLAYER_HALF_LIFE days old counts half)
  role:   share of all picks in the player's role, every team (ROLE_HALF_LIFE days)
  score = (player_weight + PRIOR * role_share) / (player_total + PRIOR)
Champions already picked in the series are removed afterwards. Bans are not predicted.
The three constants were chosen on series 365-509 (of 728) and scored on the newest 219.
"""
from __future__ import annotations

import collections
import datetime as dt
import itertools
import random
import sqlite3
import sys

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")
PLAYER_HALF_LIFE = 45
ROLE_HALF_LIFE = 10
PRIOR = 20


def day(stamp):
    return dt.date.fromisoformat(stamp[:10])


def load(con):
    """Return (games, picks); picks[game, team] = [(player_id, player_name, champion)]."""
    games = con.execute("SELECT series_id, game_id, game_number, started_at, team1_id, team2_id "
                        "FROM games WHERE session_valid=1 ORDER BY started_at, game_number").fetchall()
    picks = collections.defaultdict(list)
    for game, team, pid, name, champ in con.execute(
            "SELECT game_id, team_id, player_id, player_name, character FROM roster ORDER BY rowid"):
        if champ:  # a few roster rows have no champion
            picks[game, team].append((pid, name, champ))
    return games, picks


def infer_roles(picks, rounds=5):
    """Player -> role index. The data has no role column and the roster order is not always
    Top/Jungle/Mid/Bot/Support, so start from the order and let shared champions vote."""
    votes = collections.defaultdict(collections.Counter)
    for five in picks.values():
        if len(five) == 5:
            for i, (_, _, champ) in enumerate(five):
                votes[champ][i] += 1
    role = {}
    for _ in range(rounds):
        per_player = collections.defaultdict(collections.Counter)
        for five in picks.values():
            for pid, _, champ in five:
                total = sum(votes[champ].values()) or 1
                for i, k in votes[champ].items():
                    per_player[pid][i] += k / total
        role = {pid: c.most_common(1)[0][0] for pid, c in per_player.items() if c}
        votes = collections.defaultdict(collections.Counter)
        for five in picks.values():
            for pid, _, champ in five:
                if pid in role:
                    votes[champ][role[pid]] += 1
    return role


def estimate(player, role, prior=PRIOR):
    """Champion -> score, from the player's counts and the role's counts."""
    n, total = sum(player.values()), sum(role.values())
    return {c: (player.get(c, 0) + (prior * role.get(c, 0) / total if total else 0)) / (n + prior)
            for c in set(player) | set(role)}


def top_open(scores, locked, k=3):
    return sorted((c for c in scores if c not in locked), key=lambda c: (-scores[c], c))[:k]


def history(games, picks, role):
    by_player, by_role = collections.defaultdict(list), collections.defaultdict(list)
    for _, game, _, at, *teams in games:
        for team in teams:
            for pid, _, champ in picks[game, team]:
                by_player[pid].append((day(at), champ))
                by_role[role.get(pid)].append((day(at), champ))
    return by_player, by_role


def weigh(rows, before, half_life):
    """Champion -> summed weight of the games played before a date."""
    out = collections.Counter()
    for d, c in rows:
        age = (before - d).days
        if age > 0:
            out[c] += .5 ** (age / half_life)
    return out


def scored(games, picks, role, series_ids, setting):
    """Yield (series, game number, team, five, locked, estimates) for every team-game.
    estimates[player_id] = (blend, role only); both use only games before the series."""
    player_half, role_half, prior = setting
    by_player, by_role = history(games, picks, role)
    series = collections.defaultdict(list)
    for g in games:
        if g[0] in series_ids:
            series[g[0]].append(g)
    for sid, played in series.items():
        start, locked, cache = min(day(g[3]) for g in played), set(), {}
        meta = {r: weigh(by_role[r], start, role_half) for r in range(5)}
        for _, game, number, _, *teams in played:
            for team in teams:
                five = picks[game, team]
                for pid, _, _ in five:
                    if pid not in cache:
                        cache[pid] = (estimate(weigh(by_player[pid], start, player_half), meta[role[pid]], prior),
                                      estimate({}, meta[role[pid]], prior))
                yield sid, game, number, five, set(locked), cache
            locked |= {c for team in teams for _, _, c in picks[game, team]}


def evaluate(*args):
    """One row per player-game: (series, game number, blend hit, role-only hit) for the top three."""
    return [(sid, number, *(champ in top_open(s, locked) for s in cache[pid]))
            for sid, _, number, five, locked, cache in scored(*args) for pid, _, champ in five]


def rate(rows, i):
    return sum(r[i] for r in rows) / len(rows) if rows else 0.0


def interval(rows, top, base, boot=1000, seed=1222):
    """95% interval of a difference of two rates, resampling whole series.
    top and base are (hits, tries) functions of one row."""
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r[0]].append((*top(r), *base(r)))
    sums = [[sum(x) for x in zip(*v)] for v in groups.values()]
    rnd, out = random.Random(seed), []
    for _ in range(boot):
        a, b, c, d = (sum(x) for x in zip(*rnd.choices(sums, k=len(sums))))
        out.append(a / b - c / d)
    out.sort()
    return out[int(boot * .025)], out[int(boot * .975) - 1]


def split(games):
    order = list(dict.fromkeys(g[0] for g in games))
    a, b = int(len(order) * .5), int(len(order) * .7)
    return set(order[a:b]), set(order[b:])


def main(db, search=False):
    games, picks = load(sqlite3.connect(f"file:{db}?mode=ro", uri=True))
    role = infer_roles(picks)
    tune, test = split(games)
    setting = (PLAYER_HALF_LIFE, ROLE_HALF_LIFE, PRIOR)
    if search:  # about a minute
        table = sorted(((rate(evaluate(games, picks, role, tune, s), 2), s)
                        for s in itertools.product((45, 90, 180), (10, 20, 40), (5, 10, 20))), reverse=True)
        setting = table[0][1]
        print("best settings on the tuning slice:", table[:3])
    rows = evaluate(games, picks, role, test, setting)
    print(f"setting {setting}, newest {len(test)} series, {len(rows)} player-games")
    print("share of picks that were among the three names shown for that player")
    for name, sub in (("games 1-2", [r for r in rows if r[1] < 3]), ("games 3-5", [r for r in rows if r[1] > 2]), ("all", rows)):
        lo, hi = interval(sub, lambda r: (r[2], 1), lambda r: (r[3], 1))
        print(f"{name:10} n={len(sub):5} blend {rate(sub, 2):.3f}  role only {rate(sub, 3):.3f}  "
              f"difference {rate(sub, 2) - rate(sub, 3):+.3f} [{lo:+.3f}, {hi:+.3f}]")


if __name__ == "__main__":
    main(sys.argv[1], "--search" in sys.argv)
