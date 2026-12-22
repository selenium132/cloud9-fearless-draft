const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = s => Math.round(s * 100) + "%";
// The model orders the champions; the percentages shown are read from the curve of the current phase.
const now = () => phase(bans().length, picksNow("t").length, picksNow("t").length + picksNow("u").length);
let entries = 0;  // every ban and pick gets the next number, so the order of entry is known
const typed = g => states[at].gone.filter(x => x.g === g && (x.live || !played()));
const thisGame = () => [...bans().map(x => ({ ...x, a: "ban" })), ...typed(game).map(x => ({ ...x, a: "pick" }))].sort((x, y) => x.n - y.n);
const missing = () => 10 * (game - 1) - gone().filter(x => x.g < game).length;
// The replay covers the official order, with all earlier games known: before any ban, and from the sixth ban on.
// "First six bans in" there means before anyone's first pick.
function checked() {
  const log = thisGame(), n = bans().length;
  if (missing() > 0 || !official(log.map(x => [x.a, x.t])) || (n > 0 && n < 6)) return false;
  // "Picking" was looked at each time they were about to pick, "ten" once: before the last four picks.
  if (now() === "picking") return theirTurn(log.map(x => [x.a, x.t]));
  return now() === "ten" ? log.length === 16 : !(now() === "six" && picksNow("u").length);
}
const one = s => chance(DATA.curves[now()].player, s), five = s => chance(DATA.curves[now()].team, s);
const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
const niceDate = iso => new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

// One entry per series: what is gone (by game) and what is banned (by game). Kept while you move around.
const states = DATA.matchups.map(x => ({ gone: record(x, x.record.length), bans: {} }));
let at, m, game, focus, fromRow, shown, choice, everyone = false;

function record(series, games) {
  return series.record.slice(0, games).flatMap((g, i) =>
    [...g.them.map(c => ({ c, g: i + 1, t: "t" })), ...g.us.map(c => ({ c, g: i + 1, t: "u" }))]);
}
const played = () => m.record.length;
const lastGame = () => played() || 5;
// In a series that has been played, the picks of the game being prepared stay hidden.
// Entering a pick for a played game starts a "what if": that game and all later ones count only what was entered,
// because the real later games followed from the real picks.
const whatIf = g => played() && states[at].gone.some(x => x.g <= g && x.live);
const gone = () => states[at].gone.filter(x => (x.g < game && (x.live || !whatIf(x.g))) || (x.g === game && (x.live || !played())));
const bans = () => states[at].bans[game] || (states[at].bans[game] = []);  // [{ c, t: "t" theirs or "u" ours }]
const closed = () => new Set([...gone().map(x => x.c), ...bans().map(x => x.c)]);
const picksNow = side => states[at].gone.filter(x => x.g === game && x.t === side && (x.live || !played())).map(x => x.c);

// Champion -> number of earlier games of this series in which that side banned it.
function bansBefore(x, state, n, side) {
  const out = {};
  for (let g = 1; g < n; g++) {
    const list = x.record.length && !state.gone?.some(e => e.g <= g && e.live) ? x.record[g - 1][side === "t" ? "themBans" : "usBans"] : (state.bans[g] || []).filter(b => b.t === side).map(b => b.c);
    for (const c of list) out[c] = (out[c] || 0) + 1;
  }
  return out;
}
// Scores of one side's five for game n, with this many bans in.
function sideScores(x, state, n, side, count) {
  const own = bansBefore(x, state, n, side), other = bansBefore(x, state, n, side === "t" ? "u" : "t"), s = stage(count);
  return scores(side === "t" ? x.them : x.us, DATA.champions, s, DATA.series[s], other, own);
}
const theirs = () => sideScores(m, states[at], game, "t", bans().length);

function openSeries(i) { at = i; m = DATA.matchups[i]; openGame(played() ? Math.min(3, lastGame()) : 1); }
function openGame(n) { game = n; focus = choice = null; shown = false; draw(); }

function history(p, c) {
  const v = p.own[c];
  return v ? `${v[1]} of ${p.games} games, last on ${niceDate(v[2])}` : `none of ${p.games} games`;
}
const who = e => e.by.filter((x, i) => i === 0 || x.s >= .02).map(x => {
  const p = m.them[x.i];
  return `${p.name} (${ROLES[p.role]}) ${pct(one(x.s))}: ${history(p, e.c)}`;
});

const MAX_BANS = 10;
const seated = side => seats(sideScores(m, states[at], game, side, bans().length), picksNow(side));
const openBoard = () => board(theirs(), closed(), seated("t"));
const chooseTake = top => toTake(top.map(e => e.c), m.us, m.asof, seated("u"));
// Six bans, six picks, four bans, four picks: a ban can be made now or in the second round.
const banNext = () => bans().length < 6 || (bans().length < MAX_BANS && picksNow("t").length + picksNow("u").length >= 6);

function headline(top, take) {
  if (!top.length) return `${m.opponent}'s five picks are in.`;
  const rest = top.filter(e => !take || e.c !== take.c).map(e => e.c);
  const list = rest.length > 1 ? `${rest.slice(0, -1).join(", ")} and ${rest.at(-1)}` : rest[0];
  if (bans().length >= MAX_BANS) return take ? `Bans are done. Try to take ${take.c}.` : `Bans are done. Expect ${list}.`;
  if (!banNext()) return (take ? `Try to take ${take.c}. ` : "") + (list ? `Expect ${list}.` : "");
  return (take ? `Try to take ${take.c}. ` : "") + (list ? `Ban ${list}.` : "");
}

function advice(e, take) {
  if (take && take.c === e.c) return `Take it: ${take.name} has ${take.n} games on it, last on ${niceDate(take.last)}.` +
    (game < 5 ? ` A pick also keeps it from ${m.opponent} for the rest of the series.` : "");
  const start = bans().length >= MAX_BANS ? "Be ready for it." : banNext() ? "Ban it." : "Be ready for it, or ban it in the second round.";
  const p = m.us.map(x => ({ name: x.name, v: x.own[e.c] })).filter(x => x.v).sort((x, y) => y.v[0] - x.v[0])[0];
  return p ? `${start} On your side, ${p.name} has ${plural(p.v[1], "game")} on it, last on ${niceDate(p.v[2])}.` : `${start} No one on your side has played it.`;
}

function drawTop(list) {
  const top = list.slice(0, 3), take = chooseTake(top);
  $("decide").textContent = headline(top, take);
  $("top").innerHTML = top.map(e => `<div class="pick"><div class="n">${pct(five(e.s))}<small>chance they pick it</small></div>
<div><button class="c" type="button" data-why="${esc(e.c)}">${esc(e.c)}</button>
<p>${who(e).map(esc).join("<br>")}</p><p class="do">${esc(advice(e, take))}</p></div>
<div class="acts">${banNext() ? `<button type="button" data-put="banU" data-c="${esc(e.c)}">We ban</button>`
  : `<button type="button" data-put="t" data-c="${esc(e.c)}">They pick</button><button type="button" data-put="u" data-c="${esc(e.c)}">We pick</button>`}
${canPlan() ? `<button type="button" data-plan="${esc(e.c)}">Take or ban?</button>` : ""}</div></div>`).join("");
  drawTrack(top.length);
}

const WHEN = { before: "before any ban", six: "with the first six bans in", picking: "once they have started picking", second: "in the second round of bans", ten: "with all ten bans in" };

// This board against two lists that do not know the opponent, at this point of the draft.
function drawTrack(any) {
  if (!any) { $("track").innerHTML = ""; return; }
  if (!checked()) {
    $("track").innerHTML = `<p>${missing() > 0 ? "Enter all earlier picks of the series to see how often this board is right." : "How often the board is right was not measured at this point. It is shown before any ban, with six bans in, each time they are about to pick again, in the second round of bans and when all ten bans are in, if the draft is entered in the official order."}</p>`;
    return;
  }
  const t = DATA.track[now()], here = game > 2 ? t.late : t.early, games = game > 2 ? "games 3 to 5" : "games 1 and 2";
  const bar = (label, v, cls) => `<div class="bar"><span>${label}</span><i class="${cls}" style="width:${v * 100 * 1.6}%"></i><b>${(v * 100).toFixed(1)}%</b></div>`;
  const pt = v => (v < 0 ? "−" : "+") + Math.abs(v * 100).toFixed(1);
  const against = (row, key, gap) => `${pt(row.board - row[key])} (${pt(row[gap][0])} to ${pt(row[gap][1])})`;
  const best = here.open >= here.role ? ["open", "gapOpen", "open rate"] : ["role", "gap", "role popularity"], lead = here[best[1]];
  const verdict = lead[0] > 0 ? `The full board is ${pt(here.board - here[best[0]])} points above ${best[2]} alone.`
    : `Here ${best[2]} alone does as well: the difference of ${pt(here.board - here[best[0]])} points is within chance.`;
  const list = rates => plainList(rates, m.them, closed(), picksNow("t")).map(esc).join(", ");
  $("track").innerHTML = `<h2>How often the three names were picked in ${games}, ${WHEN[now()]}</h2>
${bar("This board", here.board, "a")}${bar("Open rate only", here.open, "b")}${bar("Role popularity only", here.role, "b")}
<p><b>${verdict}</b> ${DATA.track.series} later series, ${here.n.toLocaleString("en-US")} names; a name banned afterwards is a miss.</p>
<p>Board minus open rate in points, with 95% interval: ${against(here, "open", "gapOpen")} in ${games}, ${against(t.all, "open", "gapOpen")} in all games.</p>
<p>The two lists do not know the opponent. <b>Open rate</b>, how often a role picks a champion when it is neither gone nor banned: ${list(m.open)}. <b>Role popularity</b>, share of the role's picks: ${list(m.share)}.</p>`;
}

// Take it or ban it: the rest of this game is played many times, then the next game is read (ahead() in board_logic.js).
const canPlan = () => game < 5 && bans().length < MAX_BANS && missing() <= 0 && picksNow("u").length < 5;
const NOISE = {};
function planFor(champ, how) {
  const x = states[at], take = how === "take", side = (s, n, count, state) => sideScores(m, state, n, s, count);
  const locked = new Set([...gone().map(e => e.c), ...(take ? [champ] : [])]), shut = new Set([...closed(), champ]);
  const count = bans().length, ours = side("u", game, count, x), seatT = seated("t"), seatU = seated("u");
  let picker = -1;
  if (take) {
    const known = toTake([champ], m.us, m.asof, seatU);
    picker = known ? m.us.findIndex(p => p.name === known.name)
      : [0, 1, 2, 3, 4].filter(i => !seatU.has(i)).sort((a, b) => (ours[b].get(champ) ?? -99) - (ours[a].get(champ) ?? -99))[0];
    seatU.add(picker);
  }
  // The bans of this game count as earlier bans in the next one.
  const later = { ...x, bans: { ...x.bans, [game]: [...bans(), ...(take ? [] : [{ c: champ, t: "u" }])] } };
  const series = { ...m, record: m.record.map((g, i) => i + 1 === game ? { ...g, themBans: later.bans[game].filter(b => b.t === "t").map(b => b.c), usBans: later.bans[game].filter(b => b.t === "u").map(b => b.c) } : g) };
  const next = sideScores(series, later, game + 1, "t", 0);
  const C = DATA.champions, noise = NOISE[C.length] || (NOISE[C.length] = gumbels(2000 * 10 * C.length));
  const out = ahead([{ now: side("t", game, count, x), next, seated: seatT }, { now: ours, seated: seatU }], C, shut, locked, noise);
  return { ...out, picker, locked, chance: chance(DATA.curves.before.team, out.theirs.get(champ)) };
}

function drawPlan(list) {
  const box = $("plan"), top = list.slice(0, 3);
  if (!canPlan() || !top.length) { box.hidden = true; return; }
  box.hidden = false;
  if (!choice || !list.some(e => e.c === choice)) choice = (chooseTake(top) || top[0]).c;
  const c = choice, n = game + 1, take = planFor(c, "take"), ban = planFor(c, "ban"), already = new Set(gone().map(x => x.c));
  const people = [...m.them.map(p => ({ p, side: "t" })), ...m.us.map(p => ({ p, side: "u" }))]
    .map(x => ({ ...x, good: strong(x.p, m.asof, already) }));
  const sum = (plan, side) => people.filter(x => x.side === side).flatMap(x => x.good).reduce((a, g) => a + plan.open.get(g.c), 0).toFixed(1);
  const total = side => people.filter(x => x.side === side).flatMap(x => x.good).length;
  const cell = (plan, x) => x.good.slice(0, 5).map(g => plan.locked.has(g.c) ? `<span class="off">${esc(g.c)}</span>`
    : `<span${g.c === c ? ' class="hot"' : ""}>${esc(g.c)} ${pct(plan.open.get(g.c))}</span>`).join("") || "None";
  const main = x => x.good.some(g => g.c === c) || (x.side === "u" && x.p === m.us[take.picker]) || (x.side === "t" && x.p === m.them[list.find(e => e.c === c).by[0].i]);
  const rows = people.filter(x => everyone || main(x)), f = DATA.plans, share = k => pct((f.fate[k] || 0) / f.banned.cases);
  // The strong champion whose chance to stay open moves most, other than the one being compared.
  const move = people.flatMap(x => x.good.map(g => ({ x, c: g.c, d: Math.abs(take.open.get(g.c) - ban.open.get(g.c)) })))
    .filter(e => e.c !== c).sort((a, b) => b.d - a.d)[0];
  const names = [...new Set([...top.map(e => e.c), c])];
  box.innerHTML = `<h2>Take ${esc(c)} or ban it? What is left in game ${n}</h2>
<div class="tabs" role="group" aria-label="Champion to compare">${names.map(x => `<button type="button" data-choice="${esc(x)}" aria-pressed="${x === c}">${esc(x)}</button>`).join("")}</div>
<table class="plans"><thead><tr><th></th><th>We take it</th><th>We ban it${banNext() ? "" : " in the second round"}</th></tr></thead><tbody>
<tr><th scope="row">${esc(c)} in game ${n}</th><td>Gone for both teams. ${esc(m.us[take.picker].name)} is on it now.</td><td>Open again when game ${n} starts. <b>${pct(ban.chance)}</b> chance that ${esc(m.opponent)} picks it. You can take it then, or need another ban.${banNext() ? "" : " This assumes that nobody picks it before you ban it."}</td></tr>
${move && move.d >= .05 ? `<tr><th scope="row">Biggest other change <small>${esc(move.c)}, ${esc(move.x.p.name)}'s champion</small></th>${[take, ban].map(p => `<td>${esc(move.c)} still open: <b>${pct(p.open.get(move.c))}</b></td>`).join("")}</tr>` : ""}
${[["t", m.opponent], ["u", DATA.us]].map(([s, name]) => `<tr><th scope="row">${esc(name)}, all five <small>strong champions still open</small></th><td>about ${sum(take, s)} of ${total(s)}</td><td>about ${sum(ban, s)} of ${total(s)}</td></tr>`).join("")}
${rows.map(x => `<tr><th scope="row">${esc(x.p.name)} <small>${ROLES[x.p.role]}, ${esc(x.side === "t" ? m.opponent : DATA.us)}</small></th><td>${cell(take, x)}</td><td>${cell(ban, x)}</td></tr>`).join("")}
</tbody></table>
<button type="button" id="everyone">${everyone ? "Show only the players on it" : "Show all ten players"}</button>
<p class="note">Strong: at least three games, the last within 60 days; up to five shown, most played lately first. A percentage beside a name is the chance that it is still open in game ${n}. The rest of this game's picks are played 2,000 times with the board's chances; later bans of this game are not.</p>
<p class="note">This is a simulation. On ${DATA.track.series} later series its forecast before the first ban was that strong champions stay open ${pct(f.open.forecast)} of the time, and ${pct(f.open.happened)} did; with six bans in, ${pct(f.open_six.forecast)} and ${pct(f.open_six.happened)}. What the choice that was not made would have brought cannot be checked on old games. Of ${f.banned.cases} names on the board that were then banned, ${share("banned again")} were banned again in the next game, ${share("picked by them")} were picked by the opponent (forecast ${pct(f.banned.forecast)}) and ${share("picked by us")} by the side that had banned them.</p>`;
}

function drawWhy(list) {
  if (!focus && !list.length) { $("why").innerHTML = "<h2>Nothing left to deal with</h2><p>Choose the next game above.</p>"; return; }
  const c = focus || list[0].c, e = list.find(x => x.c === c);
  const i = e ? e.by[0].i : 0, p = m.them[i], role = m.share[p.role][c] || 0, open = m.open[p.role][c] || 0;
  const mine = m.us.filter(x => x.own[c]).map(x => `${x.name} ${history(x, c)}`);
  const next = shares(theirs()[i], new Set([...closed(), c])).slice(0, 2);
  $("why").innerHTML = `<h2>Why ${esc(c)}${e ? `: ${pct(five(e.s))}` : ""}</h2><dl>
<dt>Who would pick it</dt><dd>${e ? who(e).map(esc).join("<br>") : "Already gone."}</dd>
<dt>${ROLES[p.role]} picks by all teams lately</dt><dd>${(role * 100).toFixed(1)}% were ${esc(c)}. When it was neither gone nor banned, teams picked it there about ${(open * 100).toFixed(0)}% of the time (recent games count more).</dd>
<dt>If it is gone, expect from ${esc(p.name)}</dt><dd>${next.map(x => `${esc(x.c)} ${pct(one(x.s))}`).join(", ")}</dd>
<dt>Your side on it</dt><dd>${mine.length ? mine.map(esc).join("<br>") : "No games"}</dd></dl>`;
}

function drawFive(shut) {
  const list = theirs();
  $("fiveTitle").textContent = `${m.opponent}'s five players`;
  const done = seated("t");
  $("five").innerHTML = m.them.map((p, i) => {
    const top = shares(list[i], shut).slice(0, 3), lost = goneGames(p, new Set(gone().map(x => x.c)));
    return `<tr><th scope="row">${esc(p.name)} <span style="font-weight:400;color:var(--soft)">${ROLES[p.role]}</span></th>
<td class="g">${lost} of ${p.games} (${p.games ? pct(lost / p.games) : "0%"})<span class="m"> past games on champions now gone</span></td>` + (done.has(i) ? '<td colspan="3">Has picked in this game</td>' : top.map(x =>
      `<td><button type="button" data-why="${esc(x.c)}" style="--w:${pct(one(x.s))}">${esc(x.c)}<b>${pct(one(x.s))}</b></button></td>`).join("")) + "</tr>";
  }).join("");
}

function drawGone() {
  const rows = [];
  for (let g = 1; g <= game; g++) {
    const here = gone().filter(x => x.g === g);
    if (g === game && !here.length) continue;
    rows.push(`<div>Game ${g}</div><div>${here.map(x =>
      `<button type="button" class="${x.t}" title="Click to reopen" data-open="${esc(x.c)}" data-g="${g}">${esc(x.c)}</button>`).join("") || "Nothing entered yet"}</div>`);
  }
  $("gone").innerHTML = rows.join("") || "<div style='grid-column:1/-1'>Nothing yet. Enter picks and bans as they happen.</div>";
  $("inGame").hidden = game === 1 || played() > 0;
  $("inGame").innerHTML = Array.from({ length: game }, (_, i) => `<option value="${game - i}">Game ${game - i}</option>`).join("");
  $("reset").textContent = played() ? "Back to the real record" : "Clear this series";
}

// Where each real pick of one played game stood in that player's row, with the first six real bans in.
const firstSix = g => [...g.usBans.slice(0, 3).map(c => ({ c, t: "u" })), ...g.themBans.slice(0, 3).map(c => ({ c, t: "t" }))];
function checkGame(x, n) {
  const g = x.record[n - 1], shut = new Set([...record(x, n - 1).map(e => e.c), ...firstSix(g).map(b => b.c)]);
  const list = sideScores(x, { bans: {} }, n, "t", 6);
  return g.them.map((c, i) => ({ c, name: x.them[i].name, at: 1 + shares(list[i], shut).findIndex(e => e.c === c) }));
}
const hits = lines => lines.filter(l => l.at >= 1 && l.at <= 3).length;
const demo = DATA.matchups.flatMap(x => x.record.map((_, i) => hits(checkGame(x, i + 1))));

function drawCheck() {
  $("checkTitle").textContent = played() ? `What ${m.opponent} really picked` : "";
  if (!played()) { $("check").innerHTML = ""; return; }
  if (!shown) { $("check").innerHTML = `<p>This game has been played. The board uses only games from before the series, plus the picks already gone.</p><button type="button" id="show">Show the real picks</button>`; return; }
  const lines = checkGame(m, game), g = m.record[game - 1];
  $("check").innerHTML = `<ul>${lines.map(l => `<li>${esc(l.name)}: <b>${esc(l.c)}</b>, ${l.at ? `number ${l.at} on the list` : "not on the list"}</li>`).join("")}</ul>
<p>These places are with the first six real bans in: ${hits(lines)} of 5 were in the first three of the player's row. Over the ${demo.length} games on this page it is ${Math.round(demo.reduce((a, b) => a + b, 0) / demo.length / 5 * 100)}%, over ${DATA.track.series} later series of all teams ${pct(DATA.track.row)}.</p><p>Banned in the real game: ${esc([...g.usBans, ...g.themBans].join(", "))}.</p>`;
}

// What is in so far, above the names, newest first.
function drawEnter() {
  const n = (side, a) => thisGame().filter(x => x.t === side && x.a === a).length;
  const six = played() && bans().length < 6 ? ' <button type="button" id="six">Restart this game with its six real bans</button>' : "";
  $("count").innerHTML = `<b>Game ${game} so far:</b> bans ${n("u", "ban")} ours, ${n("t", "ban")} theirs. Picks ${n("u", "pick")} ours, ${n("t", "pick")} theirs.${six}`;
  $("log").innerHTML = thisGame().reverse().map(x => `<button type="button" class="${x.a === "ban" ? "ban" : "in"} ${x.t}" ${x.a === "ban" ? "data-unban" : `data-g="${game}" data-open`}="${esc(x.c)}" aria-label="Undo: ${x.t === "t" ? "they" : "we"} ${x.a === "ban" ? "banned" : "picked"} ${esc(x.c)}">${esc(x.c)} ×</button>`).join("");
}

const narrow = matchMedia("(max-width:820px)");
function draw() {
  // Keep the keyboard where it was: the same button exists again after drawing.
  const was = document.activeElement?.closest?.("button"), key = was && Object.entries(was.dataset).map(([k, v]) => `[data-${k}="${CSS.escape(v)}"]`).join("");
  document.querySelector(".main").append($("why"));
  render();
  // On a phone the reasons open under the name that was tapped.
  const tapped = focus && narrow.matches && document.querySelector(`${fromRow ? "#five" : "#top"} [data-why="${CSS.escape(focus)}"]`);
  if (tapped) {
    (fromRow ? tapped.closest("table") : tapped.closest(".pick")).after($("why"));
    if (fromRow) $("why").scrollIntoView({ block: "nearest" });
  }
  if (was && !was.isConnected) (key ? document.querySelector(key) : null)?.focus({ preventScroll: true });
}

function render() {
  const shut = closed(), list = openBoard();
  const n = gone().filter(x => x.g < game).length, want = 10 * (game - 1);
  $("games").innerHTML = Array.from({ length: lastGame() }, (_, i) =>
    `<button type="button" data-game="${i + 1}" aria-pressed="${i + 1 === game}" aria-label="Game ${i + 1}">${i ? "" : "Game "}${i + 1}</button>`).join("");
  $("title").textContent = game === 1 ? `Game 1 against ${m.opponent}: ${shut.size ? "the draft is on." : "everything is open."}` : `Game ${game} against ${m.opponent}: ${n} champions are gone.`;
  $("sub").textContent = (m.date ? `As it stood before the series of ${niceDate(m.date)}.` : "Upcoming series.") +
    (n < want ? ` ${want - n} of the ${want} earlier picks are not entered yet.` : " In Fearless, a champion picked once cannot be picked again by either team.") + (whatIf(game) ? " What-if: picks you typed replace the real ones from there on." : "");
  drawEnter(); drawTop(list); drawWhy(list); drawPlan(list); drawFive(shut); drawGone(); drawCheck();
  $("bansTitle").textContent = `Champions ${m.opponent} is likely to ban first`;
  $("bans").textContent = firstBans(m.theirBans, m.banShare, DATA.banPrior, shut).map(x => `${x.c} (${x.n})`).join(", ") +
    `. In brackets: how often it was one of their first three bans in their last ${m.theirBans.games} games. ` +
    "The order also counts what all teams have banned first lately. Have a second choice ready if your plan needs one of these.";
}

function planText() {
  const list = openBoard().slice(0, 3), take = chooseTake(list);
  return [`Game ${game} against ${m.opponent}`, headline(list, take), bans().length ? "Banned: " + bans().map(x => x.c).join(", ") : "",
    ...[["They picked", "t"], ["We picked", "u"]].map(([label, side]) => picksNow(side).length ? `${label}: ${picksNow(side).join(", ")}` : ""),
    ...list.map((e, i) => `${i + 1}. ${e.c} ${pct(five(e.s))}. ${advice(e, take)}`),
    ...m.them.map((p, i) => `${p.name}: ` + (seated("t").has(i) ? "has picked" : shares(theirs()[i], closed()).slice(0, 3).map(x => `${x.c} ${pct(one(x.s))}`).join(", ")))].filter(Boolean).join("\n");
}

function enter(c, how, g) {
  const fresh = !played() || g === game || whatIf(g);
  const side = states[at].gone.filter(x => x.g === g && x.t === how && (!played() || !fresh || x.live));
  if (!c) return "Choose a champion from the list";
  if (closed().has(c)) return "Already gone or banned";
  const ban = how === "banT" || how === "banU";
  if (ban && bans().length >= MAX_BANS) return "Ten bans are already entered";
  const mine = bans().filter(x => x.t === (how === "banT" ? "t" : "u")).length;
  if (ban && mine >= (picksNow("t").length + picksNow("u").length >= 6 ? 5 : 3)) return mine >= 5 ? "Five bans are already entered for that side" : "Three bans a side come before the first six picks";
  if (!ban && side.length >= 5) return `Five picks are already entered for that side in game ${g}`;
  if (ban) bans().push({ c, t: how === "banT" ? "t" : "u", n: ++entries }); else states[at].gone.push({ c, g, t: how, live: true, n: ++entries });
  return "";
}

document.addEventListener("click", ev => {
  const b = ev.target.closest("button"); if (!b) return;
  const d = b.dataset;
  if (d.game) openGame(+d.game);
  else if (d.why) { focus = d.why; fromRow = !!b.closest("#five"); draw(); fromRow = false; }
  else if (d.put) { const problem = enter(d.c, d.put, game); if (problem) b.textContent = problem; else { focus = null; draw(); } }
  else if (d.plan) { choice = d.plan; draw(); $("plan").scrollIntoView({ behavior: "smooth" }); }
  else if (d.choice) { choice = d.choice; draw(); }
  else if (b.id === "everyone") { everyone = !everyone; draw(); }
  else if (d.unban) { states[at].bans[game] = bans().filter(x => x.c !== d.unban); draw(); }
  else if (d.open) { states[at].gone = states[at].gone.filter(x => x.c !== d.open || x.g !== +d.g); focus = null; draw(); }
  else if (b.id === "six") {
    // The real six replace whatever was typed for this game, so the board is the one the check below uses.
    states[at].gone = states[at].gone.filter(x => !(x.g === game && x.live));
    states[at].bans[game] = firstSix(m.record[game - 1]).map(x => ({ ...x, n: ++entries }));
    focus = null; draw();
  }
  else if (b.id === "show") { shown = true; draw(); }
  else if (b.id === "reset") { states[at] = { gone: record(m, played()), bans: {} }; focus = null; draw(); }
  else if (b.id === "copy") navigator.clipboard.writeText(planText()).then(() => { b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy this plan as text"; }, 1500); });
});
$("add").addEventListener("submit", ev => {
  ev.preventDefault();
  const typed = $("champ").value.trim().toLowerCase(), how = ev.submitter.value;
  const problem = enter(NAMES.find(x => x.toLowerCase() === typed), how, how.startsWith("ban") ? game : +$("inGame").value);
  if (problem) { $("champ").setCustomValidity(problem); $("champ").reportValidity(); return; }
  $("champ").value = ""; focus = null; draw();
  // On a phone the keyboard would cover the new names: close it and put the entry box at the top.
  if (narrow.matches) { $("champ").blur(); document.querySelector(".enter").scrollIntoView(); } else $("champ").focus();
});
$("champ").addEventListener("input", () => $("champ").setCustomValidity(""));
$("series").addEventListener("change", ev => openSeries(+ev.target.value));

const NAMES = DATA.champions;
$("names").innerHTML = NAMES.map(c => `<option value="${esc(c)}">`).join("");
$("us").textContent = DATA.us;
$("series").innerHTML = DATA.matchups.map((x, i) => `<option value="${i}">${esc(x.opponent)}, ${x.date ? niceDate(x.date) : "next series"}</option>`).join("");
const first = Math.max(0, DATA.matchups.findIndex(x => x.record.length));
$("series").value = first;
openSeries(first);
