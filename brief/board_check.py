"""Held-out check of the board: do its three names get picked, and are its percentages honest?

Usage: python3 board_check.py <db.sqlite>
Newest 30% of series, same settings as next_pick.py. The board ranks open champions by the summed
estimate of the five players; "role only" is the same board without any knowledge of the opponent.
"Picked when open" leaves out champions banned in that game, since a ban hides the answer.
"""
from __future__ import annotations

import collections
import sqlite3
import sys

import next_pick as np


def shares(scores, closed):
    """One player's estimates over the open champions, rescaled to sum to 1."""
    left = {c: s for c, s in scores.items() if c not in closed}
    total = sum(left.values())
    return {c: s / total for c, s in left.items()} if total else {}


def board(players, closed):
    """players: champion->score per player. Returns champion -> expected picks by the team."""
    out = collections.Counter()
    for scores in players:
        for c, s in shares(scores, closed).items():
            out[c] += s
    return out


def main(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    games, picks = np.load(con)
    role = np.infer_roles(picks)
    banned = collections.defaultdict(set)
    for g, c in con.execute("SELECT game_id, character FROM draft WHERE action='ban'"):
        banned[g].add(c)
    setting = (np.PLAYER_HALF_LIFE, np.ROLE_HALF_LIFE, np.PRIOR)
    head = collections.defaultdict(lambda: [0, 0, 0.0])  # the large number on the page, whole team, bans unknown
    rows, after_bans, bins = [], [], collections.defaultdict(lambda: [0, 0, 0.0])
    for sid, game, number, five, locked, cache in np.scored(games, picks, role, np.split(games)[1], setting):
        if len(five) != 5:
            continue
        took, out = {c for _, _, c in five}, []
        for i in (0, 1):
            total = board([cache[p][i] for p, _, _ in five], locked)
            top = np.top_open(total, locked)
            seen = [c for c in top if c not in banned[game]]
            if i == 0:
                for c in seen:
                    b = head[min(int(total[c] * 20), 5)]
                    b[0] += 1; b[1] += c in took; b[2] += total[c]
            out += [sum(c in took for c in seen), len(seen), sum(c in took or c in banned[game] for c in top)]
        rows.append((sid, number, *out))
        for pid, _, champ in five:
            after_bans.append((sid, number, *(champ in np.top_open(s, locked | banned[game]) for s in cache[pid])))
            for c, s in shares(cache[pid][0], locked | banned[game]).items():
                b = bins[min(int(s * 10), 4)]
                b[0] += 1; b[1] += c == champ; b[2] += s
    for name, sub in (("games 1-2", [r for r in rows if r[1] < 3]), ("games 3-5", [r for r in rows if r[1] > 2]), ("all", rows)):
        tot = [sum(r[i] for r in sub) for i in range(2, 8)]
        lo, hi = np.interval(sub, lambda r: r[2:4], lambda r: r[5:7])
        print(f"{name:10} {len(sub):4} team-games  picked when open: board {tot[0] / tot[1]:.3f} role only "
              f"{tot[3] / tot[4]:.3f} [{lo:+.3f}, {hi:+.3f}]  picked or banned: board {tot[2] / 3 / len(sub):.3f} "
              f"role only {tot[5] / 3 / len(sub):.3f}")
    for name, sub in (("games 3-5", [r for r in after_bans if r[1] > 2]), ("all", after_bans)):
        print(f"{name:10} once the bans of that game are known, pick among the player's three names: "
              f"{np.rate(sub, 2):.3f} role only {np.rate(sub, 3):.3f}")
    print("raw large number (whole team, champion not banned in that game); calibrate.py shows the corrected ones")
    for k in sorted(head):
        n, hit, s = head[k]
        print(f"  shown {s / n:.1%}  picked {hit / n:.1%}  n={n}")
    print("raw score against what happened (one player, one open champion, bans known)")
    for k in sorted(bins):
        n, hit, s = bins[k]
        print(f"  shown {s / n:.1%}  picked {hit / n:.1%}  n={n}")


if __name__ == "__main__":
    main(sys.argv[1])
