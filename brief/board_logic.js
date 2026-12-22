// Same estimate as pick_model.py, calibrate.py and bans.py (test_board.py compares the two).
export const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];

// The draft has one set of weights per stage and one curve per phase: pick_model.stage() and phase() in Python.
export const stage = bans => bans < 6 ? 0 : bans < 10 ? 1 : 2;
export const phase = (bans, theirPicks) => stage(bans) === 1 ? (theirPicks ? "picking" : "six") : stage(bans) ? "ten" : "before";

// Five players' scores for every champion: the part fixed before the series, plus the bans of its earlier games.
// series = [weight of our side's bans, weight of theirs]; ourBans and theirBans: champion -> games it was banned in.
export function scores(five, champions, at, series, ourBans = {}, theirBans = {}) {
  const extra = champions.map(c => series[0] * Math.min(ourBans[c] || 0, 2) + series[1] * Math.min(theirBans[c] || 0, 2));
  return five.map(p => new Map(champions.map((c, i) => [c, p.fixed[at][i] + extra[i]])));
}

// One player's open champions with a share that sums to 1, likeliest first.
export function shares(score, closed) {
  const out = [];
  let top = -Infinity, sum = 0;
  for (const [c, v] of score) if (!closed.has(c)) { out.push({ c, s: v }); top = Math.max(top, v); }
  for (const x of out) sum += x.s = Math.exp(x.s - top);
  for (const x of out) x.s /= sum;
  return out.sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1));
}

// Champion -> expected picks by the players who have not picked, split by player (largest share first).
export function board(five, closed, seated = new Set()) {
  const sum = new Map();
  five.forEach((score, i) => {
    if (seated.has(i)) return;  // this player has already picked in the current game
    for (const { c, s } of shares(score, closed)) {
      const e = sum.get(c) || { c, s: 0, by: [] };
      e.s += s; e.by.push({ i, s });
      sum.set(c, e);
    }
  });
  for (const e of sum.values()) e.by.sort((a, b) => b.s - a.s);
  return [...sum.values()].sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1));
}

// The list to compare with: champions by how much each role has been playing them lately, no opponent.
export function roleOnly(share, closed, k = 3) {
  const sum = new Map();
  for (const row of share) {
    const left = Object.entries(row).filter(([c]) => !closed.has(c)), total = left.reduce((n, [, v]) => n + v, 0);
    for (const [c, v] of left) sum.set(c, (sum.get(c) || 0) + v / total);
  }
  return [...sum].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, k).map(x => x[0]);
}

// The chance shown on the page: calibrate.apply() in Python. Points are [raw, rate] from older series.
export function chance(points, value) {
  let x0 = 0, y0 = 0;
  for (const [x, y] of points) {
    if (value <= x) return y0 + (y - y0) * (value - x0) / (x - x0);
    x0 = x; y0 = y;
  }
  return y0;
}

// Champions a team is likely to ban first: bans.mix() in Python. record = {games, bans: champion -> games},
// share = all teams' recent first bans.
export function firstBans(record, share, prior, closed, k = 5) {
  const total = Object.values(record.bans).reduce((a, b) => a + b, 0) + prior;
  return [...new Set([...Object.keys(record.bans), ...Object.keys(share)])].filter(c => !closed.has(c))
    .map(c => ({ c, n: record.bans[c] || 0, s: ((record.bans[c] || 0) + prior * (share[c] || 0)) / total }))
    .sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1)).slice(0, k);
}

// How many of a player's games were on champions that are now closed.
export function goneGames(player, closed) {
  let n = 0;
  for (const [c, v] of Object.entries(player.own)) if (closed.has(c)) n += v[1];
  return n;
}

// Of the champions on the list, the one our side should try to take: the one a player of ours has
// played most, recent games counting more. Null when nobody has MIN_OWN games on any of them with the last inside RECENT days.
export const MIN_OWN = 3, RECENT = 60;
export function toTake(names, us, asof, seated = new Set()) {
  let best = null;
  for (const c of names) for (const [i, p] of us.entries()) {
    if (seated.has(i)) continue;
    const v = p.own[c];
    if (!v || v[1] < MIN_OWN || (new Date(asof) - new Date(v[2])) / 864e5 > RECENT) continue;
    if (!best || v[0] > best.w) best = { c, name: p.name, w: v[0], n: v[1], last: v[2] };
  }
  return best;
}

// Which players have already picked, given the champions their side picked in the current game:
// each champion goes to the player with the highest score for it who has no champion yet.
export function seats(five, champions) {
  const taken = new Set();
  for (const c of champions) {
    let best = -1, top = -Infinity;
    five.forEach((score, i) => {
      const s = score.has(c) ? score.get(c) : -99;
      if (!taken.has(i) && s > top) { top = s; best = i; }
    });
    if (best >= 0) taken.add(best);
  }
  return taken;
}
