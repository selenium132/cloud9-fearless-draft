# The look at the next game in PyCharm, 22 December

PyCharm 2026.3.2 on Linux, driven by an AI agent through the IDE's window. `plans.py`, `ahead()` and their tests were written outside the IDE, on a machine with Python 3.12.

1. `test_board.py` in the IDE's pytest runner: the run stopped before the first test. ![](01_tests_fail.png)
2. The project interpreter here is Python 3.10. The editor marked two lines of `plans.py`: an unpacked tuple inside square brackets needs 3.11. The README promises 3.9. ![](02_marked_lines.png)
3. Both lines were changed with the editor's Replace, and the same run passed: 13 tests. ![](03_tests_pass.png)
4. "Replay drafts in order (draft.sqlite)" gave the numbers in the README. ![](04_replay.png)

Eight warnings and three weak warnings in `plans.py` were left; they were not looked into one by one.
