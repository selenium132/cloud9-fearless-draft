"""How likely is each open champion to be picked by each opposing player, at this point of the draft?

Usage: python3 pick_model.py <db.sqlite> --fit    # weights from series 101-509 -> pick_weights.json (needs numpy)
       python3 pick_model.py <db.sqlite> --parts  # what each part of the model adds, inside series 101-509 (needs numpy)

A player's chance for a champion is exp(score) divided by the sum of exp(score) over all champions still
open, and score = sum of weight x signal. There is one set of weights per stage of the draft:
  before  fewer than six bans are in. Whatever is banned later counts as "not picked".
  six     the first six bans are in.
  ten     all ten bans and the first picks are in; players who have picked are left out.
Every signal is built from games on earlier dates, plus the earlier games of the same series.
"""
from __future__ import annotations

import collections
import json
import math
import sys
from pathlib import Path

import next_pick as np

WEIGHTS = Path(__file__).resolve().parent / "pick_weights.json"
STAGES = ("before", "six", "ten")
PHASES = ("before", "six", "picking", "second", "ten")
SERIES_SIGNALS = ("our_bans", "their_bans")  # change inside a series, so the page adds them itself
PARTS = {
    "what the role plays, by date": ("role_share",),
    "how often it is picked when open": ("open_5", "open_20"),
    "the teams around these two": ("league",),
    "the player's own games": ("player_open", "player_recent", "player_all", "player_long"),
    "bans by the two teams": ("they_ban", "we_ban") + SERIES_SIGNALS,
}
SIGNALS = tuple(name for names in PARTS.values() for name in names)
OPENING = ["ban"] * 6 + ["pick"] * 6 + ["ban"] * 4 + ["pick"] * 4


def stage(bans):
    return "before" if bans < 6 else "six" if bans < 10 else "ten"


def phase(bans, their_picks, all_picks):
    """Which curve the shown percentage is read from: like stage(), with six to nine bans split into
    "six" (they have no pick yet), "picking", and "second" (six picks are in: the second round of bans)."""
    if stage(bans) != "six":
        return stage(bans)
    return "second" if all_picks >= 6 or bans > 6 else "picking" if their_picks else "six"


def draft_order(con):
    """game -> [(action, team, champion)] in the order it happened."""
    out = collections.defaultdict(list)
    for game, action, team, champ in con.execute("SELECT game_id, action, team_id, character FROM draft ORDER BY game_id, seq"):
        out[game].append((action, team, champ))
    return out


class Data:
    """All games, with what was closed in each of them."""

    def __init__(self, con):
        self.games, self.picks = np.load(con)
        self.draft = draft_order(con)
        self.series = collections.defaultdict(list)
        for g in self.games:
            self.series[g[0]].append(g)
        self.gone = {}  # game -> champions picked earlier in its series
        for played in self.series.values():
            played.sort(key=lambda g: g[2])
            gone = set()
            for g in played:
                self.gone[g[1]] = frozenset(gone)
                gone |= {c for team in g[4:] for _, _, c in self.picks[g[1], team]}
        self.champions = sorted({c for five in self.picks.values() for _, _, c in five}
                                | {c for d in self.draft.values() for _, _, c in d})

    def bans(self, game, team=None):
        return [c for action, t, c in self.draft[game] if action == "ban" and team in (None, t)]


class Past:
    """Everything known on the morning of a date. Reads only games from before it."""

    def __init__(self, data, before):
        self.data, self.before = data, before
        self.games = [(g, (before - np.day(g[3])).days) for g in data.games if np.day(g[3]) < before]
        # Only champions somebody has picked or banned by now: a later release must not show up early.
        seen = {c for g, _ in self.games for team in g[4:] for _, _, c in data.picks[g[1], team]}
        self.champions = sorted(seen | {c for g, _ in self.games for c in data.bans(g[1])})
        self.role = np.roles_before(data.games, data.picks, before)
        self.shut = {g[1]: data.gone[g[1]] | set(data.bans(g[1])) for g, _ in self.games}
        self.own = collections.defaultdict(list)
        for g, age in self.games:
            for team in g[4:]:
                for pid, _, champ in data.picks[g[1], team]:
                    self.own[pid].append((g[1], age, champ))
        self.share = [self.count(10)[r] for r in range(5)]
        for r, row in enumerate(self.share):
            total = sum(row.values())
            self.share[r] = {c: w / total for c, w in row.items()} if total else {}
        self.open = {half: self.rate(half) for half in (5, 20)}

    def count(self, half, games=None):
        out = [collections.Counter() for _ in range(5)]
        for g, age in self.games if games is None else games:
            for team in g[4:]:
                for pid, _, champ in self.data.picks[g[1], team]:
                    out[self.role[pid]][champ] += .5 ** (age / half)
        return out

    def chances(self, half, games=None):
        """champion -> weighted number of games in which it was neither gone nor banned."""
        shut, total = collections.Counter(), 0.0
        for g, age in self.games if games is None else games:
            w = .5 ** (age / half)
            total += w
            for c in self.shut[g[1]]:
                shut[c] += w
        return {c: total - shut[c] for c in self.champions}

    def rate(self, half):
        """[role][champion]: picks per open chance (two teams per game), pulled a little towards 1%."""
        picked, chance = self.count(half), self.chances(half)
        return [{c: (picked[r][c] + .03) / (2 * chance[c] + 3) for c in self.champions} for r in range(5)]

    def league(self, us, them):
        """The same rate in games among these two teams and whoever they met in the last 120 days."""
        near = {us, them}
        for g, age in self.games:
            if age <= 120 and {us, them} & set(g[4:]):
                near |= set(g[4:])
        games = [(g, age) for g, age in self.games if set(g[4:]) <= near]
        picked, chance = self.count(20, games), self.chances(20, games)
        return [{c: (picked[r][c] + 10 * self.open[20][r][c]) / (2 * chance[c] + 10) for c in self.champions}
                for r in range(5)]

    def ban_rate(self, team):
        """champion -> how often this team banned it when it could, 30-day half-life."""
        banned, chance, total = collections.Counter(), collections.Counter(), 0.0
        for g, age in self.games:
            if team in g[4:]:
                w = .5 ** (age / 30)
                total += w
                for c in self.data.gone[g[1]]:
                    chance[c] += w
                for c in self.data.bans(g[1], team):
                    banned[c] += w
        return {c: banned[c] / (total - chance[c] + 1) for c in self.champions}

    def player(self, pid, base):
        """champion -> (picks per open chance against the role's, recent games, all games, the first one over
        a longer time), as logs. Half-lives: 45 days, 45, 1000, 150."""
        recent, ever, shut, total = collections.Counter(), collections.Counter(), collections.Counter(), 0.0
        long, long_shut, long_total = collections.Counter(), collections.Counter(), 0.0
        for game, age, champ in self.own[pid]:
            w = .5 ** (age / 45)
            slow = .5 ** (age / 150)
            total += w
            long_total += slow
            recent[champ] += w
            long[champ] += slow
            ever[champ] += .5 ** (age / 1000)
            for c in self.shut[game]:
                shut[c] += w
                long_shut[c] += slow
        return {c: (math.log((recent[c] + 10 * base[c]) / (total - shut[c] + 10) / base[c]),
                    math.log(1 + recent[c]), math.log(1 + ever[c]),
                    math.log((long[c] + 10 * base[c]) / (long_total - long_shut[c] + 10) / base[c])) for c in self.champions}

    def signals(self, five, us, them):
        """(roles, [player][champion] -> signals that stay fixed during a series, in SIGNALS order)."""
        seat = np.line_up(five, self.role)
        league, they, we = self.league(us, them), self.ban_rate(them), self.ban_rate(us)
        out = []
        for pid, *_ in five:
            r = seat[pid]
            base, own = self.open[20][r], self.player(pid, self.open[20][r])
            out.append({c: (math.log(self.share[r].get(c, 0) + .003), math.log(self.open[5][r][c]), math.log(base[c]),
                            math.log(league[r][c] / base[c]), *own[c], they[c], we[c]) for c in self.champions})
        return [seat[pid] for pid, *_ in five], out


def fixed_scores(signals, weights):
    """[player][champion] -> score at one stage, without the bans of this series."""
    w = [weights[name] for name in SIGNALS if name not in SERIES_SIGNALS]
    return [{c: sum(a * b for a, b in zip(w, x)) for c, x in player.items()} for player in signals]


def series_term(champ, our_bans, their_bans, weights):
    """our_bans, their_bans: champion -> bans in the earlier games of this series, at most two counted."""
    return weights["our_bans"] * min(our_bans.get(champ, 0), 2) + weights["their_bans"] * min(their_bans.get(champ, 0), 2)


def shares(scores, closed):
    """One player's chance for every open champion; they add up to 1."""
    left = {c: s for c, s in scores.items() if c not in closed}
    top = max(left.values(), default=0)
    raw = {c: math.exp(s - top) for c, s in left.items()}
    total = sum(raw.values())
    return {c: v / total for c, v in raw.items()}


def seats(scores, champions):
    """Which players have picked: each champion goes to the player with the highest score for it among those left."""
    taken = set()
    for c in champions:
        left = [i for i in range(len(scores)) if i not in taken]
        if left:
            taken.add(max(left, key=lambda i: (scores[i].get(c, -99), -i)))
    return taken


def board(scores, closed, seated=()):
    """champion -> chance that the team picks it: the sum over players who have not picked yet."""
    out = collections.Counter()
    for i, player in enumerate(scores):
        if i not in seated:
            out.update(shares(player, closed))
    return out


def load(what):
    """what: "weights" or "curves"."""
    return json.loads(WEIGHTS.read_text(encoding="utf-8"))[what]


def finished_before(data, series_ids, cut):
    """The series among these whose last game was played on a day before the series "cut" begins."""
    day = np.day(data.series[cut][0][3])
    return [sid for sid in series_ids if max(np.day(g[3]) for g in data.series[sid]) < day]


def examples(data, series_ids):
    """Fitting rows: (series position, stage, signals per open champion, index of the pick)."""
    order = {sid: i for i, sid in enumerate(data.series)}
    days, out = {}, []
    for sid in series_ids:
        played = data.series[sid]
        start = min(np.day(g[3]) for g in played)
        past = days[start] = days.get(start) or Past(data, start)
        if len(past.games) < 50:
            continue
        cache, banned = {}, collections.defaultdict(collections.Counter)
        for g in played:
            draft = data.draft[g[1]]
            for them, us in (g[4:], g[:3:-1]):
                five = data.picks[g[1], them]
                if len(five) != 5 or [a for a, _, _ in draft] != OPENING:
                    continue
                key = them, tuple(p for p, *_ in five)
                if key not in cache:
                    cache[key] = past.signals(five, us, them)[1]
                for name, known in (("before", 0), ("six", 6), ("ten", 16)):
                    closed = data.gone[g[1]] | {c for _, _, c in draft[:known]}
                    names = [c for c in past.champions if c not in closed]
                    for (_, _, champ), signal in zip(five, cache[key]):
                        if champ in names:
                            out.append((order[sid], name, [(*signal[c], min(banned[us][c], 2), min(banned[them][c], 2))
                                                           for c in names], names.index(champ)))
            for team in g[4:]:
                banned[team].update(data.bans(g[1], team))
    return out


def fit(rows, use=SIGNALS, penalty=3.0):
    """Weights that make the real picks most likely (Newton steps; a small penalty on scaled weights)."""
    import numpy
    at = [SIGNALS.index(name) for name in use]
    blocks = [(numpy.array(x)[:, at], y) for x, y in rows]
    every = numpy.concatenate([x for x, _ in blocks])
    mean, scale = every.mean(0), every.std(0) + 1e-9
    size = max(len(x) for x, _ in blocks)
    z, mask = numpy.zeros((len(blocks), size, len(at))), numpy.zeros((len(blocks), size), bool)
    for i, (x, _) in enumerate(blocks):
        z[i, :len(x)], mask[i, :len(x)] = (x - mean) / scale, True
    w, truth, row = numpy.zeros(len(at)), numpy.array([y for _, y in blocks]), numpy.arange(len(blocks))
    hit = z[row, truth].sum(0)

    def loss(v):
        return penalty * v @ v - numpy.log(spread(v)[row, truth] + 1e-300).sum()

    def spread(v):
        s = numpy.where(mask, z @ v, -1e9)
        s -= s.max(1, keepdims=True)
        p = numpy.exp(s)
        return p / p.sum(1, keepdims=True)

    for _ in range(25):
        p = spread(w)
        middle = numpy.einsum("ij,ijk->ik", p, z)
        slope = hit - middle.sum(0) - 2 * penalty * w
        curve = (z * p[:, :, None]).reshape(-1, len(at)).T @ z.reshape(-1, len(at)) - middle.T @ middle
        step = numpy.linalg.solve(curve + 2 * penalty * numpy.eye(len(at)), slope)
        now = loss(w)
        while loss(w + step) > now and abs(step).max() > 1e-9:
            step = step / 2
        w = w + step
        if abs(step).max() < 1e-7:
            break
    got = dict(zip(use, (w / scale).tolist()))
    return {name: round(got.get(name, 0.0), 5) for name in SIGNALS}


def fit_stages(rows, use=SIGNALS):
    return {name: fit([(x, y) for _, s, x, y in rows if s == name], use) for name in STAGES}


def main(db, action):
    import replay
    if action == "--parts":
        replay.parts(db)
        return
    import calibrate
    data = replay.read(db)
    order = list(data.series)
    last = int(len(order) * .7)
    weights = fit_stages(examples(data, finished_before(data, order[100:last], order[last])))
    curves = calibrate.curves(replay.rounds(db, {"board": SIGNALS})["board"])
    WEIGHTS.write_text(json.dumps({"fitted_on": f"series 101-{last} of {len(order)}, in date order",
                                   "weights": weights, "curves": curves}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(curves))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("--fit", "--parts"):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
