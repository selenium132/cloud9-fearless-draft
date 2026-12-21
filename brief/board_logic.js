// Same estimate as next_pick.py and board_check.py (test_board.py compares the two).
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
export function board(five, meta, prior, closed) {
  const sum = new Map();
  five.forEach((p, i) => {
    for (const { c, s } of shares(p, meta[p.role], prior, closed)) {
      const e = sum.get(c) || { c, s: 0, by: [] };
      e.s += s; e.by.push({ i, s });
      sum.set(c, e);
    }
  });
  for (const e of sum.values()) e.by.sort((a, b) => b.s - a.s);
  return [...sum.values()].sort((a, b) => b.s - a.s || (a.c < b.c ? -1 : 1));
}

// How many of a player's games were on champions that are now closed.
export function goneGames(player, closed) {
  let n = 0;
  for (const [c, v] of Object.entries(player.own)) if (closed.has(c)) n += v[1];
  return n;
}

// Of the champions on the list, the one our side should try to take: the most recently used by one
// of our players. Null when nobody has MIN_OWN games on any of them with the last inside RECENT days.
export const MIN_OWN = 3, RECENT = 60;
export function toTake(names, us, asof) {
  let best = null;
  for (const c of names) for (const p of us) {
    const v = p.own[c];
    if (!v || v[1] < MIN_OWN || (new Date(asof) - new Date(v[2])) / 864e5 > RECENT) continue;
    if (!best || v[0] > best.w) best = { c, name: p.name, w: v[0], n: v[1], last: v[2] };
  }
  return best;
}
