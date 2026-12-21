#!/bin/bash
# Polls GitHub for new commits and restarts the bot when the code changes.
# Run every few minutes by ~/Library/LaunchAgents/com.bcasey.terrybot-updater.plist.
# Writes to update.log; the bot's own output still goes to bot.log.

set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export GIT_TERMINAL_PROMPT=0   # never hang waiting for credentials

REPO="/Users/bcasey/Desktop/Projects/Terry Crews"
LOG="$REPO/update.log"
LABEL="com.bcasey.terrybot"
BRANCH="main"

cd "$REPO" || exit 1

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG"; }

if ! git fetch --quiet origin "$BRANCH" 2>>"$LOG"; then
    log "fetch failed (offline?) — will retry next run"
    exit 0
fi

LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse "origin/$BRANCH")
[ "$LOCAL" = "$REMOTE" ] && exit 0

log "new code: ${LOCAL:0:7} -> ${REMOTE:0:7}"

# This machine is a deploy target, not a workspace. Local edits to tracked files
# would make the pull conflict, so bail out loudly instead of clobbering them.
if ! git diff --quiet || ! git diff --cached --quiet; then
    log "ABORT: uncommitted local changes to tracked files. Run 'git stash' or 'git checkout .' in $REPO"
    exit 0
fi

if ! git merge --ff-only "origin/$BRANCH" >>"$LOG" 2>&1; then
    log "ABORT: local branch has diverged from origin/$BRANCH; not a fast-forward"
    exit 0
fi

# A bad push must not take the bot down: the running process already has the old
# code in memory, so skipping the restart leaves it alive and serving.
if ! "$REPO/.venv/bin/python" -m py_compile bot.py 2>>"$LOG"; then
    log "ABORT: bot.py failed to compile. Bot left running on the previous code."
    exit 0
fi

CHANGED=$(git diff --name-only "$LOCAL" "$REMOTE")

if echo "$CHANGED" | grep -q '^requirements.txt$'; then
    log "requirements.txt changed — installing"
    "$REPO/.venv/bin/python" -m pip install -q -r requirements.txt >>"$LOG" 2>&1 \
        || log "WARNING: pip install failed"
fi

# Docs-only pushes don't need the bot to bounce.
if ! echo "$CHANGED" | grep -qvE '^(README\.md|handoff\.md|\.gitignore)$'; then
    log "docs only ($(echo "$CHANGED" | tr '\n' ' ')) — no restart"
    exit 0
fi

log "restarting bot for: $(echo "$CHANGED" | tr '\n' ' ')"
if launchctl kickstart -k "gui/$(id -u)/$LABEL" >>"$LOG" 2>&1; then
    log "bot restarted on ${REMOTE:0:7}"
else
    log "ERROR: restart failed — check 'launchctl list | grep terrybot'"
fi
