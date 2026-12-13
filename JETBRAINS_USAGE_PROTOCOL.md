# JetBrains tool use: protocol and evidence checklist (2026-12-11)

Purpose: the rules make "at least one JetBrains tool" a Stage One pass/fail item (Rules l.91, l.183) and the only thing the bonus prize judges (l.205). This file is the procedure for using the tools and recording only what happened. The steps below are the plan. What was actually run is in the last section of this file and in `JETBRAINS_INSPECTION_RESULTS.md`; the Yes/No status per tool is in `AI_SHOWCASE.md`.

## Session steps (one tool at a time)
1. Install a JetBrains IDE (WebStorm for `web/*.js`, PyCharm for `web/role_pools_build.py`). Trial or EAP access is enough for the AI Ultimate code (Rules l.85). Student licenses do not count for that code.
2. Open this repository folder as a project. Confirm `.idea/` appears. Check it contains no personal paths, account names or keys before committing (`.gitignore` exclusions for `workspace.xml` and `shelf/`).
3. Run `node web/test_draft.mjs` from the IDE's run configuration. Save a screenshot of the run window.
4. Junie task 1 (small, scoped): "Add tests for `lockRule: "pickban"` in `web/test_draft.mjs`." Paste the prompt verbatim, then the diff, then the test result, including any failure and the fix, into `AI_WORKFLOW_LOG.md`.
5. Junie or Air task 2: a different small task (for example a keyboard shortcut for Act in `alert_view.js`). Same record. Commit `.junie` / `.air` only if the tool created them.
6. Update the tool table in `AI_SHOWCASE.md`: a row changes to "Yes" only with the log entry as evidence.

## Per-session record template (copy into AI_WORKFLOW_LOG.md)
- Date/time (JST):
- Tool and version (from the IDE About box):
- Prompt (verbatim):
- What the tool changed (diff or commit id):
- Test or run result:
- Failure and fix (write "none" if none):
- Evidence file in repo:

## 3-minute video: what to show for the JetBrains requirement
- One shot of the IDE with the project open and one Junie run (a few seconds each), only if they happened. Do not show them otherwise.
- No third-party logos or music (Rules, video requirements). Champion names only as text labels.

## What the owner has to do
Starting a trial, entering the code and any account sign-in are account operations and are not done by the automated runs. Everything above after the sign-in can be run once the IDE is available.

## Record: what was actually run

### 2026-12-13, PyCharm headless inspection

- Date/time (JST): 2026-12-13, 15:22 to 15:26 (runs 0 to 3).
- Tool and version: PyCharm 2026.3.1, build PY-263.8311.194 (from `product-info.json` of the installed app; the About box was not opened because no IDE window was opened). No sign-in, no Junie, no Air, no AI feature of the IDE.
- Command, run on a clean copy of the tracked files plus `.idea/`:

      /Applications/PyCharm.app/Contents/bin/inspect.sh <project> <project>/.idea/inspectionProfiles/Fearless_Draft.xml <output> -v2

- Run 0: opening the folder without `.idea/` made the IDE write `.gitignore`, `modules.xml`, `cloud9_jetbrains_2027.iml`, `inspectionProfiles/profiles_settings.xml` and `workspace.xml`. The first four are committed (the profile settings file in the shared version); `workspace.xml` is ignored.
- Run 1: 112 results, 81 of them unresolved Python built-ins, because the interpreter had just been registered and was not indexed yet. Failure and fix: waited for the interpreter indexing to finish (the IDE stored the interpreter paths) and ran again. Run 1 was discarded.
- Run 2 (before any code change): 27 problems. Run 3 (after the changes): 6 problems, all false positives.
- What was changed because of the findings: labels on the 8 form controls of `web/alert_view.html`; a JSDoc type for `makeSyntheticSeries`; two unused variables removed; one explicit `process` import; Python import, parenthesis and shadowed-name cleanups; three wording fixes. Full table: `JETBRAINS_INSPECTION_RESULTS.md`.
- Test or run result after the changes: all six test files pass (`node` 23.11, `python3` 3.12 and 3.14); `node web/bench_fearless.mjs 100` prints the numbers in `web/BENCH.md`.
- Evidence files in the repo: `.idea/` (profile, project files, run configurations), `inspection_results/2026-12-13_before/`, `inspection_results/2026-12-13_after/`, `JETBRAINS_INSPECTION_RESULTS.md`.

Status of the session steps above:

| Step | Status |
|---|---|
| 1. Install an IDE | PyCharm was installed. WebStorm was not. |
| 2. Open the folder as a project; check `.idea/` | Done headless. `.idea/` was checked for personal paths, account names and keys; none. `workspace.xml` is ignored. |
| 3. Run `node web/test_draft.mjs` from the IDE's run configuration | Not done. The run configurations exist in `.idea/runConfigurations/` (written by hand, accepted by the IDE on open) but were not executed from the IDE. The tests were run from a terminal. |
| 4. Junie task 1 | Not done. |
| 5. Junie or Air task 2 | Not done. |
| 6. Update the tool table | Done: PyCharm is "Yes (headless inspection only)"; the others stay "No". |
