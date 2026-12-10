# JetBrains tool use: protocol and evidence checklist (2026-12-11)

Purpose: the rules make "at least one JetBrains tool" a Stage One pass/fail item (Rules l.91, l.183) and the only thing the bonus prize judges (l.205). This file is the procedure for using the tools and recording only what happened. It is a plan, not a record. Status of actual use stays in `AI_SHOWCASE.md` (currently: none used).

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
