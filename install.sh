#!/usr/bin/env bash
# Copies the workflow, skills and scripts into ~/.claude. Never overwrites: an existing
# file is left alone and listed. It does not edit settings.json or any CLAUDE.md.
set -u
here=$(cd "$(dirname "$0")" && pwd)
dest="${CLAUDE_HOME:-$HOME/.claude}"
skipped=()
copy() {  # copy <from> <to>
  if [ -e "$2" ]; then skipped+=("$2"); return; fi
  mkdir -p "$(dirname "$2")" && cp -p "$1" "$2" && echo "installed $2"
}
copy "$here/workflow.md" "$dest/workflow.md"
for s in codeclr codereg review-artifacts; do copy "$here/skills/$s/SKILL.md" "$dest/skills/$s/SKILL.md"; done
for f in codeloop.py codeloop-stop-hook.py session-cost.py; do copy "$here/scripts/$f" "$dest/scripts/$f"; done
chmod +x "$dest/scripts/codeloop.py" 2>/dev/null
[ ${#skipped[@]} -gt 0 ] && { echo "left alone (already there):"; printf '  %s\n' "${skipped[@]}"; }
echo "Next: claude plugin install mattpocock-skills@claude-plugins-official"
echo "Then, in each repo: bash $here/labels.sh"
