// The board's functions on their own, with made-up players. Run: node test_board_logic.mjs
import assert from "node:assert/strict";
import {ahead, board, chance, firstBans, goneGames, gumbels, official, phase, scores, seats, shares, stage, strong, theirTurn, toTake} from "./board_logic.js";

const champions = ["A", "B", "C"], rows = [[1, 0, -9], [-9, -9, 2]];
const player = (role, own) => ({role, name: "P" + role, games: 9, own, fixed: [rows[role], rows[role], rows[role]]});
const five = [player(0, {A: [5, 6, "2026-01-01"], B: [1, 3, "2026-01-01"]}), player(1, {C: [4, 3, "2026-01-01"]})];

// games on champions that are now closed
assert.equal(goneGames(five[0], new Set(["A"])), 6);
assert.equal(goneGames(five[0], new Set(["A", "B"])), 9);
assert.equal(goneGames(five[0], new Set(["C"])), 0);

// bans in earlier games of the series move a score, two at most
const plain = scores(five, champions, 0, [-1, .5]);
assert.equal(plain[0].get("A"), 1);
assert.equal(scores(five, champions, 0, [-1, .5], {A: 3}, {A: 1})[0].get("A"), 1 - 2 + .5);

// a closed champion leaves the board and the player's shares move to what is left
const open = board(plain, new Set(["A"]));
assert.ok(!open.some(x => x.c === "A"));
assert.ok(Math.abs(open.reduce((n, x) => n + x.s, 0) - 2) < 1e-9);
assert.equal(shares(plain[0], new Set())[0].c, "A");

// a player who has picked is not offered again
assert.deepEqual([...seats(plain, ["C"])], [1]);
assert.equal(toTake(["C"], five, "2026-01-09", new Set([1])), null);
assert.equal(toTake(["C"], five, "2026-01-09").name, "P1");
assert.equal(toTake(["C"], five, "2026-06-01"), null);

// where the draft is
assert.deepEqual([0, 5, 6, 9, 10].map(stage), [0, 0, 1, 1, 2]);
assert.deepEqual([phase(0, 0, 0), phase(6, 0, 1), phase(6, 2, 4), phase(6, 3, 6), phase(10, 3, 6)], ["before", "six", "picking", "second", "ten"]);

// a shown chance is read from the curve, from (0, 0) to a flat end
assert.ok(Math.abs(chance([[.2, .4]], .1) - .2) < 1e-12);
assert.equal(chance([[.2, .4]], .9), .4);

// the team's own bans and what all teams ban are mixed; closed champions leave
assert.deepEqual(firstBans({games: 2, bans: {A: 2}}, {B: .9, C: .1}, 10, new Set(["C"])).map(x => [x.c, x.n]), [["B", 0], ["A", 2]]);

// the replay knows the official order only: a pick before the bans, or a third ban round, is not it
const bansIn = [..."ututut"].map(t => ["ban", t]), pickOrder = s => [...s].map(t => ["pick", t]);
assert.ok(official([]) && official(bansIn) && official([...bansIn, ...pickOrder("uttuut")]));
assert.ok(official([...bansIn, ...pickOrder("uttuut"), ...[..."tutu"].map(t => ["ban", t]), ...pickOrder("tuut")]));
assert.ok(!official([["pick", "t"], ...bansIn]));
assert.ok(!official([..."uuuu"].map(t => ["ban", t])));
assert.ok(!official([...bansIn, ...pickOrder("ttt")]));
assert.ok(!official([...bansIn, ...pickOrder("ttu")]));  // the first side has one pick, not two
assert.ok(!official([...bansIn, ...pickOrder("uttuut"), ["ban", "u"]]));  // the other side bans first in round two
assert.ok(!official([...bansIn, ...pickOrder("ut"), ["ban", "t"]]));

// after u, tt, u the next pick is u again, then t
assert.deepEqual(["u", "ut", "utt", "uttu", "uttuu"].map(s => theirTurn([...bansIn, ...pickOrder(s)])), [true, true, false, false, true]);

// taking a champion closes it for the next game, banning it does not
const noise = gumbels(200 * 10 * champions.length), nobody = new Set();
const side = {now: plain, next: plain, seated: new Set([0, 1, 2, 3, 4])};
const taken = ahead([side, side], champions, new Set(["A"]), new Set(["A"]), noise);
const bannedNow = ahead([side, side], champions, new Set(["A"]), nobody, noise);
assert.equal(taken.open.get("A"), 0);
assert.equal(taken.theirs.get("A"), 0);
assert.equal(bannedNow.open.get("A"), 1);
assert.ok(bannedNow.theirs.get("A") > .5);
assert.ok(Math.abs(noise.reduce((a, b) => a + b, 0) / noise.length - .577) < .05);

// strong champions: three games, the last within 60 days, not gone
assert.deepEqual(strong(five[0], "2026-01-09", new Set(["A"])), [{c: "B", n: 3}]);
assert.deepEqual(strong(five[0], "2026-06-01", nobody), []);

console.log("ok board_logic");
