// JS port of fearless_search.py (same rule, same objective, same tie-breaks). No dependencies.
// series = {games, pool:{role:[champ]}, us:{role:{champ:comfort}}, opp:{...}}
export const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];

// Most comfortable champion in avail; ties go to the smaller name.
function best(comfort, avail) {
  let b = null;
  for (const c of avail) if (b === null || comfort[c] > comfort[b] || (comfort[c] === comfort[b] && c < b)) b = c;
  return b;
}

// One game in one role: returns the newly locked set. pick must be in avail or null.
export function playGame(opp, avail, pick) {
  if (pick !== null && !avail.includes(pick)) throw new Error("pick is locked or unknown: " + pick);
  const rest = avail.filter(c => c !== pick);
  const ban = best(opp, rest);
  const rest2 = rest.filter(c => c !== ban);
  const theirs = best(opp, rest2);
  return new Set([pick, theirs].filter(c => c !== null));
}

// plan = our picks per game (null = best available). Returns {comfort, picks}; pick null = pool empty.
export function runRole(us, opp, pool, plan, games) {
  const locked = new Set(), comfort = [], picks = [];
  for (let g = 0; g < games; g++) {
    const avail = pool.filter(c => !locked.has(c));
    const want = g < plan.length ? plan[g] : null;
    const pick = want !== null && avail.includes(want) ? want : best(us, avail);
    for (const c of playGame(opp, avail, pick)) locked.add(c);
    comfort.push(pick !== null ? us[pick] : 0);
    picks.push(pick);
  }
  return { comfort, picks };
}

// All (pick sequence, comfort per game) pairs, DFS in pool order.
function sequences(us, opp, pool, games) {
  const results = [];
  const go = (g, locked, seq, comfort) => {
    if (g === games) { results.push({ seq, comfort }); return; }
    const avail = pool.filter(c => !locked.has(c));
    for (const pick of avail.length ? avail : [null]) {
      const nl = new Set(locked);
      for (const c of playGame(opp, avail, pick)) nl.add(c);
      go(g + 1, nl, [...seq, pick], [...comfort, pick ? us[pick] : 0]);
    }
  };
  go(0, new Set(), [], []);
  return results;
}

function score(vectors) {
  const n = vectors[0].length, totals = [];
  for (let g = 0; g < n; g++) totals.push(vectors.reduce((a, v) => a + v[g], 0));
  return [Math.min(...totals), totals.reduce((a, b) => a + b, 0)];
}
const greater = (a, b) => a[0] > b[0] || (a[0] === b[0] && a[1] > b[1]);

export function objective(comfortByRole) { return score(ROLES.map(r => comfortByRole[r])); }

export function planBaseline(series) {
  const comfort = {}, picks = {};
  for (const r of ROLES) ({ comfort: comfort[r], picks: picks[r] } = runRole(series.us[r], series.opp[r], series.pool[r], [], series.games));
  return { comfort, picks, objective: objective(comfort) };
}

// Coordinate ascent over roles from the baseline; never accepts a worse plan.
export function planSearch(series) {
  const cands = {};
  for (const r of ROLES) cands[r] = sequences(series.us[r], series.opp[r], series.pool[r], series.games);
  const base = planBaseline(series);
  let cur = { ...base.comfort }, picks = { ...base.picks }, bestObj = base.objective, improved = true;
  while (improved) {
    improved = false;
    for (const r of ROLES) for (const { seq, comfort } of cands[r]) {
      const s = objective({ ...cur, [r]: comfort });
      if (greater(s, bestObj)) { bestObj = s; cur = { ...cur, [r]: comfort }; picks = { ...picks, [r]: seq }; improved = true; }
    }
  }
  return { comfort: cur, picks, objective: bestObj };
}

// First game number (1-based) in which the plan has no pick for the role, or null.
export function runsOutAt(picks) { const i = picks.indexOf(null); return i < 0 ? null : i + 1; }

// Deterministic synthetic series for the page (own generator; not the Python RNG).
/**
 * poolSize: one number, or {role: size} for thin role pools.
 * @param {number} [seed]
 * @param {number | Object<string, number>} [poolSize]
 * @param {number} [games]
 */
export function makeSyntheticSeries(seed = 11, poolSize = 8, games = 5) {
  let x = seed >>> 0;
  const rnd = () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return 1 + (x >>> 8) % 100; };
  const pool = {}, us = {}, opp = {};
  for (const r of ROLES) {
    pool[r] = Array.from({ length: typeof poolSize === "number" ? poolSize : poolSize[r] }, (_, i) => r + i);
    us[r] = Object.fromEntries(pool[r].map(c => [c, rnd()]));
    opp[r] = Object.fromEntries(pool[r].map(c => [c, rnd()]));
  }
  return { games, pool, us, opp };
}
