# Inspection before and after

Same command and profile both times (PyCharm 2026.3.1 headless `inspect.sh`, `.idea/inspectionProfiles/Fearless_Draft.xml`), clean copy of the tracked files. Counts are unique (file, line, text) findings in brief/ without `backtest_1217.py`.

| | Findings | Raw output |
|---|---|---|
| Before | 20 | `2026-12-17_brief/` |
| After | 5 | `2026-12-17_brief_after/` |

Fixed in `coach_brief.py`, `coach_brief_all.py`, `make_demo_data.py`: 9 shadowed names, 1 redundant parentheses, 2 float/int type warnings, 1 possibly missing value, 2 unchecked regex matches.
Left: 2 duplicated-code notes, 1 docstring wording note, 1 format-spec warning (IDE type guess), 1 type warning in `extract_draft.py`.
`2026-12-17_brief_after/` also lists `backtest_1217.py` (12 findings), not fixed so the run script stays as it was.
Tests after the change: `test_brief` ok, `test_coach_brief` ok, `test_demo` ok (Python 3.9). Old files kept as `*_v1_1216.py.txt` in `brief/`.
