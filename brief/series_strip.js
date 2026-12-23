// The band under the board: games 1 to 5, with what each team had left when the game began.
// cells = [{ n, state: "played" | "now" | "later" | "none", us, them: { name, left (null: not known yet), total }, either }]
// either = { us, them: [left after we take the champion, left after we ban it] } for the next game while the two are compared.
const safe = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);

// Width of a bar in percent of the larger pool, so that both teams share one scale.
export const barWidth = (left, most) => most && left !== null ? Math.round(left / most * 100) : 0;

// What a game cost a team: comfort picks left at its start minus those left at the start of the next one.
export const cost = (cells, i, side) => {
  const next = cells[i + 1];
  return !next || cells[i][side].left === null || next[side].left === null ? null : cells[i][side].left - next[side].left;
};

export function stripHtml(cells) {
  const note = { played: "", now: "now", later: "", none: "not played" };
  const most = Math.max(0, ...cells.flatMap(x => [x.us.total, x.them.total]));
  const range = ([take, ban]) => `<i style="width:${barWidth(Math.min(take, ban), most)}%"></i><i class="more" style="width:${barWidth(Math.abs(take - ban), most)}%"></i><b>${take.toFixed(1)} or ${ban.toFixed(1)}</b>`;
  const line = (cell, i, side) => {
    const team = cell[side], lost = cost(cells, i, side);
    if (cell.either) return `<span class="${side}">${range(cell.either[side])}</span>`;
    return `<span class="${side}"><i style="width:${barWidth(team.left, most)}%"></i><b>${team.left === null ? "" : team.left}</b>${lost ? `<small>−${lost}</small>` : ""}</span>`;
  };
  return cells.map((cell, i) => {
    const said = cell.us.left === null ? "" : `, ${safe(cell.us.name)} ${cell.us.left} and ${safe(cell.them.name)} ${cell.them.left} comfort picks left at the start`;
    return `<button type="button" class="${cell.state}" data-game="${cell.n}" aria-pressed="${cell.state === "now"}" aria-label="Game ${cell.n}${said}"${cell.state === "none" ? " disabled" : ""}>
<em>Game ${cell.n}<small>${cell.either ? "take or ban" : note[cell.state]}</small></em>${line(cell, i, "us")}${line(cell, i, "them")}</button>`;
  }).join("");
}
