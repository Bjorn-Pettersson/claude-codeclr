#!/usr/bin/env bash
# Records which coding mode (/codereg, /codeclr) each Herdr terminal's Claude session runs, for panels that show it. One file per terminal: ~/.claude/state/code-mode/<HC_TERMINAL_ID>.json
#   code-mode.sh set <mode>   called by each mode skill when it starts
#   code-mode.sh              SessionStart hook: a new or cleared session starts in the default mode
DIR="$HOME/.claude/state/code-mode"
[ -n "$HC_TERMINAL_ID" ] || { [ "$1" = set ] && echo "Code mode: $2"; exit 0; }
FILE="$DIR/$HC_TERMINAL_ID.json"
mkdir -p "$DIR"
if [ "$1" = set ]; then
  jq -n --arg mode "$2" --arg cwd "$PWD" --argjson since "$(date +%s)" '{mode:$mode, cwd:$cwd, since:$since}' > "$FILE.tmp" && mv "$FILE.tmp" "$FILE"
  echo "Code mode: $2"
  exit 0
fi
source=$(jq -r '.source // empty' 2>/dev/null)
case "$source" in startup|clear) rm -f "$FILE" ;; esac
exit 0
