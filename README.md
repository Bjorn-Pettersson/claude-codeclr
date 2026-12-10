# claude-codeclr

A coding workflow for Claude Code built on GitHub issues, with one fresh session per issue (`/codeclr`).

A chat that builds issue after issue re-reads its whole history on every call, so each call costs more than the last. `/codeclr` builds one issue per session and hands off through the repo (branch, PR, issue comments), so every session starts small. `codeloop.py` runs the sessions one after another until a review gate, a finished milestone, a blocker or a failure.

## What is in it

| File | Purpose |
| --- | --- |
| `workflow.md` | The process: grill, issues, per-issue stages, review gates, milestone finish. |
| `skills/codeclr` | One session builds one issue and ends with a status line (`DONE #N`, `GATE #N`, `MILESTONE #N`, `ESCALATE #N`, `HANDOFF #N`, `BLOCKED #N`). |
| `skills/codereg` | Regular mode: this chat builds, a subagent reviews. |
| `skills/review-artifacts` | Builds `review/<issue>/` (images and `NOTES.md`) for a review gate. |
| `scripts/codeloop.py` | Runs `/codeclr` issue after issue. Picks the next ready issue, its model from the `model:` label, and re-runs a Sonnet `ESCALATE` on Opus. |
| `scripts/codeloop-stop-hook.py` | Stop hook that tells the loop a session ended with a status line. |
| `scripts/session-cost.py` | List-price cost of a session, written to `codeloop.csv`. |
| `hooks/code-mode.sh` | Optional. Records each Herdr terminal's mode for panels that show it. |

## Install

```
./install.sh
```

It copies the files into `~/.claude` and skips anything that already exists. Set `CLAUDE_HOME` to install elsewhere. It does not edit `settings.json` or any `CLAUDE.md`.

Needs `claude`, `gh` (logged in), `git`, `jq` and `python3`. The workflow also uses the `grilling`, `domain-modeling`, `prototype`, `tdd`, `code-review` and `pr` skills from the mattpocock-skills plugin.

Optional, for the mode record: add `~/.claude/hooks/code-mode.sh` as a `SessionStart` hook in `settings.json`.

## Use

1. Grill the design in `/codereg` (see `workflow.md`), write the issues with labels `model:sonnet` or `model:opus`, `Blocked by #N` lines and `review-gate` where you want to look.
2. Run `/codeclr` in a chat for one issue, then `/clear`. Or run `python3 ~/.claude/scripts/codeloop.py --max 5` from the repo in a terminal you can see.
   `--dry-run` shows the next issue and the command without running anything.
3. At a review gate the loop stops. Look at `review/<N>/`, then label the issue `approved` or `changes-requested`, or use the Approve and Request changes buttons of the `project-map` panel in [herdr-project-map](https://github.com/Bjorn-Pettersson/herdr-project-map).

## Read before an unattended run

- Sessions run with `--permission-mode dontAsk` and a fixed tool list (Bash, Read, Edit, Write, Glob, Grep, Agent, Skill, ToolSearch). Bash is allowed in full, apart from the deny list `codeloop.py` writes: force-pushes, pushes to main, `git reset --hard`, `git clean`, `rm -rf`, `sudo`, `gh repo delete`, `gh repo edit`, `gh release` and writes to `~/.claude`.
- The agent merges its own PRs after a subagent review. Use the loop on repos where that is acceptable.
- Cost figures in the skills come from one project. Run `session-cost.py` on your own sessions.
- To stop after the current issue, create `~/.claude/state/codeloop/<repo>.stop`.

## Licence

MIT.
