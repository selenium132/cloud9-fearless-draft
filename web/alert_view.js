import { tendencyReport, tendencyHtml } from "./tendency_report.js";
import { newSeries, act, undo, endGame, available, depletionAlert, banPriority } from "./draft_state.js";
import { planBaseline, planSearch, runsOutAt, makeSyntheticSeries } from "./fearless_search.js";
import { turnLabel, statusLabel, lastAction, winnerEnabled, actEnabled } from "./draft_panel.js";
const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];
let pools = Object.fromEntries(ROLES.map(r => [r, Array.from({ length: 14 }, (_, i) => ({ id: r + i, strength: 14 - i }))]));
const $ = id => document.getElementById(id);
// Plays `games` synthetic games: each locks 2 champions per role from the front of each pool.
function seriesAfter(games) {
  const all = ROLES.flatMap(r => pools[r].map(c => c.id));
  const s = newSeries([...new Set(all)], 5, { lockRule: $("lr").value });
  const lockedIds = new Set();
  for (let g = 0; g < games; g++) {
    const picks = ROLES.flatMap(r => pools[r].filter(c => !lockedIds.has(c.id)).slice(0, 2).map(c => c.id));
    picks.forEach(id => lockedIds.add(id));
    // one synthetic ban per role (next strongest after the picks); locks only under "pickban"
    const bans = ROLES.map(r => pools[r].find(c => !lockedIds.has(c.id))).filter(Boolean).map(c => c.id);
    s.games.push({ picks: { B: picks.slice(0, 5), R: picks.slice(5) }, bans: { B: bans, R: [] } });
    picks.forEach(id => s.locked.add(id));
    if (s.lockRule === "pickban") bans.forEach(id => { s.locked.add(id); lockedIds.add(id); });
  }
  return s;
}
function render() {
  const s = seriesAfter(+$("g").value), th = +$("t").value;
  const { remaining, alerts } = depletionAlert(s, pools, th);
  $("out").innerHTML = "<tr><th>Role</th><th>Remaining</th><th></th></tr>" +
    ROLES.filter(r => r in remaining).map(r => `<tr class="${alerts.includes(r) ? "warn" : ""}"><td>${r}</td><td>${remaining[r]}</td><td>${alerts.includes(r) ? "ALERT (<= " + th + ")" : ""}</td></tr>`).join("");
  $("bp").innerHTML = banPriority(s, pools, th, 10).map(b => `<li>${b.role}: ${b.id} (remaining ${b.remaining}, strength ${b.strength})</li>`).join("");
}
$("f").addEventListener("change", async e => { pools = JSON.parse(await e.target.files[0].text()).rolePools; render(); });
$("t").addEventListener("input", render); $("g").addEventListener("input", render); $("lr").addEventListener("change", render);
render();

// Tendency panel: rows JSON = {"rows":[{series,game,team,kind,champ}]} loaded locally. Without a file, synthetic rows.
let rows = [];
for (let i = 1; i <= 4; i++) for (let g = 1; g <= 3; g++) { rows.push({ series: "S" + i, game: g, team: "Synthetic", kind: "pick", champ: "Champ" + ((i + g) % 3) }); rows.push({ series: "S" + i, game: g, team: "Synthetic", kind: "ban", champ: "Ban" + (g % 2) }); }
function renderTendency() {
  const team = $("tm").value || "Synthetic", game = +$("tg").value;
  const rep = tendencyReport(rows, team, { minN: +$("tn").value });
  $("tend").innerHTML = tendencyHtml(rep, game, seriesAfter(game - 1).locked);
}
$("tf").addEventListener("change", async e => { rows = JSON.parse(await e.target.files[0].text()).rows; renderTendency(); });
for (const id of ["tm", "tg", "tn", "lr"]) $(id).addEventListener("input", renderTendency);
$("g").addEventListener("input", renderTendency);
renderTendency();

// Live draft: act on the chosen champion, undo the last action, show whose turn it is.
const live = newSeries(Array.from(new Set(ROLES.flatMap(r => pools[r].map(c => c.id)))), 5, { lockRule: "pick" });
function renderLive() {
  $("turn").textContent = turnLabel(live); $("ser").textContent = statusLabel(live); $("act").textContent = lastAction(live);
  $("do").disabled = !actEnabled(live);
  $("wb").disabled = $("wr").disabled = !winnerEnabled(live);
  $("ch").innerHTML = available(live).map(c => `<option>${c}</option>`).join("");
}
function tryLive(fn) { try { $("err").textContent = ""; fn(); } catch (e) { $("err").textContent = e.message; } renderLive(); }
$("do").addEventListener("click", () => tryLive(() => act(live, $("ch").value)));
$("un").addEventListener("click", () => tryLive(() => undo(live)));
$("wb").addEventListener("click", () => tryLive(() => endGame(live, "B")));
$("wr").addEventListener("click", () => tryLive(() => endGame(live, "R")));
renderLive();

// Series plan: planner vs frequency baseline on a synthetic series (no real team data).
function renderPlan() {
  const ser = makeSyntheticSeries(11, { Top: 8, Jungle: 6, Mid: 8, Bot: 7, Support: 6 }), base = planBaseline(ser), plan = planSearch(ser);
  const gs = Array.from({ length: ser.games }, (_, i) => i + 1);
  const cell = (r, p, i, warn) => p[i] === null ? `<td class="${warn ? "warn" : ""}">pool empty</td>` : `<td>${p[i]} (${ser.us[r][p[i]]})</td>`;
  let html = "<tr><th>Role</th><th>Plan</th>" + gs.map(g => `<th>Game ${g}</th>`).join("") + "<th>Pool empty (baseline / planner)</th></tr>";
  for (const r of ["Top", "Jungle", "Mid", "Bot", "Support"]) {
    const out = runsOutAt(base.picks[r]), outP = runsOutAt(plan.picks[r]), txt = o => o ? "game " + o : "no";
    html += `<tr><td rowspan="2">${r}</td><td>Planner</td>` + gs.map((_, i) => cell(r, plan.picks[r], i, true)).join("") + `<td rowspan="2" class="${out || outP ? "warn" : ""}">${txt(out)} / ${txt(outP)}</td></tr>`;
    html += "<tr><td>Baseline</td>" + gs.map((_, i) => cell(r, base.picks[r], i, true)).join("") + "</tr>";
  }
  $("sp").innerHTML = html;
  $("sp-sum").textContent = `Weakest game, summed over 5 roles: planner ${plan.objective[0]}, baseline ${base.objective[0]}. Series total: planner ${plan.objective[1]}, baseline ${base.objective[1]}. Each cell: champion (comfort). Role pools here hold 6-8 champions.`;
}
renderPlan();
