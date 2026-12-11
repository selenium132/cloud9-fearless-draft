"""Search vs frequency baseline on seeded synthetic series. Run: python3 test_fearless_search.py [n_series]"""
from __future__ import annotations
import sys
import fearless_search as fs


def unit():
    us = {"a": 90, "b": 50, "c": 10}
    opp = {"a": 80, "b": 70, "c": 5}
    # lock rule: our pick and the opponent's pick are locked; bans are not
    pick, new = fs.play_game(opp, ["a", "b", "c"], "a")
    assert pick == "a" and new == {"a", "c"}, new  # opp favourite b is banned, opp takes c
    # a locked champion cannot be picked
    try:
        fs.play_game(opp, ["b", "c"], "a")
        raise AssertionError("locked pick accepted")
    except ValueError:
        pass
    # greedy never reuses a champion across games; the pool of 3 runs dry after game 2 (game 1 locks a and c)
    pool = ["a", "b", "c"]
    assert fs.run_role(us, opp, pool, [], 3) == [90, 50, 0]
    # pool smaller than the series: later games give 0, no crash
    assert fs.run_role({"a": 5}, {"a": 1}, ["a"], [], 5) == [5, 0, 0, 0, 0]
    assert fs.run_role({}, {}, [], [], 3) == [0, 0, 0]
    # a planned champion that is locked falls back to the best available
    assert fs.run_role(us, opp, pool, ["a", "a", "a"], 3) == [90, 50, 0]
    # search plan covers the baseline and is deterministic
    s = fs.make_series(7)
    assert fs.make_series(7) == s and fs.plan_search(s) == fs.plan_search(s)
    assert fs.plan_search(s)[1] >= fs.objective(fs.plan_baseline(s))
    # small pool (4 per role, 5 games)
    t = fs.make_series(3, pool_size=4)
    assert fs.plan_search(t)[1] >= fs.objective(fs.plan_baseline(t))


def compare(n=200, seed0=20261211):
    wins = ties = 0
    mins_b = mins_s = sum_b = sum_s = 0
    for i in range(n):
        s = fs.make_series(seed0 + i)
        b = fs.objective(fs.plan_baseline(s))
        _, o = fs.plan_search(s)
        assert o >= b, (i, b, o)
        wins += o > b
        ties += o == b
        mins_b += b[0]; mins_s += o[0]; sum_b += b[1]; sum_s += o[1]
    print(f"series={n} seed0={seed0} search>baseline={wins} equal={ties} worse=0")
    print(f"mean min-game comfort total: baseline {mins_b / n:.2f}  search {mins_s / n:.2f}")
    print(f"mean series comfort sum:     baseline {sum_b / n:.2f}  search {sum_s / n:.2f}")


if __name__ == "__main__":
    unit()
    print("unit ok")
    compare(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
