import assert from "node:assert/strict";
import { newSeries, act, undo, endGame, available } from "./draft_state.js";
import { turnLabel, statusLabel, lastAction } from "./draft_panel.js";
const s = newSeries(Array.from({ length: 50 }, (_, i) => "C" + i), 3);
assert.equal(turnLabel(s), "Game 1, step 1/20: Blue ban");
assert.equal(lastAction(s), "none");
act(s, "C0"); act(s, "C1");
assert.equal(turnLabel(s), "Game 1, step 3/20: Blue ban");
assert.equal(lastAction(s), "2 actions this game, 48 champions available");
undo(s);
assert.equal(turnLabel(s), "Game 1, step 2/20: Red ban");
for (let i = 0; i < 19; i++) act(s, available(s)[0]);
assert.equal(turnLabel(s), "Draft complete: record the winner");
endGame(s, "B");
assert.equal(turnLabel(s), "Game 2, step 1/20: Blue ban");
assert.equal(statusLabel(s), "Blue 1 - Red 0 (first to 2)");
for (let i = 0; i < 20; i++) act(s, available(s)[0]);
endGame(s, "B");
assert.equal(statusLabel(s), "Blue 2 - Red 0 (first to 2), series over");
assert.equal(turnLabel(s), "Series over");
{ const { actEnabled } = await import("./draft_panel.js"); assert.equal(actEnabled(s), false); }
console.log("ok: draft panel label tests passed");
{
  const { winnerEnabled } = await import("./draft_panel.js");
  const t = newSeries(Array.from({ length: 50 }, (_, i) => "D" + i), 1);
  assert.equal(winnerEnabled(t), false);
  for (let i = 0; i < 20; i++) act(t, available(t)[0]);
  assert.equal(winnerEnabled(t), true);
  endGame(t, "R");
  assert.equal(winnerEnabled(t), false);
  console.log("ok: winnerEnabled tests passed");
}
