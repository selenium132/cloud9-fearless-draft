// Fearless Draft state machine (no external names/assets; champion ids are plain strings)
// Series: Bo3/Bo5. Fearless: champions picked by either team in earlier games are locked for later games.
// Phase order per game follows the standard 20-step ban/pick sequence (B=blue, R=red).
const ORDER = ["B:ban","R:ban","B:ban","R:ban","B:ban","R:ban","B:pick","R:pick","R:pick","B:pick","B:pick","R:pick",
  "R:ban","B:ban","R:ban","B:ban","R:pick","B:pick","B:pick","R:pick"];
// opts.lockRule: "pick" (default: only picks lock) or "pickban" (bans lock too).
export function newSeries(pool, bestOf = 5, opts = {}) {
  const lockRule = opts.lockRule || "pick";
  if (lockRule !== "pick" && lockRule !== "pickban") throw new Error("unknown lockRule: " + lockRule);
  return { pool: [...pool], bestOf, lockRule, games: [], cur: newGame(), locked: new Set() };
}
function newGame() { return { step: 0, bans: { B: [], R: [] }, picks: { B: [], R: [] } }; }
export function available(s) {
  const used = new Set([...s.cur.bans.B, ...s.cur.bans.R, ...s.cur.picks.B, ...s.cur.picks.R]);
  return s.pool.filter(c => !s.locked.has(c) && !used.has(c));
}
export function act(s, champ) {
  if (s.cur.step >= ORDER.length) throw new Error("game complete");
  if (!available(s).includes(champ)) throw new Error("not available: " + champ);
  const [side, kind] = ORDER[s.cur.step].split(":");
  (kind === "ban" ? s.cur.bans : s.cur.picks)[side].push(champ);
  s.cur.step++;
  return s;
}
export function endGame(s, winner) {
  if (s.cur.step < ORDER.length) throw new Error("draft not complete");
  if (s.games.length >= s.bestOf) throw new Error("series complete");
  s.cur.winner = winner;
  const lockList = [...s.cur.picks.B, ...s.cur.picks.R];
  if (s.lockRule === "pickban") lockList.push(...s.cur.bans.B, ...s.cur.bans.R);
  lockList.forEach(c => s.locked.add(c)); // Fearless lock (default: picks only)
  s.games.push(s.cur);
  s.cur = newGame();
  return s;
}
// Opponent tendency: pick/ban counts by game number from history rows {game, side, kind, champ}
export function tendency(rows, team) {
  const t = {};
  for (const r of rows) {
    if (r.team !== team) continue;
    const k = r.game + ":" + r.kind + ":" + r.champ;
    t[k] = (t[k] || 0) + 1;
  }
  return t;
}
// Remaining (unlocked) pool size per game number, for the shrinking-pool display
export function poolSize(s) { return s.pool.filter(c => !s.locked.has(c)).length; }

// ---- Depletion alert (next game) ----
// rolePools: { Top: ["id", ...] | [{id, strength}], Jungle: [...], ... }. Locked champions (picked in earlier games) are removed.
const idOf = c => (typeof c === "string" ? c : c.id);
export function depletionAlert(state, rolePools, threshold) {
  const remaining = {}, alerts = [];
  for (const [role, list] of Object.entries(rolePools)) {
    remaining[role] = list.filter(c => !state.locked.has(idOf(c))).length;
    if (remaining[role] <= threshold) alerts.push(role);
  }
  alerts.sort((a, b) => remaining[a] - remaining[b] || a.localeCompare(b));
  return { remaining, alerts };
}
// Ban priority: roles with fewer remaining champions first; inside a role, higher strength first (missing strength = 0).
export function banPriority(state, rolePools, threshold, limit = 10) {
  const { remaining } = depletionAlert(state, rolePools, threshold);
  const out = [];
  for (const [role, list] of Object.entries(rolePools)) {
    for (const c of list) {
      const id = idOf(c);
      if (state.locked.has(id)) continue;
      out.push({ role, id, strength: typeof c === "string" ? 0 : (c.strength || 0), remaining: remaining[role] });
    }
  }
  out.sort((a, b) => a.remaining - b.remaining || b.strength - a.strength || a.id.localeCompare(b.id));
  return out.slice(0, limit);
}
// Runtime-only reader for a local JSON file (data is never bundled). Node only.
export async function loadSeriesJson(path) {
  const { readFile } = await import("node:fs/promises");
  return JSON.parse(await readFile(path, "utf8"));
}
