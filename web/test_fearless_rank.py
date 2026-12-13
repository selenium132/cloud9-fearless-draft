"""Baseline (plain frequency) vs lock-aware ranking. Run: python3 test_fearless_rank.py [rosters.csv]
Synthetic checks always run. The real-data comparison runs when a rosters.csv path is given."""
from __future__ import annotations
import csv
import sys
from collections import Counter
from fearless_rank import ROLES, rank_candidates, evaluate


def synthetic():
    rc = {r: Counter({"A": 9, "B": 5, "C": 1}) for r in ROLES}
    assert rank_candidates(rc, {"A"}, enforce_locks=False)["Top"][0] == "A"
    out = rank_candidates(rc, {"A"})
    assert all("A" not in v for v in out.values()), out
    assert out["Top"][0] == "B"
    # one champion is top-1 for one role only
    tops = [v[0] for v in out.values() if v]
    assert len(tops) == len(set(tops)), tops
    # evaluation on a tiny fearless series: game 2 cannot reuse game 1 picks
    rows = []
    for s in ("s1", "s2", "s3"):
        for g, team, champs in ((1, "X", "ABCDE"), (2, "X", "FGHIJ")):
            for role, c in zip(ROLES, champs):
                rows.append(dict(series=s, game=g, team=team, role=role, champ=c))
    m = evaluate(rows)
    assert m["freq"]["top1_illegal"] > 0 and m["locked"]["top1_illegal"] == 0, m
    assert m["locked"]["top1"] >= m["freq"]["top1"], m


def load(path):
    teams = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["title"] != "lol":
            continue
        teams.setdefault((r["series_id"], int(r["game_number"]), r["team_id"]), []).append(r)
    rows = []
    for (sid, g, t), rs in teams.items():
        if len(rs) != 5:
            continue
        for role, r in zip(ROLES, rs):  # file order: Top, Jungle, Mid, Bot, Support
            rows.append(dict(series=sid, game=g, team=t, role=role, champ=r["character_name"]))
    return rows


if __name__ == "__main__":
    synthetic()
    print("ok: synthetic tests passed")
    if len(sys.argv) > 1:
        metrics = evaluate(load(sys.argv[1]))
        for name, stats in metrics.items():
            n = stats["slots"]
            print(f"{name:12s} slots={n} top1={stats['top1']/n:.3f} top3={stats['top3']/n:.3f} top1_illegal={stats['top1_illegal']/n:.3f}")
