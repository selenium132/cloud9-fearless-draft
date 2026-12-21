"""Held-out check: do a team's past games 3-5 picks predict its games 3-5 picks in a later series?

Usage: python3 backtest_1217.py <db.sqlite> <out.csv> [--seed 1217]
Oldest 70% of series (by first game start) are the history; the newest 30% are scored.
For each scored series with games 1-2 and at least one game 3-5, each team gets a top-k list
built from history only, after dropping champions already picked in games 1-2 of that series
(Fearless: no champion is picked twice in a series). Score = share of the list that the team
picked in games 3-5. Compared with the same list built from all teams' history.
"""
from __future__ import annotations

import argparse
import collections
import csv
import random
import sqlite3

KS = (3, 5)


def load(con):
    games = con.execute("SELECT series_id, game_id, game_number, started_at, team1_id, team2_id "
                        "FROM games WHERE session_valid=1").fetchall()
    picks = collections.defaultdict(lambda: collections.defaultdict(set))  # game -> team -> champs
    for g, t, c in con.execute("SELECT game_id, team_id, character FROM draft WHERE action='pick'"):
        picks[g][t].add(c)
    ser = collections.defaultdict(list)
    for s, g, n, at, t1, t2 in games:
        ser[s].append((n, g, at, t1, t2))
    return ser, picks


def rank(counter, excl, k, tiebreak):
    items = [(c, n) for c, n in counter.items() if c not in excl]
    items.sort(key=lambda x: (-x[1], -tiebreak.get(x[0], 0), x[0]))
    return [c for c, _ in items[:k]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db"); ap.add_argument("out")
    ap.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    ser, picks = load(sqlite3.connect(a.db))
    order = sorted(ser, key=lambda s: min(x[2] for x in ser[s]))
    cut = int(len(order) * 0.7)
    train, test = order[:cut], order[cut:]
    team_late = collections.defaultdict(collections.Counter)
    glob_late, glob_all = collections.Counter(), collections.Counter()
    team_early = collections.defaultdict(collections.Counter)
    for s in train:
        for n, g, at, t1, t2 in ser[s]:
            for t in (t1, t2):
                for c in picks[g][t]:
                    glob_all[c] += 1
                    if n >= 3:
                        team_late[t][c] += 1; glob_late[c] += 1
                    else:
                        team_early[t][c] += 1
    rows = []
    for s in test:
        gs = sorted(ser[s])
        early = [x for x in gs if x[0] <= 2]
        late = [x for x in gs if x[0] >= 3]
        if len({x[0] for x in early}) < 2 or not late:
            continue
        for t in (gs[0][3], gs[0][4]):
            used = set()
            for n, g, at, t1, t2 in early:
                used |= picks[g][t1] | picks[g][t2]
            actual = set()
            for n, g, at, t1, t2 in late:
                actual |= picks[g][t]
            if not actual:
                continue
            hist = sum(team_late[t].values())
            r = {"series": s, "team": t, "n_late_games": len(late), "hist_picks": hist, "n_actual": len(actual)}
            for k in KS:
                lists = {
                    "team": rank(team_late[t], used, k, glob_late),
                    "global_fearless": rank(glob_late, used, k, {}),
                    "global_plain": rank(glob_all, set(), k, {}),
                }
                for name, lst in lists.items():
                    r[f"{name}_k{k}"] = sum(c in actual for c in lst) / k
            # the brief's own fact: picked >=2 times in games 3-5 and never in games 1-2 (history)
            fact = [c for c, n in team_late[t].items() if n >= 2 and team_early[t][c] == 0 and c not in used]
            r["fact_size"] = len(fact)
            r["fact_hit"] = sum(c in actual for c in fact) / len(fact) if fact else ""
            gl = rank(glob_late, used, len(fact), {}) if fact else []
            r["fact_global_hit"] = sum(c in actual for c in gl) / len(gl) if gl else ""
            rows.append(r)
    keys = list(rows[0])
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    rng = random.Random(1217)

    def boot(d):
        m = sum(d) / len(d)
        bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(a.boot))
        return m, bs[int(.025 * a.boot)], bs[int(.975 * a.boot) - 1]

    def summary(sub, label):
        out = [f"### {label} (n={len(sub)} team-series)"]
        out.append("| k | team list | global (Fearless-aware) | global (plain) | team - global(F), 95% CI |")
        out.append("|---|---|---|---|---|")
        for k in KS:
            tm = sum(r[f"team_k{k}"] for r in sub) / len(sub)
            gf = sum(r[f"global_fearless_k{k}"] for r in sub) / len(sub)
            gp = sum(r[f"global_plain_k{k}"] for r in sub) / len(sub)
            m, lo, hi = boot([r[f"team_k{k}"] - r[f"global_fearless_k{k}"] for r in sub])
            verdict = "difference" if lo > 0 or hi < 0 else "no difference"
            out.append(f"| {k} | {tm:.3f} | {gf:.3f} | {gp:.3f} | {m:+.3f} [{lo:+.3f}, {hi:+.3f}] {verdict} |")
        return "\n".join(out)

    fr = [r for r in rows if r["fact_size"]]
    if fr:
        d = [r["fact_hit"] - r["fact_global_hit"] for r in fr]
        m, lo, hi = boot(d)
        print(f"### Brief's own fact (>=2 picks in games 3-5, none in games 1-2, in history; n={len(fr)} team-series with a fact)")
        print(f"hit rate {sum(r['fact_hit'] for r in fr)/len(fr):.3f}; same-size global list {sum(r['fact_global_hit'] for r in fr)/len(fr):.3f}; "
              f"diff {m:+.3f} [{lo:+.3f}, {hi:+.3f}] {'difference' if lo>0 or hi<0 else 'no difference'}")
    print(f"series total {len(order)}; history {len(train)}; test {len(test)}; scored team-series {len(rows)}")
    print(summary(rows, "All scored"))
    rich = [r for r in rows if r["hist_picks"] >= 30]
    print(summary(rich, "Teams with >=30 history picks in games 3-5") if rich else "no rich subset")
    import sys; print(f"first test series start: {min(x[2] for x in ser[test[0]])}", file=sys.stderr)


if __name__ == "__main__":
    main()
