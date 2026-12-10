// Synthetic benchmark: baseline planner (favorites order, Fearless locks ignored) vs tool-assisted planner
// (locked favorites removed from the plan before each game). Synthetic data only, fixed seed. No GRID data.
// Usage: node bench_fearless.mjs [series=100] [seed=20261211] [poolPerRole=12]
import { newSeries, act, endGame, available, depletionAlert } from "./draft_state.js";
const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];
const ORDER = ["B:ban","R:ban","B:ban","R:ban","B:ban","R:ban","B:pick","R:pick","R:pick","B:pick","B:pick","R:pick",
  "R:ban","B:ban","R:ban","B:ban","R:pick","B:pick","B:pick","R:pick"];
const N = +(process.argv[2] || 100), SEED = +(process.argv[3] || 20261211), PER = +(process.argv[4] || 12), THRESH = 3;
function rng(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const rolePools = Object.fromEntries(ROLES.map(r => [r, Array.from({ length: PER }, (_, i) => ({ id: r + i, strength: PER - i }))]));
const allIds = ROLES.flatMap(r => rolePools[r].map(c => c.id));
const roleOf = id => ROLES.find(r => id.startsWith(r));
// A team's preference: per-role weights with noise (a few clear favorites, a long tail).
function makePrefs(rand) {
  const w = {};
  for (const id of allIds) w[id] = Math.pow(rand(), 2.5);
  const perRole = Object.fromEntries(ROLES.map(r => [r, rolePools[r].map(c => c.id).sort((a, b) => w[b] - w[a])]));
  const overall = [...allIds].sort((a, b) => w[b] - w[a]);
  return { perRole, overall };
}
function runSeries(mode, seedI) {
  const rand = rng(SEED + seedI);
  const prefs = { B: makePrefs(rand), R: makePrefs(rand) };
  const s = newSeries(allIds, 5);
  const m = { lockedAttempts: 0, gameOverlap: 0, rolesExhausted: 0, minRemaining: 99, flagged: 0 };
  for (let g = 0; g < 5; g++) {
    const sides = g % 2 ? { A: "R", O: "B" } : { A: "B", O: "R" };
    // Plans made at game start. Baseline ignores locks; tool drops locked champions (lockedFavorites warning).
    const ok = c => mode === "base" || !s.locked.has(c);
    const plan = {};
    for (const side of ["B", "R"]) {
      const opp = side === "B" ? "R" : "B";
      plan[side] = { ban: prefs[opp].overall.filter(ok), pick: Object.fromEntries(ROLES.map(r => [r, prefs[side].perRole[r].filter(ok)])) };
    }
    const alerts = depletionAlert(s, rolePools, THRESH).alerts;
    if (mode === "tool") {
      m.flagged += alerts.length;
      // Tool rule: do not spend bans on roles that the alert marks as nearly depleted.
      for (const side of ["B", "R"]) plan[side].ban = plan[side].ban.filter(c => !alerts.includes(roleOf(c)));
    }
    const rem = depletionAlert(s, rolePools, THRESH).remaining;
    m.minRemaining = Math.min(m.minRemaining, ...Object.values(rem));
    const nPick = { B: 0, R: 0 };
    for (const step of ORDER) {
      const [side, kind] = step.split(":");
      const av = new Set(available(s));
      const tryList = kind === "ban" ? plan[side].ban : plan[side].pick[ROLES[nPick[side]]];
      let chosen = null;
      // Count one event per step when the first planned entry is unavailable (locked, or taken this game);
      // then skip down the plan to the first available entry.
      if (tryList.length && !av.has(tryList[0])) { if (s.locked.has(tryList[0])) m.lockedAttempts++; else m.gameOverlap++; }
      while (tryList.length) {
        const c = tryList.shift();
        if (av.has(c)) { chosen = c; break; }
      }
      if (chosen === null) { // role has nothing left: fill with any available champion
        if (kind === "pick") m.rolesExhausted++;
        chosen = [...av][0];
      }
      act(s, chosen);
      if (kind === "ban") plan[side].ban = plan[side].ban.filter(c => c !== chosen); else nPick[side]++;
      for (const sd of ["B", "R"]) for (const r of ROLES) plan[sd].pick[r] = plan[sd].pick[r].filter(c => c !== chosen);
    }
    endGame(s, g % 2 ? "R" : "B");
  }
  return m;
}
const sum = (a, k) => a.reduce((x, y) => x + y[k], 0);
const res = {};
for (const mode of ["base", "tool"]) res[mode] = Array.from({ length: N }, (_, i) => runSeries(mode, i));
const row = (name, f) => `| ${name} | ${f("base")} | ${f("tool")} |`;
const per = (mode, k) => (sum(res[mode], k) / N).toFixed(2);
const out = [
  `Synthetic Fearless Bo5 benchmark: ${N} series, seed ${SEED}, ${PER} champions per role x 5 roles (synthetic; no GRID data).`,
  "| Metric (total over series; per-series mean) | Baseline | Tool |", "|---|---|---|",
  row("Steps whose first planned champion was locked (re-selection attempt)", m => `${sum(res[m], "lockedAttempts")} (${per(m, "lockedAttempts")})`),
  row("Steps whose first planned champion was already taken this game (ban/pick overlap)", m => `${sum(res[m], "gameOverlap")} (${per(m, "gameOverlap")})`),
  row("Picks forced out of role (role exhausted)", m => `${sum(res[m], "rolesExhausted")} (${per(m, "rolesExhausted")})`),
  row("Series with at least one exhausted role", m => res[m].filter(x => x.rolesExhausted > 0).length + "/" + N),
  row("Smallest remaining pool of a role at any game start (mean)", m => (res[m].reduce((x, y) => x + y.minRemaining, 0) / N).toFixed(2)),
  row("Depletion alerts raised (role-games at or below " + THRESH + " left)", m => m === "tool" ? sum(res.tool, "flagged") : "0 (no alert)"),
];
console.log(out.join("\n"));
