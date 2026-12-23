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
let replayOn = false, forecast = null;  // forecast: comfort picks open in the next game after a take and after a ban
let at, m, game, sel, shown, next = false, replaying = 0;  // sel: the champion looked at; next: showing the two next games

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
function openGame(n) { game = n; sel = null; next = shown = false; draw(); }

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

// The players' comfort picks as the series began: strong() with nothing gone. They stay in this order while the series runs.
const pools = () => {
  return m.pools || (m.pools = {
    t: m.them.map(p => strong(p, m.asof, new Set())),
    u: m.us.map(p => strong(p, m.asof, new Set()))
  });
};
const countLeft = (side, gone) => pools()[side].flat().filter(x => !gone.has(x.c)).length;
const goneBefore = n => new Set(gone().filter(x => x.g < n).map(x => x.c));
const GLYPH = ["M5 21V5h16M10 21V10h11", "M5 5c8 4 9 9 8 17M21 5c-8 4-9 9-8 17", "M5 21 21 5M5 13V5h8M21 13v8h-8", "M21 5v16H5M16 5v11H5", "M13 4v18M4 10l9 4 9-4M8 18l5 4 5-4"];  // our own marks, one per role
const glyph = r => `<svg viewBox="0 0 26 26" role="img" aria-label="${ROLES[r]}"><path d="${GLYPH[r]}"/></svg>`;

// Which player gets which of a side's picks in this game: champion or undefined per player, by the rule of seats().
function seatOf(side, picks) {
  const five = sideScores(m, states[at], game, side, bans().length), out = [];
  picks.forEach((c, i) => {
    const before = seats(five, picks.slice(0, i));
    for (const p of seats(five, picks.slice(0, i + 1))) if (!before.has(p)) out[p] = c;
  });
  return out;
}

// One picture of the board. gone: champion -> game it was picked in; shut: banned now; slots: this game's pick per player.
function stageHtml(gone, shut, slots, likely, hit) {
  const chips = (side, i) => {
    const pool = pools()[side][i].map(x => x.c), extra = side === "t" ? likely.filter(e => e.by[0].i === i && !pool.includes(e.c)).map(e => e.c) : [];
    return [...pool, ...extra].map(c => {
      const g = gone.get(c), e = side === "t" && likely.find(x => x.c === c && x.by[0].i === i), out = g || shut.has(c);
      const cls = ["chip", g ? "gone" : shut.has(c) ? "ban" : extra.includes(c) ? "new" : "", c === sel ? "sel" : "", c === hit ? "hit" : "", slots[side][i] === c ? "done" : ""].filter(Boolean).join(" ");
      return `<button type="button" class="${cls}" data-sel="${esc(c)}" title="${esc(c)}: ${g ? `picked in game ${g}, gone for the series` : shut.has(c) ? "banned in this game, open again in the next" : esc(history(m[side === "t" ? "them" : "us"][i], c))}">${esc(c)}${e && !out ? `<b>${pct(five(e.s))}</b>` : ""}</button>`;
    }).join("");
  };
  const total = side => pools()[side].flat().length, left = side => pools()[side].flat().filter(x => !gone.has(x.c)).length;
  const score = (side, name) => `<div class="side ${side}"><span>${esc(name)}</span> <em>${left(side)}</em><small>of ${total(side)} comfort picks left</small></div>`;
  const banned = side => [...shut].filter(x => x[1] === side).map(([c]) => `<button type="button" data-unban="${esc(c)}" title="Undo this ban">${esc(c)}</button>`).join("");
  const slot = (side, i) => slots[side][i] ? `<button type="button" class="slot ${side} on" title="Undo this pick" data-g="${game}" data-open="${esc(slots[side][i])}">${esc(slots[side][i])}</button>` : `<div class="slot ${side}"></div>`;
  return `<div class="stage"><div class="score${shut.size ? "" : " nobans"}">${score("u", DATA.us)}<div class="bans">${played() && !shut.size && !replayOn ? `<button type="button" id="six">Load the six real first bans</button>` : `<p>${replayOn ? "Bans not shown" : esc(step())}</p>`}<div>${banned("u")}</div><div>${banned("t")}</div></div>${score("t", m.opponent)}</div>
${ROLES.map((_, i) => `<div class="row"><div class="half u"><h3>${esc(m.us[i].name)}</h3><div class="chips">${chips("u", i)}</div></div><div class="mid">${slot("u", i)}${glyph(i)}${slot("t", i)}</div><div class="half t"><h3>${esc(m.them[i].name)}</h3><div class="chips">${chips("t", i)}</div></div></div>`).join("")}</div>`;
}

// Where the draft is: six bans, six picks, four bans, four picks.
function step() {
  const b = bans().length, p = picksNow("t").length + picksNow("u").length;
  return b < 6 && !p ? `First bans: ${b} of 6` : p < 6 ? `First picks: ${p} of 6` : b < MAX_BANS ? `Second bans: ${b - 6} of 4` : p < 10 ? `Last picks: ${p - 6} of 4` : "Draft complete";
}

const hasPast = () => game > 1 && missing() <= 0;
function drawStage(list) {
  const slots = { t: seatOf("t", picksNow("t")), u: seatOf("u", picksNow("u")) };
  const html = stageHtml(new Map(gone().map(x => [x.c, x.g])), new Map(bans().map(b => [b.c, b.t])), slots, list.slice(0, 3));
  $("stage").innerHTML = html + `<div class="key"><span class="open"><i class="a"></i>Open comfort pick: 3+ games, last within 60 days</span><span><i class="b"></i>Picked: gone for series</span><span><i class="c"></i>Banned: back next game</span>${hasPast() ? '<button type="button" id="replay">Replay the picks</button>' : ""}</div>`;
}

// Show the picks of the earlier games one after the other. The data has no order across the two teams, so it goes by role.
function replay() {
  replayOn = true;
  const run = ++replaying, all = gone().filter(x => x.g < game), order = [];
  for (let g = 1; g < game; g++) for (let i = 0; i < 5; i++) for (const t of ["u", "t"]) order.push(all.filter(x => x.g === g && x.t === t)[i]);
  const show = k => {
    if (run !== replaying) return;
    if (k > order.length) { draw(); return; }
    const past = order.slice(0, k), last = past.at(-1), slots = { u: [], t: [] };
    if (last) for (const t of ["u", "t"]) slots[t] = past.filter(x => x.g === last.g && x.t === t).map(x => x.c);
    $("title").textContent = last ? `Game ${last.g}: ${last.t === "u" ? DATA.us : m.opponent} picks ${last.c}` : "Before game 1, everything is open";
    $("stage").innerHTML = stageHtml(new Map(past.map(x => [x.c, x.g])), new Map(), slots, [], last?.c) + '<div class="key"><button type="button" id="replay">Stop</button></div>';
    setTimeout(show, k && k % 10 ? 330 : 900, k + 1);
  };
  show(0);
}

const WHEN = { before: "before any ban", six: "with the first six bans in", picking: "once they have started picking", second: "in the second round of bans", ten: "with all ten bans in" };

// This board against two lists that do not know the opponent, at this point of the draft.
function drawTrack(any) {
  if (!any || !checked()) {
    $("honest").textContent = "";
    $("track").innerHTML = `<p>${missing() > 0 ? "Enter all earlier picks of the series to see how often the names are right." : "This was not measured at this point. It is shown before any ban, with six bans in, each time they are about to pick again, in the second round of bans and when all ten bans are in, if the draft is entered in the official order."}</p>`;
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
  $("honest").textContent = `The three likeliest names are a starting point: in ${games}, ${WHEN[now()]}, ${(here.board * 100).toFixed(1)}% of them were picked. ${best[2][0].toUpperCase() + best[2].slice(1)} alone gets ${(here[best[0]] * 100).toFixed(1)}%.`;
  $("track").innerHTML = `<p>Names picked in ${games}, ${WHEN[now()]}</p>
${bar("This board", here.board, "a")}${bar("Open rate only", here.open, "b")}${bar("Role popularity only", here.role, "b")}
<p style="margin-top:12px"><b>${verdict}</b> ${DATA.track.series} later series, ${here.n.toLocaleString("en-US")} names; a name banned afterwards is a miss.</p>
<p>Board minus open rate in points, with 95% interval: ${against(here, "open", "gapOpen")} in ${games}, ${against(t.all, "open", "gapOpen")} in all games.</p>
<p>The two lists do not know the opponent. <b>Open rate</b>, how often a role picks a champion when it is neither gone nor banned: ${list(m.open)}. <b>Role popularity</b>, share of the role's picks: ${list(m.share)}.</p>
<p>A percentage beside a name is the chance that one of their five picks it in this game. If it is banned or taken first, that counts as not picked. It is not the chance to win. With all ten bans in, percentages above 20% have read 2 to 5 points high.</p>`;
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

// The next game after taking the champion and after banning it, side by side.
const points = n => n.toFixed(1);
function drawNext() {
  const c = sel, n = game + 1, take = planFor(c, "take"), ban = planFor(c, "ban"), lost = new Set(gone().map(x => x.c));
  const left = { t: pools().t.map(p => p.filter(x => !lost.has(x.c))), u: pools().u.map(p => p.filter(x => !lost.has(x.c))) };
  const sum = (plan, side) => left[side].flat().reduce((a, x) => a + plan.open.get(x.c), 0), diff = side => +points(sum(take, side)) - +points(sum(ban, side));
  const moved = x => x.c !== c && Math.abs(take.open.get(x.c) - ban.open.get(x.c)) >= .045;
  const loud = i => ["t", "u"].some(s => left[s][i].some(x => x.c === c || moved(x)));
  const chip = (plan, x, loudNow) => plan.locked.has(x.c) ? `<span class="chip gone key1">${esc(x.c)}</span>`
    : `<span class="chip${x.c === c ? " key1" : ""}" style="--w:${pct(plan.open.get(x.c))}">${esc(x.c)}${loudNow ? `<b>${pct(plan.open.get(x.c))}</b>` : ""}</span>`;
  // The opponent who loses most between the two, by comfort picks expected open.
  const each = (plan, i) => left.t[i].reduce((a, x) => a + plan.open.get(x.c), 0), hurt = [0, 1, 2, 3, 4].sort((a, b) => (each(take, a) - each(ban, a)) - (each(take, b) - each(ban, b)))[0];
  forecast = { us: [sum(take, "u"), sum(ban, "u")], them: [sum(take, "t"), sum(ban, "t")] };
  const board = (plan, how) => `<section class="next" aria-label="Game ${n} if we ${how} ${esc(c)}"><header><h2>${how === "take" ? `Take ${esc(c)}` : `Ban ${esc(c)}`}</h2>${how === "take" || banNext() ? `<button type="button" data-put="${how === "take" ? "u" : "banU"}" data-c="${esc(c)}">We ${how} it</button>` : ""}</header>
<p>${how === "take" ? `Gone for both teams. ${esc(m.us[plan.picker].name)} plays it now.` : `Back in game ${n}: ${esc(m.opponent)} picks it <b>${pct(plan.chance)}</b> of the time.${banNext() ? "" : " If it is still open at our second bans."}`}</p>
<div class="score">${[["u", DATA.us], ["t", m.opponent]].map(([s, name]) => `<div class="side ${s}"><em>${points(sum(plan, s))}</em><small>of ${left[s].flat().length} open for</small><span>${esc(name)}</span><div class="gauge"><i style="width:${left[s].flat().length ? sum(plan, s) / left[s].flat().length * 100 : 0}%"></i></div></div>`).join("")}</div>
${ROLES.map((_, i) => `<div class="row${loud(i) ? "" : " quiet"}">${["u", "t"].map(s => `<div class="half ${s}"><span class="who">${esc(m[s === "t" ? "them" : "us"][i].name)}</span><div class="chips">${left[s][i].map(x => chip(plan, x, loud(i))).join("")}</div></div>`).join("")}</div>`).join("")}</section>`;
  const d = diff("t");
  const a = points(each(take, hurt)), b = points(each(ban, hurt));
  $("title").textContent = +b - +a >= .05 ? `${m.them[hurt].name} in game ${n}: ${a} comfort picks if we take ${c}, ${b} if we ban it`
    : Math.abs(d) < .05 ? `Take or ban ${c}, ${m.opponent} has as many comfort picks in game ${n}`
    : `If we take ${c}, ${m.opponent} has ${points(Math.abs(d))} ${d < 0 ? "fewer" : "more"} comfort picks in game ${n} than if we ban it`;
  $("stage").innerHTML = `<div class="two">${board(take, "take")}${board(ban, "ban")}</div>
<div class="key"><span>From 2,000 simulations. A percentage is the chance that the champion is still open when game ${n} starts.</span><button type="button" id="all">Show all five roles</button></div>`;
}
function drawHow() {
  const f = DATA.plans, share = k => pct((f.fate[k] || 0) / f.banned.cases);
  $("how").innerHTML = `<p>A comfort pick is a champion the player had at least three games on when the series began, the last within 60 days. The rest of this game's picks are played 2,000 times with the board's chances; later bans of this game are not.</p>
<p>This is a simulation. On ${DATA.track.series} later series its forecast before the first ban was that comfort picks stay open ${pct(f.open.forecast)} of the time, and ${pct(f.open.happened)} did; with six bans in, ${pct(f.open_six.forecast)} and ${pct(f.open_six.happened)}.</p>
<p>What the choice that was not made would have brought cannot be checked on old games. Of ${f.banned.cases} names on the board that were then banned, ${share("banned again")} were banned again in the next game, ${share("picked by them")} were picked by the opponent (forecast ${pct(f.banned.forecast)}) and ${share("picked by us")} by the side that had banned them.</p>`;
}

function drawWhy(list) {
  const c = sel;
  $("dWhy").hidden = !c;
  if (!c) return;
  const e = list.find(x => x.c === c), i = e ? e.by[0].i : 0, p = m.them[i], role = m.share[p.role][c] || 0, open = m.open[p.role][c] || 0;
  const mine = m.us.filter(x => x.own[c]).map(x => `${x.name} ${history(x, c)}`);
  const after = shares(theirs()[i], new Set([...closed(), c])).slice(0, 2), top = list.slice(0, 3);
  $("whyTitle").textContent = e ? `Why ${c} is at ${pct(five(e.s))}` : `${c} is not open in this game`;
  $("why").innerHTML = `<dl>${e ? `<dt>Our move</dt><dd>${esc(advice(e, chooseTake(top)))}</dd>
<dt>Who would pick it</dt><dd>${who(e).map(esc).join("<br>")}</dd>` : ""}
<dt>${ROLES[p.role]} picks by all teams lately</dt><dd>${(role * 100).toFixed(1)}% were ${esc(c)}. When it was neither gone nor banned, teams picked it there about ${(open * 100).toFixed(0)}% of the time (recent games count more).</dd>
<dt>If it is gone, expect from ${esc(p.name)}</dt><dd>${after.map(x => `${esc(x.c)} ${pct(one(x.s))}`).join(", ")}</dd>
<dt>Your side on it</dt><dd>${mine.length ? mine.map(esc).join("<br>") : "No games"}</dd></dl>`;
}

function drawFive(shut) {
  const list = theirs(), done = seated("t");
  $("fiveTitle").textContent = `What each ${m.opponent} player is likely to pick`;
  $("five").innerHTML = m.them.map((p, i) => `<tr><th scope="row">${esc(p.name)}, ${ROLES[p.role]}</th>` +
    (done.has(i) ? '<td colspan="3">Has picked in this game</td>' : shares(list[i], shut).slice(0, 3).map(x => `<td>${esc(x.c)} ${pct(one(x.s))}</td>`).join("")) + "</tr>").join("");
}

// Every pick of the series up to now; a tap takes one back.
function drawGone() {
  $("dGone").hidden = !gone().length;
  $("gone").innerHTML = Array.from({ length: game }, (_, i) => i + 1).filter(g => gone().some(x => x.g === g)).map(g => `<div>Game ${g}</div><div>${gone().filter(x => x.g === g).map(x =>
    `<button type="button" class="${x.t}" title="Take this pick back" data-open="${esc(x.c)}" data-g="${g}">${esc(x.c)}</button>`).join("")}</div>`).join("");
}

// Games 1 to 5: what each team had left when the game began, and the picks that cost it.
function drawStrip() {
  const total = { u: pools().u.flat().length, t: pools().t.flat().length };
  $("strip").innerHTML = stripHtml(Array.from({ length: 5 }, (_, i) => {
    const n = i + 1, g = goneBefore(n), known = n <= game;
    return { n, state: n < game ? "played" : n === game ? "now" : n <= lastGame() ? "later" : "none",
      us: { name: DATA.us, left: known ? countLeft("u", g) : null, total: total.u }, them: { name: m.opponent, left: known ? countLeft("t", g) : null, total: total.t },
      either: next && n === game + 1 ? forecast : null };
  }));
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
  $("checkTitle").textContent = `What ${m.opponent} really picked`; $("dCheck").hidden = !played();
  if (!played()) { $("check").innerHTML = ""; return; }
  if (!shown) { $("check").innerHTML = `<p>This game has been played. The board uses only games from before the series, plus the picks already gone.</p><button type="button" id="show">Show the real picks</button>`; return; }
  const lines = checkGame(m, game), g = m.record[game - 1];
  $("check").innerHTML = `<ul>${lines.map(l => `<li>${esc(l.name)}: <b>${esc(l.c)}</b>, ${l.at ? `number ${l.at} on the list` : "not on the list"}</li>`).join("")}</ul>
<p>These places are with the first six real bans in: ${hits(lines)} of 5 were in the first three of the player's row. Over the ${demo.length} games on this page it is ${Math.round(demo.reduce((a, b) => a + b, 0) / demo.length / 5 * 100)}%, over ${DATA.track.series} later series of all teams ${pct(DATA.track.row)}.</p><p>Banned in the real game: ${esc([...g.usBans, ...g.themBans].join(", "))}.</p>`;
}

function draw() {
  replaying++; replayOn = false;
  // Keep the keyboard where it was: the same button exists again after drawing.
  const was = document.activeElement?.closest?.("button"), key = was && (was.id ? "#" + was.id : Object.entries(was.dataset).map(([k, v]) => `[data-${k}="${CSS.escape(v)}"]`).join(""));
  render();
  if (was && !was.isConnected) (key ? document.querySelector(key) : null)?.focus({ preventScroll: true });
}

function render() {
  const shut = closed(), list = openBoard(), top = list.slice(0, 3);
  const n = gone().filter(x => x.g < game).length, want = 10 * (game - 1);
  if (!sel || (next && shut.has(sel))) sel = (chooseTake(top) || top[0])?.c || null;
  const plan = canPlan() && sel && !shut.has(sel) && list.some(e => e.c === sel);
  next = next && plan;
  $("title").textContent = n < want ? `Game ${game} against ${m.opponent}: ${want - n} of the ${want} earlier picks are not entered yet.`
    : !top.length ? `Game ${game}: ${m.opponent}'s five picks are in.`
    : plan ? `Game ${game} against ${m.opponent}: take ${sel}, or ban it?` : `Game ${game} against ${m.opponent}: ${headline(top, chooseTake(top))}`;
  const other = plan && !top.some(e => e.c === sel) ? [list.find(e => e.c === sel)] : [];
  $("likely").innerHTML = top.length ? `<span>${esc(m.opponent)} may pick now</span>` + [...top, ...other].map(e => `<button type="button" data-sel="${esc(e.c)}" aria-pressed="${e.c === sel}">${esc(e.c)}<b>${pct(five(e.s))}</b></button>`).join("") : "";
  $("go").hidden = !plan && !next;
  $("go").textContent = next ? `Back to game ${game}` : `See what each leaves for game ${game + 1}`;
  $("add").hidden = next;
  $("six2").hidden = !played() || shut.size > gone().length;
  $("inGame").hidden = game === 1 || played() > 0;
  $("inGame").innerHTML = Array.from({ length: game }, (_, i) => `<option value="${game - i}">Game ${game - i}</option>`).join("");
  forecast = null;
  if (next) drawNext(); else drawStage(list);
  drawStrip(); drawGone(); drawTrack(top.length); drawWhy(list); drawHow(); drawFive(shut); drawCheck();
  $("reset").textContent = played() ? "Back to the real record" : "Clear this series";
  $("bansTitle").textContent = `Champions ${m.opponent} is likely to ban first`;
  $("bans").innerHTML = `<p>${firstBans(m.theirBans, m.banShare, DATA.banPrior, shut).map(x => `${esc(x.c)} (${x.n})`).join(", ")}</p><p>In brackets: how often it was one of their first three bans in their last ${m.theirBans.games} games. The order also counts what all teams have banned first lately.</p>`;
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
  else if (b.id === "all") { $("stage").classList.toggle("every"); b.textContent = $("stage").classList.contains("every") ? "Show the roles that change" : "Show all five roles"; }
  else if (b.id === "replay") { if (b.textContent === "Stop") draw(); else replay(); }
  else if (b.id === "go") { next = !next; draw(); }
  else if (d.sel) { sel = d.sel; $("champ").value = closed().has(sel) ? "" : sel; document.body.classList.toggle("typing", !closed().has(sel)); draw(); }
  else if (d.put) { const problem = enter(d.c, d.put, game); if (problem) b.textContent = problem; else { sel = null; next = false; draw(); } }
  else if (d.unban) { states[at].bans[game] = bans().filter(x => x.c !== d.unban); draw(); }
  else if (d.open) { states[at].gone = states[at].gone.filter(x => x.c !== d.open || x.g !== +d.g); sel = null; draw(); }
  else if (b.id === "six" || b.id === "six2") {
    // The real six replace whatever was typed for this game, so the board is the one the check below uses.
    states[at].gone = states[at].gone.filter(x => !(x.g === game && x.live));
    states[at].bans[game] = firstSix(m.record[game - 1]).map(x => ({ ...x, n: ++entries }));
    sel = null; draw();
  }
  else if (b.id === "show") { shown = true; draw(); }
  else if (b.id === "reset") { states[at] = { gone: record(m, played()), bans: {} }; sel = null; next = false; draw(); }
  else if (b.id === "copy") navigator.clipboard.writeText(planText()).then(() => { b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy this plan as text"; }, 1500); });
});
$("add").addEventListener("submit", ev => {
  ev.preventDefault();
  const typed = $("champ").value.trim().toLowerCase(), how = ev.submitter.value;
  const problem = enter(NAMES.find(x => x.toLowerCase() === typed), how, how.startsWith("ban") ? game : +$("inGame").value);
  if (problem) { $("champ").setCustomValidity(problem); $("champ").reportValidity(); return; }
  $("champ").value = ""; sel = null; draw();
  // On a phone the keyboard would cover the board: close it.
  if (narrow.matches) { $("champ").blur(); document.body.classList.remove("typing"); scrollTo(0, 0); } else $("champ").focus();
});
const narrow = matchMedia("(max-width:820px)");
$("champ").addEventListener("focus", () => document.body.classList.add("typing"));
$("champ").addEventListener("input", () => $("champ").setCustomValidity(""));
$("series").addEventListener("change", ev => openSeries(+ev.target.value));

const NAMES = DATA.champions;
$("names").innerHTML = NAMES.map(c => `<option value="${esc(c)}">`).join("");
$("us").textContent = `${DATA.us} against`;
$("series").innerHTML = DATA.matchups.map((x, i) => `<option value="${i}">${esc(x.opponent)}, ${x.date ? niceDate(x.date) : "next series"}</option>`).join("");
const first = Math.max(0, DATA.matchups.findIndex(x => x.record.length));
$("series").value = first;
openSeries(first);
