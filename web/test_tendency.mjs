import assert from "node:assert/strict";
import { tendencyReport, lockedFavorites } from "./tendency_report.js";
const rows = [];
const add = (series, game, kind, champ) => rows.push({ series, game, team: "X", kind, champ });
add("s1",1,"pick","A"); add("s2",1,"pick","A"); add("s3",1,"pick","B"); add("s3",1,"ban","C");
add("s1",1,"pick","A"); // duplicate in same series counts once
add("s1",2,"pick","D");
rows.push({ series: "s9", game: 1, team: "Y", kind: "pick", champ: "A" }); // other team ignored
const r = tendencyReport(rows, "X", { minN: 3 });
assert.equal(r[1].N, 3); assert.equal(r[1].picks[0].label, "2/3"); assert.equal(r[1].picks[0].champ, "A");
assert.equal(r[1].lowSample, false); assert.equal(r[2].N, 1); assert.equal(r[2].lowSample, true);
assert.equal(r[1].bans[0].label, "1/3");
assert.deepEqual(lockedFavorites(r, 2, new Set(["A", "Z"])), ["A"]);
assert.throws(() => tendencyReport([{ series: "s", game: 1, team: "X", kind: "zz", champ: "A" }], "X"), /unknown kind/);
import { tendencyHtml } from "./tendency_report.js";
const h = tendencyHtml(r, 2, new Set(["A"]));
assert.match(h, /Low sample: N=1/); assert.match(tendencyHtml(r, 1), /A 2\/3/);
assert.match(tendencyHtml(r, 1), /N=3 series/);
console.log("ok: tendency report tests passed");
