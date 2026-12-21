#!/bin/sh
# Rebuild the public demo from a local copy of the hackathon data: sh demo/build.sh <draft.sqlite>
cd "$(dirname "$0")/.." && python3 build_board.py "$1" demo/index.html --us 47351 --last 8 --next 54198 --credit 'Data: GRID esports data provided for the Cloud9 x JetBrains hackathon, shown as counts and draft records only. Not made or endorsed by Cloud9, JetBrains, GRID or Riot Games. <a href="https://github.com/selenium132/cloud9-fearless-draft">Code and method</a>.'
