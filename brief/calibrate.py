"""Are the percentages on the page honest? Shown chance against what happened, on the newest series.

Usage: python3 calibrate.py <db.sqlite>          # the newest 30% of series

Reads replay.py, so a chance is counted exactly as it was shown: every name, at that point of the draft,
with a later ban counted as "not picked". The model's own chances run too high at the top, so the page
reads them through a rising curve per phase. The curves come from series 201-509, each predicted with
weights fitted on earlier series (pick_model.py --fit); they change the number, not the order.
"""
from __future__ import annotations

import sys

import next_pick as np
import pick_model as pm
import replay

MIN_BLOCK = 400  # names behind each point of a curve
EDGES = (0, .1, .15, .2, .25, .3, .35, .4, .5, 1.01)


def curve(pairs, min_block=MIN_BLOCK):
    """Points [(chance, rate)] of a rising curve: pool neighbours until rates rise and blocks are large enough."""
    blocks = []  # [count, sum of chances, hits]
    for value, hit in sorted(pairs):
        blocks.append([1, value, int(hit)])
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
    """Read a curve: straight lines between points, starting at (0, 0), flat after the last."""
    x0 = y0 = 0.0
    for x, y in points:
        if value <= x:
            return y0 + (y - y0) * (value - x0) / (x - x0)
        x0, y0 = x, y
    return y0


def cases(shown, moment):
    rows = replay.at(shown, moment)
    return {"team": [(r.series, r.phase, p, c in r.picked) for r in rows for c, p in r.names],
            "player": [(r.series, r.phase, p, hit) for r in rows for _, three in r.players for p, hit in three]}


def curves(shown):
    """phase -> kind -> curve, from every name shown in that phase."""
    return {phase: {kind: curve([(p, hit) for _, _, p, hit in items]) for kind, items in cases(shown, phase).items()}
            for phase in pm.PHASES}


def bands(shown, read):
    """moment -> kind -> [[from, to, cases, mean shown, share that happened, 95% low, high of the gap]]."""
    out = {}
    for moment in replay.MOMENTS:
        out[moment] = {}
        for kind, raw in cases(shown, moment).items():
            items = [(sid, apply(read[phase][kind], p), hit) for sid, phase, p, hit in raw]
            table = out[moment][kind] = []
            for lo, hi in zip(EDGES, EDGES[1:]):
                sub = [x for x in items if lo <= x[1] < hi]
                if sub:
                    gap = np.interval(sub, lambda x: (x[2], 1), lambda x: (x[1], 1))
                    table.append([lo, min(hi, 1), len(sub), sum(x[1] for x in sub) / len(sub),
                                  sum(x[2] for x in sub) / len(sub), *gap])
    return out


def show(tables):
    for moment, kinds in tables.items():
        for kind, table in kinds.items():
            title = "the three large numbers" if kind == "team" else "three names in a player's row"
            print(f"\n{replay.MOMENTS[moment]}: {title}")
            for lo, hi, n, shown, happened, low, high in table:
                star = "" if low <= 0 <= high else "  *"
                print(f"  {lo:4.0%}-{hi:4.0%}  n={n:5}  shown {shown:6.1%}  picked {happened:6.1%}  "
                      f"gap {happened - shown:+6.1%} [{low:+.1%}, {high:+.1%}]{star}")


def main(db):
    data = replay.read(db)
    show(bands(replay.run(data, np.split(data.games)[1], {"board": pm.load("weights")})[0]["board"], pm.load("curves")))


if __name__ == "__main__":
    main(sys.argv[1])
