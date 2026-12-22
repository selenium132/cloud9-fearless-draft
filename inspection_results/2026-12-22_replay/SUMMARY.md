# The draft replay in PyCharm, 22 December

PyCharm 2026.3.2 on Linux, driven by an AI agent through the IDE's window. The code was written outside the IDE.

- Run configuration "Replay drafts in order (draft.sqlite)": the numbers in the README (commit 7b7cffe). ![](01_replay.png)
- `test_board.py` with the IDE's pytest runner: 11 passed. One of them rewrites the later games and checks that the names shown stay the same. ![](02_tests.png)

Without the hackathon data, "Replay drafts in order (made-up teams)" runs the same check on invented teams.
