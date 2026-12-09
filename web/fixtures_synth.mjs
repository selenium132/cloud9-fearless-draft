// Synthetic Bo5 (no real data). 5 roles x 14 champions; each game locks 10 picks (2 per role).
import { newSeries, act, endGame } from "./draft_state.js";
export const ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"];
export const rolePools = Object.fromEntries(ROLES.map(r => [r, Array.from({ length: 14 }, (_, i) => ({ id: r + i, strength: 14 - i }))]));
export function buildSynthBo5(games = 5) {
  const pool = [...ROLES.flatMap(r => rolePools[r].map(c => c.id)), ...Array.from({ length: 60 }, (_, i) => "Z" + i)];
  const s = newSeries(pool, 5);
  for (let g = 0; g < games; g++) {
    let ban = 0, pick = 0;
    for (let i = 0; i < 20; i++) {
      if (/ban$/.test(["B:ban","R:ban","B:ban","R:ban","B:ban","R:ban","B:pick","R:pick","R:pick","B:pick","B:pick","R:pick","R:ban","B:ban","R:ban","B:ban","R:pick","B:pick","B:pick","R:pick"][i])) act(s, "Z" + (g * 10 + ban++));
      else { act(s, ROLES[pick % 5] + (g * 2 + Math.floor(pick / 5))); pick++; }
    }
    endGame(s, g % 2 ? "R" : "B");
  }
  return s;
}
