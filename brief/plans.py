"""Take a champion or ban it: what is left in the next game? The same sum as ahead() in board_logic.js, and its check.

Usage: python3 plans.py <db.sqlite> [--save]   # the newest 30% of series (needs numpy)

The rest of this game's picks are played many times with the board's own chances. A pick locks the champion for
the series; a ban does not. Then the next game's board is read, before its bans.
The check plays old series back. In front of every game that had a next one:
  open     strong champions of both teams (three games, the last within 60 days): forecast chance that they
           are still open in the next game, against what happened
  banned   names on the board that our side then really banned: forecast chance that the opponent picks them
           in the next game, against what happened, and what else became of them
"""
from __future__ import annotations

import collections
import json
import multiprocessing
import sys
from pathlib import Path

import numpy

import calibrate
import next_pick as np
import pick_model as pm
import replay

RESULT = Path(__file__).resolve().parent / "plans_result.json"
MIN_OWN, RECENT = 3, 60  # as in board_logic.js
RUNS = 200


def ahead(teams, champions, closed, locked, noise):
    """teams = [theirs, ours], each (scores now, scores next, seated). noise[run][side * 5 + player][champion].
    Returns (champion -> chance to be open in the next game, champion -> chance that they pick it there)."""
    def table(five):
        return numpy.array([[p.get(c, -numpy.inf) for c in champions] for p in five])
    now, following = numpy.concatenate([table(t[0]) for t in teams]), table(teams[0][1])
    runs, every = len(noise), numpy.arange(len(noise))
    score = now[None] + noise
    out = numpy.tile([c in closed for c in champions], (runs, 1))
    gone = numpy.tile([c in locked for c in champions], (runs, 1))
    for turn in range(10):
        side, player = (turn + every) % 2, (turn // 2 + every) % 5
        free = numpy.array([player[r] not in teams[side[r]][2] for r in every])
        row = numpy.where(out, -numpy.inf, score[every, side * 5 + player])
        best = row.argmax(1)
        out[every[free], best[free]] = gone[every[free], best[free]] = True
    left = numpy.where(gone[:, None], -numpy.inf, following[None])
    share = numpy.exp(left - left.max(2, keepdims=True))
    theirs = (share / share.sum(2, keepdims=True)).sum(1).mean(0)
    return dict(zip(champions, 1 - gone.mean(0))), dict(zip(champions, theirs))


def strong(past, five, locked):
    count, last = collections.Counter(), {}
    for pid, *_ in five:
        for _, age, champ in past.own[pid]:
            count[pid, champ] += 1
            last[pid, champ] = age
    return {key for key, n in count.items() if n >= MIN_OWN and last[key] <= RECENT and key[1] not in locked}


def f_ids(five):
    return tuple(pid for pid, *_ in five)


def part(job):
    path, ids = job
    return check(replay.read(path), set(ids))


def check(data, series_ids):
    """(open rows, banned rows): (series, forecast, happened), and what became of the banned names."""
    weights = pm.load("weights")
    rng, days, opened, banned, fate = numpy.random.default_rng(1222), {}, [], [], collections.Counter()
    curve = pm.load("curves")["before"]["team"]
    for sid in (s for s in data.series if s in series_ids):
        played = data.series[sid]
        start = min(np.day(g[3]) for g in played)
        past = days[start] = days.get(start) or pm.Past(data, start)
        noise = rng.gumbel(size=(RUNS, 10, len(past.champions)))
        history, cache = collections.defaultdict(collections.Counter), {}
        for g, after in zip(played, played[1:]):
            for them, us in (g[4:], g[:3:-1]):
                fives = [data.picks[g[1], t] for t in (them, us)]
                if any(len(f) != 5 for f in fives):
                    continue
                for f, a, b in zip(fives, (us, them), (them, us)):
                    if (b, *f_ids(f)) not in cache:
                        cache[(b, *f_ids(f))] = pm.fixed_scores(past.signals(f, a, b)[1], weights["before"]), strong(past, f, ())
                fixed, good = zip(*(cache[(t, *f_ids(f))] for t, f in zip((them, us), fives)))

                def with_bans(side, extra=()):
                    own, other = ((them, us), (us, them))[side]
                    ours = history[other] + collections.Counter(extra if side == 0 else ())
                    mine = history[own] + collections.Counter(extra if side == 1 else ())
                    return [{c: s + pm.series_term(c, ours, mine, weights["before"]) for c, s in p.items()} for p in fixed[side]]

                now, gone, later = [with_bans(0), with_bans(1)], data.gone[g[1]], data.gone[after[1]]
                if them == g[4]:  # both teams at once, so once per game
                    stay, _ = ahead([(now[0], now[0], ()), (now[1], now[1], ())], past.champions, gone, gone, noise)
                    opened += [(sid, stay[c], c not in later) for g_ in good for _, c in sorted(g_) if c in stay and c not in gone]
                board = pm.board(now[0], gone)
                real = {t: {c for *_, c in data.picks[after[1], t]} for t in (them, us)}
                for c in np.top_open(board, gone):
                    if c in data.bans(g[1], us):
                        _, theirs = ahead([(now[0], with_bans(0, [c]), ()), (now[1], now[1], ())], past.champions, gone | {c}, gone, noise)
                        banned.append((sid, calibrate.apply(curve, theirs[c]), c in real[them]))
                        fate["picked by them" if c in real[them] else "picked by us" if c in real[us]
                             else "banned again" if c in data.bans(after[1]) else "left open"] += 1
            for team in g[4:]:
                history[team].update(data.bans(g[1], team))
    return opened, banned, fate


def line(rows):
    gap = np.interval(rows, lambda r: (r[2], 1), lambda r: (r[1], 1))
    return {"cases": len(rows), "forecast": sum(r[1] for r in rows) / len(rows), "happened": sum(r[2] for r in rows) / len(rows), "gap": gap}


def main(argv):
    data = replay.read(argv[0])
    newest = [sid for sid in data.series if sid in np.split(data.games)[1]]
    with multiprocessing.get_context("spawn").Pool(4) as pool:
        parts = pool.map(part, [(argv[0], newest[i::4]) for i in range(4)])
    opened, banned = ([row for p in parts for row in p[k]] for k in (0, 1))
    fate = sum((p[2] for p in parts), collections.Counter())
    result = {"open": line(opened), "banned": line(banned), "fate": dict(fate), "open_bands": []}
    for lo, hi in ((0, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
        rows = [r for r in opened if lo <= r[1] < hi]
        if rows:
            result["open_bands"].append([lo, min(hi, 1), line(rows)])
    for name in ("open", "banned"):
        r = result[name]
        print(f"{name:7} n={r['cases']:5}  forecast {r['forecast']:.1%}  happened {r['happened']:.1%}  gap 95% [{r['gap'][0]:+.1%}, {r['gap'][1]:+.1%}]")
    for lo, hi, r in result["open_bands"]:
        print(f"  open {lo:.0%}-{hi:.0%}  n={r['cases']:5}  forecast {r['forecast']:.1%}  happened {r['happened']:.1%}")
    print("banned names in the next game:", ", ".join(f"{k} {v / sum(fate.values()):.0%}" for k, v in fate.most_common()))
    if "--save" in argv:
        RESULT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
