const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = s => Math.round(s * 100) + "%";
// The model orders the champions; the percentages shown are read from the curve of the current phase.
const now = () => phase(bans().length, picksNow("t").length, picksNow("t").length + picksNow("u").length);
// The replay checked the official order only: three bans a side, six picks, two bans a side, four picks.
function checked() {
  const b = side => bans().filter(x => x.t === side).length, picks = picksNow("t").length + picksNow("u").length, n = bans().length;
  if (n === 0) return picks === 0;
  if (n < 6 || b("t") > 5 || b("u") > 5) return false;
  if (n === 6) return b("t") === 3 && picks <= 6;
  return n < MAX_BANS ? picks === 6 : picks >= 6;
}
const one = s => chance(DATA.curves[now()].player, s), five = s => chance(DATA.curves[now()].team, s);
const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
const niceDate = iso => new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

// One entry per series: what is gone (by game) and what is banned (by game). Kept while you move around.
const states = DATA.matchups.map(x => ({ gone: record(x, x.record.length), bans: {} }));
let at, m, game, focus, shown;

function record(series, games) {
  return series.record.slice(0, games).flatMap((g, i) =>
    [...g.them.map(c => ({ c, g: i + 1, t: "t" })), ...g.us.map(c => ({ c, g: i + 1, t: "u" }))]);
}
const played = () => m.record.length;
const lastGame = () => played() || 5;
// In a series that has been played, the picks of the game being prepared stay hidden.
// Entering a pick for a played game starts a "what if": from there on that game counts only what was entered.
const whatIf = g => played() && states[at].gone.some(x => x.g === g && x.live);
const gone = () => states[at].gone.filter(x => (x.g < game && (x.live || !whatIf(x.g))) || (x.g === game && (x.live || !played())));
const bans = () => states[at].bans[game] || (states[at].bans[game] = []);  // [{ c, t: "t" theirs or "u" ours }]
const closed = () => new Set([...gone().map(x => x.c), ...bans().map(x => x.c)]);
const picksNow = side => states[at].gone.filter(x => x.g === game && x.t === side && (x.live || !played())).map(x => x.c);

// Champion -> number of earlier games of this series in which that side banned it.
function bansBefore(x, state, n, side) {
  const out = {};
  for (let g = 1; g < n; g++) {
    const list = x.record.length && !state.gone?.some(e => e.g === g && e.live) ? x.record[g - 1][side === "t" ? "themBans" : "usBans"] : (state.bans[g] || []).filter(b => b.t === side).map(b => b.c);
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
function openGame(n) { game = n; focus = null; shown = false; draw(); }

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
${banNext() ? `<button class="x" type="button" data-ban="${esc(e.c)}">Ban ${esc(e.c)}</button>` : ""}</div>`).join("");
  const six = played() && bans().length < 6 ? '<button type="button" id="six">Enter the first six real bans</button>' : "";
  $("banned").innerHTML = six + (bans().length ? "Banned in this game (click to undo): " +
    bans().map(x => `<button type="button" data-unban="${esc(x.c)}">${esc(x.c)}</button>`).join("") : "");
  drawTrack(top.length);
}

const WHEN = { before: "before any ban", six: "with the first six bans in", picking: "once they have started picking", second: "in the second round of bans", ten: "with all ten bans in" };

// This board against two lists that do not know the opponent, at this point of the draft.
function drawTrack(any) {
  if (!any) { $("track").innerHTML = ""; return; }
  if (!checked()) { $("track").innerHTML = "<p>The record of this board was not measured at this point of the draft. It is shown before any ban and from the sixth ban on.</p>"; return; }
  const t = DATA.track[now()], all = t.all;
  const bar = (label, v, cls) => `<div class="bar"><span>${label}</span><i class="${cls}" style="width:${v * 100 * 1.6}%"></i><b>${pct(v)}</b></div>`;
  const clear = gap => gap[0] > 0;
  const verdict = clear(all.gapOpen) && clear(all.gap) ? "The board is ahead of both lists."
    : clear(all.gap) ? "The board is ahead of role popularity. Its lead over the open rate is within chance."
    : clear(all.gapOpen) ? "The board is ahead of the open rate. Its lead over role popularity is within chance."
    : "The differences are within chance here.";
  const list = rates => plainList(rates, m.them, closed(), picksNow("t")).map(esc).join(", ");
  $("track").innerHTML = `<h2>How often the three names were picked, ${WHEN[now()]}</h2>
${bar("This board", all.board, "a")}${bar("Open rate only", all.open, "b")}${bar("Role popularity only", all.role, "b")}
<p>${verdict} ${DATA.track.series} later series, ${all.n.toLocaleString("en-US")} names shown; a name banned afterwards is a miss. In games 3 to 5: ${pct(t.late.board)}, ${pct(t.late.open)} and ${pct(t.late.role)}.</p>
<p>The two lists do not know the opponent. Open rate, how often a role picks a champion when it is neither gone nor banned: ${list(m.open)}. Role popularity, share of the role's picks: ${list(m.share)}.</p>`;
}

function drawWhy(list) {
  if (!focus && !list.length) { $("why").innerHTML = "<h2>Nothing left to deal with</h2><p>Choose the next game above.</p>"; return; }
  const c = focus || list[0].c, e = list.find(x => x.c === c);
  const i = e ? e.by[0].i : 0, p = m.them[i], role = m.share[p.role][c] || 0, open = m.open[p.role][c] || 0;
  const mine = m.us.filter(x => x.own[c]).map(x => `${x.name} ${history(x, c)}`);
  const next = shares(theirs()[i], new Set([...closed(), c])).slice(0, 2);
  $("why").innerHTML = `<h2>Why ${esc(c)}${e ? `: ${pct(five(e.s))}` : ""}</h2><dl>
<dt>Who would pick it</dt><dd>${e ? who(e).map(esc).join("<br>") : "Already gone."}</dd>
<dt>${ROLES[p.role]} picks by all teams lately</dt><dd>${(role * 100).toFixed(1)}% were ${esc(c)}. When it was neither gone nor banned, ${(open * 100).toFixed(0)}% of teams picked it there.</dd>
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
      `<button type="button" class="${x.t}" title="Click to reopen" data-open="${esc(x.c)}">${esc(x.c)}</button>`).join("") || "Nothing entered yet"}</div>`);
  }
  $("gone").innerHTML = rows.join("") || "<div style='grid-column:1/-1'>Nothing yet. Enter picks and bans as they happen.</div>";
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

function draw() {
  const shut = closed(), list = openBoard();
  const n = gone().filter(x => x.g < game).length, want = 10 * (game - 1);
  $("games").innerHTML = Array.from({ length: lastGame() }, (_, i) =>
    `<button type="button" data-game="${i + 1}" aria-pressed="${i + 1 === game}" aria-label="Game ${i + 1}">${i ? "" : "Game "}${i + 1}</button>`).join("");
  $("title").textContent = game === 1 ? `Game 1 against ${m.opponent}: everything is open.` : `Game ${game} against ${m.opponent}: ${n} champions are gone.`;
  $("sub").textContent = (m.date ? `As it stood before the series of ${niceDate(m.date)}.` : "Upcoming series.") +
    (n < want ? ` ${want - n} of the ${want} earlier picks are not entered yet.` : " In Fearless, a champion picked once cannot be picked again by either team.");
  drawTop(list); drawWhy(list); drawFive(shut); drawGone(); drawCheck();
  $("bansTitle").textContent = `Champions ${m.opponent} is likely to ban first`;
  $("bans").textContent = firstBans(m.theirBans, m.banShare, DATA.banPrior, shut).map(x => `${x.c} (${x.n})`).join(", ") +
    `. In brackets: how often it was one of their first three bans in their last ${m.theirBans.games} games. ` +
    "The order also counts what all teams have banned first lately. Have a second choice ready if your plan needs one of these.";
}

function planText() {
  const list = openBoard().slice(0, 3), take = chooseTake(list);
  return [`Game ${game} against ${m.opponent}`, headline(list, take), bans().length ? "Banned: " + bans().map(x => x.c).join(", ") : "",
    ...list.map((e, i) => `${i + 1}. ${e.c} ${pct(five(e.s))}. ${advice(e, take)}`),
    ...m.them.map((p, i) => `${p.name}: ` + shares(theirs()[i], closed()).slice(0, 3).map(x => `${x.c} ${pct(one(x.s))}`).join(", "))].filter(Boolean).join("\n");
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
  if (ban) bans().push({ c, t: how === "banT" ? "t" : "u" }); else states[at].gone.push({ c, g, t: how, live: true });
  return "";
}

document.addEventListener("click", ev => {
  const b = ev.target.closest("button"); if (!b) return;
  const d = b.dataset;
  if (d.game) openGame(+d.game);
  else if (d.why) { focus = d.why; draw(); }
  else if (d.ban) { const problem = enter(d.ban, "banU", game); if (problem) b.textContent = problem; else { focus = null; draw(); } }
  else if (d.unban) { states[at].bans[game] = bans().filter(x => x.c !== d.unban); draw(); }
  else if (d.open) { states[at].gone = states[at].gone.filter(x => x.c !== d.open); focus = null; draw(); }
  else if (b.id === "six") {
    const shut = closed(), have = side => bans().filter(x => x.t === side).length;
    for (const x of firstSix(m.record[game - 1])) if (!shut.has(x.c) && have(x.t) < 3) bans().push(x);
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
  $("champ").value = ""; focus = null; draw(); $("champ").focus();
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
