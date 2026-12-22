const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const pct = s => Math.round(s * 100) + "%";
// Raw scores order the champions; the percentages shown are read from the tables fitted on older series.
const one = s => chance(DATA.cal.player, s), five = s => chance(DATA.cal.team, s);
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
const gone = () => states[at].gone.filter(x => x.g < game || (x.g === game && (x.live || !played())));
const bans = () => states[at].bans[game] || (states[at].bans[game] = []);
const closed = () => new Set([...gone().map(x => x.c), ...bans()]);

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
const seated = side => seats(side === "t" ? m.them : m.us, m.meta, DATA.prior,
  states[at].gone.filter(x => x.g === game && x.t === side && (x.live || !played())).map(x => x.c));
const openBoard = () => board(m.them, m.meta, DATA.prior, closed(), seated("t"));
const chooseTake = top => toTake(top.map(e => e.c), m.us, m.asof, seated("u"));

function headline(top, take) {
  if (!top.length) return `${m.opponent}'s five picks are in.`;
  const rest = top.filter(e => !take || e.c !== take.c).map(e => e.c);
  const list = rest.length > 1 ? `${rest.slice(0, -1).join(", ")} and ${rest.at(-1)}` : rest[0];
  if (bans().length >= MAX_BANS) return take ? `Bans are done. Try to take ${take.c}.` : `Bans are done. Expect ${list}.`;
  return (take ? `Try to take ${take.c}. ` : "") + (list ? `Ban ${list}.` : "");
}

function advice(e, take) {
  if (take && take.c === e.c) return `Take it: ${take.name} has ${take.n} games on it, last on ${niceDate(take.last)}.` +
    (game < 5 ? ` A pick also keeps it from ${m.opponent} for the rest of the series.` : "");
  const start = bans().length >= MAX_BANS ? "Be ready for it." : "Ban it.";
  const p = m.us.map(x => ({ name: x.name, v: x.own[e.c] })).filter(x => x.v).sort((x, y) => y.v[0] - x.v[0])[0];
  return p ? `${start} On your side, ${p.name} has ${plural(p.v[1], "game")} on it, last on ${niceDate(p.v[2])}.` : `${start} No one on your side has played it.`;
}

function drawTop(list) {
  const top = list.slice(0, 3), take = chooseTake(top);
  $("decide").textContent = headline(top, take);
  $("top").innerHTML = top.map(e => `<div class="pick"><div class="n">${pct(five(e.s))}<small>likely pick</small></div>
<div><button class="c" type="button" data-why="${esc(e.c)}">${esc(e.c)}</button>
<p>${who(e).map(esc).join("<br>")}</p><p class="do">${esc(advice(e, take))}</p></div>
${bans().length < MAX_BANS ? `<button class="x" type="button" data-ban="${esc(e.c)}">Ban ${esc(e.c)}</button>` : ""}</div>`).join("");
  $("banned").innerHTML = bans().length ? "Banned in this game (click to undo): " +
    bans().map(c => `<button type="button" data-unban="${esc(c)}">${esc(c)}</button>`).join("") : "";
}

function drawWhy(list) {
  if (!focus && !list.length) { $("why").innerHTML = "<h2>Nothing left to deal with</h2><p>Choose the next game above.</p>"; return; }
  const c = focus || list[0].c, e = list.find(x => x.c === c);
  const p = m.them[e ? e.by[0].i : 0], role = m.meta[p.role][c] || 0;
  const own = p.own[c] ? p.own[c][0] : 0, total = own + DATA.prior * role;
  const mine = m.us.filter(x => x.own[c]).map(x => `${x.name} ${history(x, c)}`);
  const next = shares(p, m.meta[p.role], DATA.prior, new Set([...closed(), c])).slice(0, 2);
  $("why").innerHTML = `<h2>Why ${esc(c)}${e ? `: ${pct(five(e.s))}` : ""}</h2><dl>
<dt>Who would pick it</dt><dd>${e ? who(e).map(esc).join("<br>") : "Already gone."}</dd>
<dt>${ROLES[p.role]} picks by all teams lately</dt><dd>${(role * 100).toFixed(1)}% were ${esc(c)}, before anything was removed.</dd>
<dt>What drives ${esc(p.name)}'s share</dt><dd>${total ? `${Math.round(own / total * 100)}% own games, ${Math.round(DATA.prior * role / total * 100)}% what the role plays in all teams.` : "No games on record."} It rises as other champions go.</dd>
<dt>If it is gone, expect from ${esc(p.name)}</dt><dd>${next.map(x => `${esc(x.c)} ${pct(one(x.s))}`).join(", ")}</dd>
<dt>Your side on it</dt><dd>${mine.length ? mine.map(esc).join("<br>") : "No games"}</dd></dl>`;
}

function drawFive(shut) {
  $("fiveTitle").textContent = `${m.opponent}'s five players`;
  const done = seated("t");
  $("five").innerHTML = m.them.map((p, i) => {
    const top = shares(p, m.meta[p.role], DATA.prior, shut).slice(0, 3), lost = goneGames(p, shut);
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

// Hits among each player's first three for one played game, with the real bans of that game removed.
function checkGame(x, n) {
  const g = x.record[n - 1], out = [...g.usBans, ...g.themBans];
  const shut = new Set([...record(x, n - 1).map(e => e.c), ...out]);
  return g.them.map((c, i) => ({ c, name: x.them[i].name,
    at: 1 + shares(x.them[i], x.meta[x.them[i].role], DATA.prior, shut).findIndex(e => e.c === c) }));
}
const hits = lines => lines.filter(l => l.at >= 1 && l.at <= 3).length;
const demo = DATA.matchups.flatMap(x => x.record.map((_, i) => hits(checkGame(x, i + 1))));

function drawCheck() {
  $("checkTitle").textContent = played() ? `What ${m.opponent} really picked` : "";
  if (!played()) { $("check").innerHTML = ""; return; }
  if (!shown) { $("check").innerHTML = `<p>This game has been played. The board uses only games from before the series, plus the picks already gone.</p><button type="button" id="show">Show the real picks</button>`; return; }
  const lines = checkGame(m, game), g = m.record[game - 1];
  $("check").innerHTML = `<ul>${lines.map(l => `<li>${esc(l.name)}: <b>${esc(l.c)}</b>, ${l.at ? `number ${l.at} on the list` : "not on the list"}</li>`).join("")}</ul>
<p>With the real bans removed, ${hits(lines)} of 5 were in the first three. Over the ${demo.length} games on this page it is ${Math.round(demo.reduce((a, b) => a + b, 0) / demo.length / 5 * 100)}%, over the newest 219 series of all teams 56%.</p><p>Banned in the real game: ${esc([...g.usBans, ...g.themBans].join(", "))}.</p>`;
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
  return [`Game ${game} against ${m.opponent}`, headline(list, take), bans().length ? "Banned: " + bans().join(", ") : "",
    ...list.map((e, i) => `${i + 1}. ${e.c} ${pct(five(e.s))}. ${advice(e, take)}`),
    ...m.them.map(p => `${p.name}: ` + shares(p, m.meta[p.role], DATA.prior, closed()).slice(0, 3).map(x => `${x.c} ${pct(one(x.s))}`).join(", "))].filter(Boolean).join("\n");
}

function enter(c, how, g) {
  const side = states[at].gone.filter(x => x.g === g && x.t === how);
  if (!c) return "Choose a champion from the list";
  if (closed().has(c)) return "Already gone or banned";
  if (how === "ban" && bans().length >= MAX_BANS) return "Ten bans are already entered";
  if (how !== "ban" && side.length >= 5 && !(played() && g === game && side.every(x => !x.live))) return `Five picks are already entered for that side in game ${g}`;
  if (how === "ban") bans().push(c); else states[at].gone.push({ c, g, t: how, live: true });
  return "";
}

document.addEventListener("click", ev => {
  const b = ev.target.closest("button"); if (!b) return;
  const d = b.dataset;
  if (d.game) openGame(+d.game);
  else if (d.why) { focus = d.why; draw(); }
  else if (d.ban) { bans().push(d.ban); focus = null; draw(); }
  else if (d.unban) { states[at].bans[game] = bans().filter(c => c !== d.unban); draw(); }
  else if (d.open) { states[at].gone = states[at].gone.filter(x => x.c !== d.open); focus = null; draw(); }
  else if (b.id === "show") { shown = true; draw(); }
  else if (b.id === "reset") { states[at] = { gone: record(m, played()), bans: {} }; focus = null; draw(); }
  else if (b.id === "copy") navigator.clipboard.writeText(planText()).then(() => { b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy this plan as text"; }, 1500); });
});
$("add").addEventListener("submit", ev => {
  ev.preventDefault();
  const typed = $("champ").value.trim().toLowerCase(), how = ev.submitter.value;
  const problem = enter(NAMES.find(x => x.toLowerCase() === typed), how, how === "ban" ? game : +$("inGame").value);
  if (problem) { $("champ").setCustomValidity(problem); $("champ").reportValidity(); return; }
  $("champ").value = ""; focus = null; draw(); $("champ").focus();
});
$("champ").addEventListener("input", () => $("champ").setCustomValidity(""));
$("series").addEventListener("change", ev => openSeries(+ev.target.value));

const NAMES = [...new Set(DATA.matchups.flatMap(x => [...x.meta.flatMap(r => Object.keys(r)), ...[...x.them, ...x.us].flatMap(p => Object.keys(p.own))]))].sort();
$("names").innerHTML = NAMES.map(c => `<option value="${esc(c)}">`).join("");
$("us").textContent = DATA.us;
$("series").innerHTML = DATA.matchups.map((x, i) => `<option value="${i}">${esc(x.opponent)}, ${x.date ? niceDate(x.date) : "next series"}</option>`).join("");
const first = Math.max(0, DATA.matchups.findIndex(x => x.record.length));
$("series").value = first;
openSeries(first);
