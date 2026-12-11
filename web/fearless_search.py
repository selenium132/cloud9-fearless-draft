"""Constrained series planning for Fearless Draft. Standard library only, synthetic data.

Rule (same as draft_state.js default lockRule="pick" and fearless_rank.py): a champion
picked by either team in an earlier game is locked for the rest of the series. Bans do not lock.

Model (one role at a time; roles share no champions):
  * pool: champions of the role; comfort[team][champ] in 1..100 (stand-in for usage share).
  * each game: we ban the opponent's most comfortable available champion (never our own pick),
    we pick, then the opponent picks its most comfortable remaining champion.
  * a game with no available champion gives comfort 0 (the pool ran dry).

Objective (maximised, compared as a tuple): (min over games of our total comfort over the 5 roles,
sum over games). The minimum is what a pool running dry in game 4-5 hurts.

Baseline: each game, pick our most comfortable available champion (frequency).
Search: per role, enumerate every pick sequence the rules allow (the opponent is deterministic, so
the tree is small), then coordinate ascent over roles starting from the baseline's sequences.
It never accepts a worse plan, so search >= baseline on every series. It is local search over
roles, not a proof of the global optimum. Deterministic for a given seed.
"""
from __future__ import annotations
import random

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")


def make_series(seed, pool_size=8, games=5):
    """Synthetic series: {'games', 'pool': {role: [champ]}, 'us'/'opp': {role: {champ: comfort}}}."""
    rng = random.Random(seed)
    pool = {r: [f"{r}{i}" for i in range(pool_size)] for r in ROLES}
    team = lambda: {r: {c: rng.randint(1, 100) for c in pool[r]} for r in ROLES}
    return {"games": games, "pool": pool, "us": team(), "opp": team()}


def _best(comfort, avail):
    """Most comfortable champion in avail; ties go to the smaller name."""
    return min(avail, key=lambda c: (-comfort[c], c)) if avail else None


def play_game(opp, avail, pick):
    """One game in one role. Returns (our pick or None, newly locked set). pick must be in avail or None."""
    if pick is not None and pick not in avail:
        raise ValueError("pick is locked or unknown: " + pick)
    rest = set(avail) - {pick}
    ban = _best(opp, rest)  # ban the opponent's favourite
    rest.discard(ban)
    theirs = _best(opp, rest)
    return pick, {c for c in (pick, theirs) if c is not None}


def run_role(us, opp, pool, plan, games):
    """Play games with plan = list of our picks (one per game, None = take the best available).
    Returns the comfort per game. Locks accumulate over games."""
    return run_role_picks(us, opp, pool, plan, games)[0]


def run_role_picks(us, opp, pool, plan, games):
    """Like run_role, but returns (comfort per game, our pick per game; None = pool empty)."""
    locked, out, picks = set(), [], []
    for g in range(games):
        avail = [c for c in pool if c not in locked]
        want = plan[g] if g < len(plan) else None
        pick = want if want in avail else _best(us, avail)
        pick, new = play_game(opp, avail, pick)
        locked |= new
        out.append(us[pick] if pick is not None else 0)
        picks.append(pick)
    return out, picks


def _sequences(us, opp, pool, games):
    """All distinct (pick sequence, per-game comfort) pairs. DFS over our picks; opponent is deterministic."""
    results = []

    def go(g, locked, seq, comfort):
        if g == games:
            results.append((tuple(seq), tuple(comfort)))
            return
        avail = [c for c in pool if c not in locked]
        for pick in (avail or [None]):
            _, new = play_game(opp, avail, pick)
            go(g + 1, locked | new, seq + [pick], comfort + [us[pick] if pick else 0])

    go(0, frozenset(), [], [])
    return results


def _score(vectors):
    totals = [sum(v[g] for v in vectors) for g in range(len(vectors[0]))]
    return (min(totals), sum(totals))


def objective(per_role_comfort):
    """per_role_comfort: {role: [comfort per game]} -> (min game total, sum)."""
    return _score([per_role_comfort[r] for r in ROLES])


def plan_baseline(series):
    """Frequency baseline: plan [] means the most comfortable available champion every game."""
    return {r: run_role(series["us"][r], series["opp"][r], series["pool"][r], [], series["games"]) for r in ROLES}


def plan_baseline_picks(series):
    """Baseline picks per role and game (None = the role pool is empty)."""
    return {r: run_role_picks(series["us"][r], series["opp"][r], series["pool"][r], [], series["games"])[1] for r in ROLES}


def plan_search(series):
    cur, best, _ = plan_search_picks(series)
    return cur, best


def plan_search_picks(series):
    """Same search as before; also returns the pick sequence per role: (comfort plan, objective, picks)."""
    g = series["games"]
    cands = {r: _sequences(series["us"][r], series["opp"][r], series["pool"][r], g) for r in ROLES}
    cur = plan_baseline(series)  # start from the baseline so the result cannot be worse
    picks = plan_baseline_picks(series)
    best = objective(cur)
    improved = True
    while improved:
        improved = False
        for r in ROLES:
            for seq, vec in cands[r]:
                trial = dict(cur)
                trial[r] = list(vec)
                s = objective(trial)
                if s > best:
                    best, cur, improved = s, trial, True
                    picks = dict(picks)
                    picks[r] = list(seq)
    return cur, best, picks


def export_json(n, seed0=20261211):
    """Fixtures for the JS parity test: series plus baseline and search results."""
    import json
    out = []
    for i in range(n):
        s = make_series(seed0 + i)
        b = plan_baseline(s)
        cur, best, picks = plan_search_picks(s)
        out.append({"seed": seed0 + i, "series": s, "baseline": b, "baselinePicks": plan_baseline_picks(s),
                    "baselineObjective": list(objective(b)), "search": cur, "searchPicks": picks, "objective": list(best)})
    print(json.dumps(out))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "--json":
        export_json(int(sys.argv[2]))
