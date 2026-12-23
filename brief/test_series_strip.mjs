// The band of games 1 to 5. Run: node test_series_strip.mjs
import assert from "node:assert/strict";
import {barWidth, cost, stripHtml} from "./series_strip.js";

const cell = (n, state, us, them) => ({n, state, us: {name: "Us & Co", left: us, total: 42}, them: {name: "Them", left: them, total: 20}});
const cells = [cell(1, "played", 42, 20), cell(2, "played", 34, 14), cell(3, "now", 27, 10), cell(4, "later", null, null), cell(5, "none", null, null)];

assert.equal(barWidth(10, 20), 50);
assert.equal(barWidth(null, 20), 0);
assert.equal(barWidth(0, 0), 0);

// a game's cost is known only when the next game's start is known
assert.equal(cost(cells, 0, "us"), 8);
assert.equal(cost(cells, 1, "them"), 4);
assert.equal(cost(cells, 2, "us"), null);
assert.equal(cost(cells, 4, "us"), null);

const html = stripHtml(cells);
assert.equal(html.match(/<button/g).length, 5);
assert.ok(html.includes("width:100%") && html.includes("width:48%"));  // 42 of 42, and 20 on the same scale
assert.equal(html.match(/aria-pressed="true"/g).length, 1);
assert.equal(html.match(/ disabled/g).length, 1);
assert.ok(html.includes("Us &#38; Co 27 and Them 10") && !html.includes("Us & Co"));
assert.ok(!html.includes("null") && !html.includes("NaN"));

// while a pick and a ban are compared, the next game shows both outcomes
cells[3].either = {us: [20.8, 21], them: [6.6, 7.5]};
const both = stripHtml(cells);
assert.ok(both.includes("6.6 or 7.5") && both.includes("20.8 or 21.0") && both.includes("take or ban"));
assert.equal(both.match(/class="more"/g).length, 2);

console.log("ok series_strip");
