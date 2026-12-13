# PyCharm inspection results (2026-12-13)

What this file is: the summary of one headless run of PyCharm's code inspector over this repository, what it reported, and what was changed because of it. The raw IDE output is in `inspection_results/`. The shared IDE settings are in `.idea/`.

## Tool and command

- PyCharm 2026.3.1, build PY-263.8311.194 (`product-info.json` of the installed app). No account sign-in was done and no AI feature of the IDE was used.
- Command (macOS, one run at a time, no IDE window opens):

      /Applications/PyCharm.app/Contents/bin/inspect.sh <project> <project>/.idea/inspectionProfiles/Fearless_Draft.xml <output> -v2

  Syntax from JetBrains' "Command-line code inspector" page. The command does not work while another PyCharm instance is running; none was.
- `<project>` was a clean copy of the tracked files plus `.idea/`, so private notes that are git-ignored were not scanned.
- Interpreter: Python 3.14.7 registered in the IDE under the name "Python 3.14" (user-level IDE setting, not committed). `.idea/misc.xml` refers to it by name only.
- Profile: `.idea/inspectionProfiles/Fearless_Draft.xml`. It turns on Python, JavaScript and HTML correctness checks and a few style checks, turns off the jQuery check (the pages use no jQuery; `$` is a local `getElementById` helper), and leaves every other inspection at the IDE default (this includes the Grazie grammar and style checks for Markdown and comments).

## Runs

| Run | Time (JST) | What | Result |
|---|---|---|---|
| 0 | 15:22 | First open of the folder without `.idea/` | The IDE wrote `.gitignore`, `modules.xml`, `cloud9_jetbrains_2027.iml` and `inspectionProfiles/profiles_settings.xml` (the last one is overwritten by the shared version). It also writes `workspace.xml`, which is git-ignored. |
| 1 | 15:23 | First inspection with the profile | 112 results, 81 of them "Unresolved reference 'len'/'open'/..." on Python built-ins. The interpreter had only just been registered and the IDE had not finished indexing it. Discarded. |
| 2 | 15:24 | Baseline (before any code change) | 27 problems. Raw: `inspection_results/2026-12-13_before/` |
| 3 | 15:25, rerun 15:28 | After the changes below, and again on the final tree with these documents | 6 problems, all judged false positives. The rerun on the final tree first showed a seventh (a wording flag on new text in `AI_WORKFLOW_LOG.md`); it was reworded and the run repeated. Raw output of the last run: `inspection_results/2026-12-13_after/` |

Counts are unique problems (file, line, offset, text). The raw XML lists some of them twice.

## Baseline findings (run 2) and what was done

| Inspection | Count | Where | Decision |
|---|---|---|---|
| HtmlFormInputWithoutLabel | 6 | `web/alert_view.html` lines 7, 8, 19 | Real (accessibility). The number inputs and selects had no associated label. All 8 controls of the page now sit inside a `<label>`; ids are unchanged. |
| JSCheckFunctionSignatures | 1 | `web/alert_view.js:65` | Real (contract). `makeSyntheticSeries` accepts a number or a `{role: size}` object for `poolSize`, but the default `8` made the IDE infer "number". Added a JSDoc type; no behavior change. |
| JSUnusedLocalSymbols | 2 | `web/test_draft.mjs:8`, `web/bench_fearless.mjs:27` | Real (dead code). Removed `let n` and `const sides`. |
| JSUnresolvedReference | 3 | `web/bench_fearless.mjs:8` (`process`) | Added `import process from "node:process"`. No behavior change. |
| PyPep8Inspection (E401) | 2 | `role_pools_build.py:5`, `test_fearless_rank.py:4` | Style. One import per line. |
| PyRedundantParentheses | 1 | `fearless_search.py:90` | Style. `return min(totals), sum(totals)`. |
| PyShadowingNames | 3 | `test_fearless_rank.py:13,16,24` | Style. Renamed the `__main__` loop variables (`m` to `metrics`, `v` to `stats`). |
| GrazieStyle | 3 | `README.md:3`, `web/BENCH.md:38`, `web/fearless_search.py:12` | Style. Split a 45-word sentence; "favours" to "favors"; "maximised" to "maximized". |
| GrazieInspection | 2 | `web/BENCH.md:3`, `AI_SHOWCASE.md:16` | False positive. "series i uses seed+i" is a loop index; "Mid 93" is a role name and a count. Not changed. |
| JSUnresolvedReference | 3 | `bench_fearless.mjs:81` (`res.tool`), `alert_view.js:31` (`.rolePools`), `alert_view.js:54` (`.join`) | False positive. `res` is filled with `res[mode]`, `rolePools` is a key of parsed JSON, and `.join` follows a `.map` whose type the IDE does not infer. The code runs and is covered by tests. Not changed. |
| PyUnresolvedReferences | 1 | `fearless_rank.py:37` | False positive. Type inference on `max(...values(), default=0)` with a unary minus; the code runs and `test_fearless_rank.py` passes. Not changed. |

Totals: 27 reported, 21 changed, 6 left as false positives. The inspector found no wrong output or logic error. The real defects were the missing labels, the undocumented parameter type and two unused variables.

## Checks after the changes

- `node web/test_draft.mjs`, `test_tendency.mjs`, `test_panel.mjs`, `test_fearless_search_parity.mjs`: pass (Node 23.11).
- `python3 web/test_fearless_rank.py`, `python3 web/test_fearless_search.py`: pass under Python 3.12 and 3.14. The search test still prints search above baseline in 200 of 200 series (mean minimum-game comfort 104.12 vs 296.44).
- `node web/bench_fearless.mjs 100`: same numbers as `web/BENCH.md` (4954 vs 0 locked first choices; overlap 457 vs 881; 248 exhausted-role picks in both).

## Limits

- The runs were headless. No IDE window was opened, no screenshot was taken, and Junie and Air were not used.
- The run configurations in `.idea/runConfigurations/` were written by hand in the IDE's file format. The IDE opened the project with them and did not rewrite or reject them, but they were not executed from the IDE.
- The JavaScript checks ran inside PyCharm's bundled JavaScript plugin. WebStorm was not used.
- The Node.js core library was not configured in the IDE, which is why `process` was reported before the explicit import.
