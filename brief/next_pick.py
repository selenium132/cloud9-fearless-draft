"""Shared pieces: load the games, work out each player's role, weigh by date, split the series.

Nothing here is a prediction. The model is in pick_model.py, its check in replay.py.
"""
from __future__ import annotations

import collections
import datetime as dt
import random

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")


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


def roles_before(games, picks, before):
    """Player -> role, from line-ups of games played before a date and nothing later."""
    past = {(g[1], team): picks[g[1], team] for g in games if day(g[3]) < before for team in g[4:]
            if len(picks[g[1], team]) == 5}
    return infer_roles(past)


def line_up(five, role):
    """Role index of each of the five announced players. A player with no earlier game takes the role his
    team-mates leave free; if several are free, the one at his place in the announced order, else the first."""
    out = {pid: role[pid] for pid, *_ in five if pid in role}
    free = [r for r in range(5) if r not in out.values()]
    for i, (pid, *_) in enumerate(five):
        if pid not in out:
            out[pid] = i if i in free or not free else free[0]
            if out[pid] in free:
                free.remove(out[pid])
    return out


def top_open(scores, locked, k=3):
    return sorted((c for c in scores if c not in locked), key=lambda c: (-scores[c], c))[:k]


def weigh(rows, before, half_life):
    """Champion -> summed weight of the games played before a date."""
    out = collections.Counter()
    for d, c in rows:
        age = (before - d).days
        if age > 0:
            out[c] += .5 ** (age / half_life)
    return out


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
