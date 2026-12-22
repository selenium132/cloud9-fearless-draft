"""Play old drafts back in the order they happened and compare the board with what was picked next.

Usage: python3 replay.py <db.sqlite> [--save]   # the newest 30% of series; --save writes replay_result.json for the page
       python3 replay.py --made-up              # the same run on invented teams, no hackathon data needed

At every point the board gets only what a person in the room had: games from earlier dates, the earlier
games of this series, the announced five, and the bans and picks made so far in this draft. Roles are
worked out from earlier dates too (next_pick.roles_before, line_up).
Counting rule: every name that was shown counts. If a shown champion is banned a minute later, or our side
takes it, that is a miss. Nothing is dropped afterwards.
Four boards are compared on the same drafts:
  board     pick_model.py with the weights in pick_weights.json (fitted on older series)
  role      champions ordered by how much their role has been playing them lately, without the opponent
  open      champions by how often their role picks them when they are open; no opponent either
  earlier   the formula this page used before: own recent games + 20 x role share
"""
from __future__ import annotations

import collections
import json
import math
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

import next_pick as np
import pick_model as pm

RESULT = Path(__file__).resolve().parent / "replay_result.json"
MOMENTS = {"before": "before any ban", "six": "first six bans in", "ten": "all ten bans in",
           "picking": "picking, before the last bans", "second": "second round of bans", "turn": "each time they are about to pick"}
KNOWN = {"before": 0, "six": 6, "ten": 16}
Shown = collections.namedtuple("Shown", "series game moment phase names picked players")


def simple_scores(past, five, own_weight):
    """The role board and the earlier formula, as logs so that pick_model.shares can read them."""
    seat, out = np.line_up(five, past.role), []
    for pid, *_ in five:
        own = collections.Counter()
        for _, age, champ in past.own[pid]:
            own[champ] += own_weight * .5 ** (age / 45)
        share = past.share[seat[pid]]
        out.append({c: math.log(own[c] + 20 * share.get(c, 0) + 1e-12) for c in past.champions})
    return out


def methods(past, five, us, them, weights):
    """name -> stage -> scores of the five players, before the bans of this series are added."""
    signals = past.signals(five, us, them)[1]
    out = {name: {s: pm.fixed_scores(signals, w[s]) for s in pm.STAGES} for name, w in weights.items()}
    seat = np.line_up(five, past.role)
    opened = [{c: math.log(v) for c, v in past.open[20][seat[pid]].items()} for pid, *_ in five]
    out["open"] = {s: opened for s in pm.STAGES}
    for name, own_weight in (("role", 0), ("earlier", 1)):
        scores = simple_scores(past, five, own_weight)
        out[name] = {s: scores for s in pm.STAGES}
    return out


def look(five, scores, closed, theirs, real):
    """What the board shows now: its first three names, and three names for each player still to pick."""
    seated = pm.seats(scores, theirs)
    chance = pm.board(scores, closed, seated)
    names = [(c, chance[c]) for c in np.top_open(chance, closed)]
    players = []
    for i, (_, _, champ) in enumerate(five):
        # A row is empty when the page thinks this player has picked. That can be wrong both ways, so keep
        # whether he really has a pick left beside what the row shows.
        own = pm.shares(scores[i], closed) if i not in seated else {}
        players.append((champ in real, [(own[c], c == champ and c in real) for c in np.top_open(own, closed)]))
    return names, players


def run(data, series_ids, weights, moments=(*KNOWN, "turn")):
    """name -> [Shown] for every point of every draft. weights: name -> stage -> signal weights."""
    out, days, skipped = collections.defaultdict(list), {}, 0
    for sid in (s for s in data.series if s in series_ids):
        played = data.series[sid]
        start = min(np.day(g[3]) for g in played)
        past = days[start] = days.get(start) or pm.Past(data, start)
        cache, banned = {}, collections.defaultdict(collections.Counter)
        for g in played:
            game, number, draft = g[1], g[2], data.draft[g[1]]
            for them, us in (g[4:], g[:3:-1]):
                five = data.picks[game, them]
                if len(five) != 5 or [a for a, _, _ in draft] != pm.OPENING:
                    skipped += 1
                    continue
                key = them, tuple(p for p, *_ in five)
                if key not in cache:
                    cache[key] = methods(past, five, us, them, weights)
                points = [(m, KNOWN[m]) for m in moments if m in KNOWN]
                if "turn" in moments:
                    points += [("second", i) for i in range(12, 16)]
                    points += [("turn", i) for i, (action, team, _) in enumerate(draft) if action == "pick" and team == them]
                for name, by_stage in cache[key].items():
                    ready = {}
                    for moment, known in points:
                        stage = pm.stage(sum(a == "ban" for a, _, _ in draft[:known]))
                        if stage not in ready:
                            ready[stage] = by_stage[stage]
                            if name in weights:
                                ready[stage] = [{c: s + pm.series_term(c, banned[us], banned[them], weights[name][stage])
                                                 for c, s in player.items()} for player in by_stage[stage]]
                        closed = data.gone[game] | {c for _, _, c in draft[:known]}
                        theirs = [c for a, team, c in draft[:known] if a == "pick" and team == them]
                        real = {c for _, _, c in five} - set(theirs)
                        names, players = look(five, ready[stage], closed, theirs, real)
                        phase = pm.phase(sum(a == "ban" for a, _, _ in draft[:known]), theirs, sum(a == "pick" for a, _, _ in draft[:known]))
                        out[name].append(Shown(sid, number, moment, phase, names, real, players))
            for team in g[4:]:
                banned[team].update(data.bans(game, team))
    return out, skipped


def at(rows, moment):
    """The looks at one moment. "picking" is every turn of theirs after their first pick and before the last bans."""
    if moment == "picking":
        return [r for r in rows if r.moment == "turn" and r.phase == "picking"]
    return [r for r in rows if r.moment == moment]


def hits(shown):
    return sum(c in shown.picked for c, _ in shown.names)


def compare(rows, moment, games=(1, 5)):
    """Hit rates of the three boards at one moment, and 95% intervals of board minus the other two."""
    keep = {name: [r for r in at(v, moment) if games[0] <= r.game <= games[1]] for name, v in rows.items()}
    out = {"drafts": len(keep["board"]), "shown": sum(len(r.names) for r in keep["board"])}
    for name, v in keep.items():
        out[name] = sum(map(hits, v)) / max(1, sum(len(r.names) for r in v))
        line = [any(hit for _, hit in p) for r in v for waiting, p in r.players if waiting]
        out[name + "_player"] = sum(line) / max(1, len(line))
    for other in ("role", "open", "earlier"):
        pairs = [(a.series, hits(a), len(a.names), hits(b), len(b.names)) for a, b in zip(keep["board"], keep[other])]
        out["over_" + other] = np.interval(pairs, lambda r: r[1:3], lambda r: r[3:5])
    return out


def report(rows):
    result = {}
    for title, games in (("all games", (1, 5)), ("games 1-2", (1, 2)), ("games 3-5", (3, 5))):
        print(f"\n{title}: of all names shown (three per look), how many the team then picked")
        print(f"  {'':34}{'names':>6} {'board':>7} {'role':>7} {'open':>7} {'earlier':>8}   board - role [95%]      board - open [95%]")
        for moment, words in MOMENTS.items():
            r = result[f"{title}/{moment}"] = compare(rows, moment, games)
            (lo, hi), (low, high) = r["over_role"], r["over_open"]
            print(f"  {words:34}{r['shown']:6} {r['board']:7.1%} {r['role']:7.1%} {r['open']:7.1%} {r['earlier']:8.1%}   "
                  f"{r['board'] - r['role']:+.1%} [{lo:+.1%}, {hi:+.1%}]   {r['board'] - r['open']:+.1%} [{low:+.1%}, {high:+.1%}]")
        print("  a player's pick was among the three names in his row")
        for moment in KNOWN:
            r = result[f"{title}/{moment}"]
            print(f"  {MOMENTS[moment]:40} {r['board_player']:7.1%} {r['role_player']:7.1%} {r['open_player']:7.1%} {r['earlier_player']:8.1%}")
    return result


def one_round(job):
    """Fit on the series before a cut and play back the hundred after it. Runs in its own process."""
    path, lo, hi, variants, moments = job
    data = read(path)
    order = list(data.series)
    rows = pm.examples(data, pm.finished_before(data, order[100:lo], order[lo]))
    weights = {name: pm.fit_stages(rows, use) for name, use in variants.items()}
    return dict(run(data, set(order[lo:hi]), weights, moments)[0])


def rounds(path, variants, moments=(*KNOWN, "turn")):
    """Three rounds inside the older series (201-509), each scored with weights from earlier series only.
    The newest series are not used here."""
    import multiprocessing
    cuts = [(200, 300), (300, 400), (400, int(len(read(path).series) * .7))]
    with multiprocessing.get_context("spawn").Pool(3) as pool:
        got = pool.map(one_round, [(path, lo, hi, variants, moments) for lo, hi in cuts])
    return {name: [r for part in got for r in part[name]] for name in got[0]}


def parts(path):
    """What each part of the model adds: take it out, fit again, score."""
    variants = {"board": pm.SIGNALS}
    for label, names in pm.PARTS.items():
        variants["without " + label] = tuple(s for s in pm.SIGNALS if s not in names)
    variants["only counts over all teams (first two)"] = tuple(s for names in list(pm.PARTS.values())[:2] for s in names)
    print("older series, three rounds: names shown that were picked   " + "  ".join(f"{MOMENTS[m]:>18}" for m in KNOWN))
    for name, shown in rounds(path, variants, tuple(KNOWN)).items():
        cells = [[r for r in shown if r.moment == m] for m in KNOWN]
        print(f"  {name:56}" + "  ".join(f"{sum(map(hits, v)) / sum(len(r.names) for r in v):18.1%}" for v in cells))


def read(path):
    return pm.Data(sqlite3.connect(f"file:{path}?mode=ro", uri=True))


def open_data(argv):
    if "--made-up" in argv:
        import make_demo_data
        path = os.path.join(tempfile.mkdtemp(), "made_up.sqlite")
        make_demo_data.make(path)
    else:
        path = argv[0]
    return read(path)


def main(argv):
    data = open_data(argv)
    newest = np.split(data.games)[1]
    rows, skipped = run(data, newest, {"board": pm.load("weights")})
    print(f"{len(newest)} newest of {len(data.series)} series; {skipped} team drafts left out (record not in the usual order)")
    result = report(rows)
    if "--made-up" in argv:
        print("\nInvented teams pick at random from a pool: this shows that the check runs, not how good the board is.")
    if "--save" in argv:
        import calibrate
        bands = calibrate.bands(rows["board"], pm.load("curves"))
        RESULT.write_text(json.dumps({"series": len(newest), "hits": result, "bands": bands}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
