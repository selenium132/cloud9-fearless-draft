# Demo video script (target 2:40, hard limit under 3:00)

Screen: the live page `alert_view.html` served from the public build, plus a terminal for the test run. No Riot logos, art or music. Champion names appear as plain text only. A small footer states that the tool is unofficial and not endorsed by Riot Games.

| Time | Screen | Narration |
|---|---|---|
| 0:00-0:15 | Title card, then the alert page | "Coaches prepare Fearless Draft with spreadsheets. This tool tracks which champions are still available, role by role, as a series goes on." |
| 0:15-0:40 | Page with 0 games played: five roles, about 90 champions each | "Real role pools come from the public GRID data: 3,477 team-games, built by a script the user runs locally. No data is stored in the repository." |
| 0:40-1:10 | Move the games slider 0 to 2 | "In Fearless, a picked champion is locked for the rest of the series. After two games each role has lost champions." |
| 1:10-1:50 | Slider at game 3 to 5; roles at or below the threshold turn red with ALERT | "At Game 3, 4 and 5 the pool shrinks. A role at or below the threshold is flagged. Here Support is the first to run low." (Check on screen which role flags first; say what is shown.) |
| 1:50-2:10 | Ban priority list | "The ban list puts the scarcest roles first, so a coach sees which ban removes the last good options." |
| 2:10-2:25 | Lock rule selector: pick, then pick+ban | "The contest text does not say whether banned champions are locked, so the rule is a switch. The alert changes with it." |
| 2:25-2:40 | Terminal: `node web/test_draft.mjs` passes | "The state machine has tests. Setup steps and the JetBrains tools used are in the repository." |

Before recording: the JetBrains tool segment may be added only if WebStorm or Junie is actually used. Do not narrate tools that were not used.
