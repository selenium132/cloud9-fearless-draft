// Pure text helpers for the live draft panel (no DOM), so they can be tested with node.
import { nextStep, seriesStatus, available } from "./draft_state.js";
const SIDE = { B: "Blue", R: "Red" };
export function turnLabel(s) {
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
