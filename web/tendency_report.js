// Opponent tendency report with denominators. Rows: {series, game, team, kind: "pick"|"ban", champ}.
// For each game number g: N = distinct series where the team has any row in game g;
// each entry = in how many of those N series the team used the champion (n/N).
// Entries with N < minN are marked lowSample (the UI should not give a recommendation for them).
export function tendencyReport(rows, team, { topK = 5, minN = 3 } = {}) {
  const games = new Map();
  for (const r of rows) {
    if (r.team !== team) continue;
    if (!games.has(r.game)) games.set(r.game, { series: new Set(), counts: { pick: new Map(), ban: new Map() } });
    const g = games.get(r.game);
    g.series.add(r.series);
    const m = g.counts[r.kind];
    if (!m) throw new Error("unknown kind " + r.kind);
    if (!m.has(r.champ)) m.set(r.champ, new Set());
    m.get(r.champ).add(r.series);
  }
  const out = {};
  for (const [game, g] of [...games.entries()].sort((a, b) => a[0] - b[0])) {
    const N = g.series.size;
    const top = (m) => [...m.entries()]
      .map(([champ, set]) => ({ champ, n: set.size, N, label: `${set.size}/${N}` }))
      .sort((a, b) => b.n - a.n || a.champ.localeCompare(b.champ)).slice(0, topK);
    out[game] = { N, lowSample: N < minN, picks: top(g.counts.pick), bans: top(g.counts.ban) };
  }
  return out;
}
// Champions the opponent used often in earlier games that are now locked (Fearless): shown in red in the UI.
export function lockedFavorites(report, game, locked) {
  const prev = Object.entries(report).filter(([g]) => Number(g) < game).flatMap(([, v]) => v.picks);
  return [...new Set(prev.filter(p => locked.has(p.champ)).map(p => p.champ))];
}
// HTML rows for one game number. Low-sample games show the counts but no recommendation. Locked favorites are flagged.
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export function tendencyHtml(report, game, locked = new Set()) {
  const v = report[game];
  if (!v) return "<p>No rows for game " + esc(game) + ".</p>";
  const fav = new Set(lockedFavorites(report, game, locked));
  const li = (kind, e) => `<li class="${kind === "pick" && fav.has(e.champ) ? "warn" : ""}">${esc(e.champ)} ${e.label}${kind === "pick" && fav.has(e.champ) ? " (locked by Fearless)" : ""}</li>`;
  return (v.lowSample ? `<p class="warn">Low sample: N=${v.N}. Counts only, no recommendation.</p>` : `<p>N=${v.N} series</p>`) +
    "<h3>Picks</h3><ul>" + v.picks.map(e => li("pick", e)).join("") + "</ul><h3>Bans</h3><ul>" + v.bans.map(e => li("ban", e)).join("") + "</ul>";
}
