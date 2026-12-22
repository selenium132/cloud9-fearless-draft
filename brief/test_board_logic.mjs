// The board's functions on their own, with made-up players. Run: node test_board_logic.mjs
import assert from "node:assert/strict";
import {board, chance, firstBans, goneGames, seats, toTake} from "./board_logic.js";

const player = (role, own) => ({role, name: "P" + role, games: 9, own});
const five = [player(0, {A: [5, 6, "2026-01-01"], B: [1, 3, "2026-01-01"]}), player(1, {C: [4, 3, "2026-01-01"]})];
const meta = [{A: .5, B: .5}, {C: 1}];

// games on champions that are now closed
assert.equal(goneGames(five[0], new Set(["A"])), 6);
assert.equal(goneGames(five[0], new Set(["A", "B"])), 9);
assert.equal(goneGames(five[0], new Set(["C"])), 0);

// a closed champion leaves the board and the player's shares move to what is left
const open = board(five, meta, 20, new Set(["A"]));
assert.deepEqual(open.map(x => x.c), ["B", "C"]);
assert.ok(Math.abs(open.reduce((n, x) => n + x.s, 0) - 2) < 1e-9);

// a player who has picked is not offered again
assert.deepEqual([...seats(five, meta, 20, ["C"])], [1]);
assert.equal(toTake(["C"], five, "2026-01-09", new Set([1])), null);
assert.equal(toTake(["C"], five, "2026-01-09").name, "P1");

// a shown chance is read from the table, from (0, 0) to a flat end
assert.ok(Math.abs(chance([[.2, .4]], .1) - .2) < 1e-12);
assert.equal(chance([[.2, .4]], .9), .4);
assert.equal(chance([], .3), .3);

// the team's own bans and what all teams ban are mixed; closed champions leave
assert.deepEqual(firstBans({games: 2, bans: {A: 2}}, {B: .9, C: .1}, 10, new Set(["C"])).map(x => [x.c, x.n]), [["B", 0], ["A", 2]]);

console.log("ok board_logic");
