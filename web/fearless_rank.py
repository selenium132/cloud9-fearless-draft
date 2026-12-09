"""Rank next-game pick candidates under Fearless Draft locks. Standard library only.

Fearless rule used: a champion picked by either team in an earlier game of the
same series cannot be picked again in that series (bans are not locked; see NOTES).

Input rows: dicts with series, game (int), team, role, champ, kind="pick".
"""
from __future__ import annotations
from collections import Counter, defaultdict

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")


def locked_after(picks_by_game, game):
    """Champions locked before `game`: every pick in games < game."""
    return {c for g, cs in picks_by_game.items() if g < game for c in cs}


def rank_candidates(role_counts, locked, team_counts=None, alpha=1.0, enforce_locks=True, k=5):
    """Return {role: [champ, ...]} (top k per role).

    role_counts: {role: Counter(champ -> picks)}; team_counts: same for one team.
    Score = share of the role's picks + alpha * share of the team's picks in that role.
    Locked champions are removed when enforce_locks; a champion is used for one role only.
    """
    scores = {}
    for role in ROLES:
        g = role_counts.get(role, Counter())
        gt = sum(g.values()) or 1
        t = (team_counts or {}).get(role, Counter())
        tt = sum(t.values()) or 1
        scores[role] = {c: g[c] / gt + (alpha * t[c] / tt if team_counts else 0.0) for c in g}
        if enforce_locks:
            for c in locked:
                scores[role].pop(c, None)
    # Assign roles by best-first so a champion is not recommended as top-1 in two roles.
    order = sorted(ROLES, key=lambda r: -max(scores[r].values(), default=0))
    taken, out = set(), {}
    for role in order:
        ranked = sorted(scores[role], key=lambda c: (-scores[role][c], c))
        top = [c for c in ranked if c not in taken][:k]
        if top:
            taken.add(top[0])
        out[role] = top
    return out


def build_counts(rows):
    role_c = defaultdict(Counter)
    team_c = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        role_c[r["role"]][r["champ"]] += 1
        team_c[r["team"]][r["role"]][r["champ"]] += 1
    return role_c, team_c


def evaluate(rows, min_game=2, alpha=1.0):
    """Leave-one-series-out. For each team-game (game >= min_game) predict the 5 role picks.

    Returns metrics for: freq (no locks), locked (locks), locked+team (locks + team history).
    """
    by_series = defaultdict(list)
    for r in rows:
        by_series[r["series"]].append(r)
    total_role, total_team = build_counts(rows)
    res = {n: Counter() for n in ("freq", "locked", "locked_team")}
    for sid, srows in by_series.items():
        sr, st = build_counts(srows)
        role_c = {r: total_role[r] - sr[r] for r in ROLES}  # Counter minus drops zeros
        picks_by_game = defaultdict(set)
        for r in srows:
            picks_by_game[r["game"]].add(r["champ"])
        games = sorted({(r["game"], r["team"]) for r in srows if r["game"] >= min_game})
        for game, team in games:
            lock = locked_after(picks_by_game, game)
            actual = {r["role"]: r["champ"] for r in srows if r["game"] == game and r["team"] == team}
            if len(actual) != 5:
                continue
            tc = {r: total_team[team][r] - st[team][r] for r in ROLES} if team in total_team else None
            variants = {
                "freq": rank_candidates(role_c, lock, None, enforce_locks=False),
                "locked": rank_candidates(role_c, lock, None),
                "locked_team": rank_candidates(role_c, lock, tc, alpha),
            }
            for name, rec in variants.items():
                m = res[name]
                m["slots"] += 5
                for role in ROLES:
                    m["top1"] += actual[role] == (rec[role][0] if rec[role] else None)
                    m["top3"] += actual[role] in rec[role][:3]
                    m["top1_illegal"] += bool(rec[role]) and rec[role][0] in lock
    return {n: dict(m) for n, m in res.items()}
