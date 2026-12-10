// Pure text helpers for the live draft panel (no DOM), so they can be tested with node.
import { nextStep, seriesStatus, available } from "./draft_state.js";
const SIDE = { B: "Blue", R: "Red" };
export function turnLabel(s) {
  if (seriesStatus(s).over) return "Series over";
  const n = nextStep(s);
  if (!n) return "Draft complete: record the winner";
  return `Game ${s.games.length + 1}, step ${n.step + 1}/20: ${SIDE[n.side]} ${n.kind}`;
}
export function statusLabel(s) {
  const st = seriesStatus(s);
  return `Blue ${st.wins.B} - Red ${st.wins.R} (first to ${st.need})${st.over ? ", series over" : ""}`;
}
export function lastAction(s) {
  const n = s.cur.step;
  return n === 0 ? "none" : `${n} action${n > 1 ? "s" : ""} this game, ${available(s).length} champions available`;
}
// True when the 20-step draft is complete and the series is not over (winner buttons usable).
export function winnerEnabled(s) { return s.cur.step >= 20 && !seriesStatus(s).over; }
// Act is usable while the series is running and the current draft has steps left.
export function actEnabled(s) { return !seriesStatus(s).over && s.cur.step < 20; }
