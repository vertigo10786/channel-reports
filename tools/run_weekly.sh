#!/bin/bash
# Weekly report run on the owner's Mac: started by launchd (tools/com.channel-reports.weekly.plist).
# Runs the prompt in ROUTINE_PROMPT.md through `claude -p` with a hard cost cap and a short
# tool allowlist (the run reads YouTube titles, so it must not have a free shell).
# Output: ~/Library/Logs/channel-reports/<date>.json (result, usage, cost) and <date>.err.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="/opt/homebrew/bin:$HOME/.local/bin:/usr/bin:/bin"
LOG="$HOME/Library/Logs/channel-reports"
mkdir -p "$LOG"
STAMP=$(date +%F)

# Fast-forward to origin/main rather than `git pull`: pull merges whatever FETCH_HEAD holds, and a
# second fetch running at the same moment (07/12) left two heads there ("Cannot fast-forward to
# multiple branches"). One retry covers a network blip at wake-up.
update() { git checkout -q main && git fetch -q origin main && git merge -q --ff-only origin/main; }
update || { sleep 60; update; } || { echo "git checkout/fetch/merge failed" >> "$LOG/$STAMP.err"; exit 1; }
PROMPT=$(sed -n '/^---$/,$p' ROUTINE_PROMPT.md | tail -n +2)

claude -p "$PROMPT" \
  --model claude-sonnet-5-5 \
  --output-format json \
  --max-budget-usd "${MAX_BUDGET:-3}" \
  --no-session-persistence \
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" \
    "Bash(python3:*)" "Bash(date:*)" "Bash(ls:*)" \
    "Bash(git status:*)" "Bash(git checkout:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git push:*)" \
    "Bash(gh pr create:*)" \
  > "$LOG/$STAMP.json" 2> "$LOG/$STAMP.err"
