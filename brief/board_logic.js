// Same estimate as next_pick.py, board_check.py, calibrate.py and bans.py (test_board.py compares the two).
export const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];

// One player's open champions with a share that sums to 1.
export function shares(player, meta, prior, closed) {
  const out = [], all = new Set([...Object.keys(player.own), ...Object.keys(meta)]);
  let sum = 0;
  for (const c of all) {
    if (closed.has(c)) continue;
    const s = (player.own[c] ? player.own[c][0] : 0) + prior * (meta[c] || 0);
    sum += s; out.push({ c, s });
  }
  for (const x of out) x.s = sum ? x.s / sum : 0;
  return out.sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1));
}

// Champion -> expected picks by the five players, split by player (largest share first).
export function board(five, meta, prior, closed, seated = new Set()) {
  const sum = new Map();
  five.forEach((p, i) => {
    if (seated.has(i)) return;  // this player has already picked in the current game
    for (const { c, s } of shares(p, meta[p.role], prior, closed)) {
      const e = sum.get(c) || { c, s: 0, by: [] };
      e.s += s; e.by.push({ i, s });
      sum.set(c, e);
    }
  });
  for (const e of sum.values()) e.by.sort((a, b) => b.s - a.s);
  return [...sum.values()].sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1));
}

// The chance shown on the page: calibrate.apply() in Python. Points are [raw, rate] from older series.
export function chance(points, value) {
  if (value <= 0) return 0;
  if (!points.length) return value;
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
// each champion goes to the player most likely to be on it who has no champion yet.
export function seats(five, meta, prior, champions) {
  const taken = new Set();
  for (const c of champions) {
    let best = -1, top = -1;
    five.forEach((p, i) => {
      const s = (p.own[c] ? p.own[c][0] : 0) + prior * (meta[p.role][c] || 0);
      if (!taken.has(i) && s > top) { top = s; best = i; }
    });
    if (best >= 0) taken.add(best);
  }
  return taken;
}
