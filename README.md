# claude-codeclr

A way to build software with Claude Code where every GitHub issue gets its own fresh session. This way of working is set up for prototyping in a safe environment where deleting files or letting the agent mess up is ok. This is not meant to be used for production code, but may be excellent for prototyping, while not at the computer the whole time. This workflow is meant to test the limits of agentic coding and runs semi autonomously. It is inspired by Anthropics recommendation for software development processes with agents as well as creators like Matt Pocock. For a more thorough version limit the agents access to github commands and require more review. All testing is done with a fresh sub agent and generally with a smarter model (Opus5.5). This way of working is adapted for the Claude pro plan where tokens may be limited, it aims to manage context as well as possible by clearing it between github issues. From what I have seen later issues don't require substantially more tokens than early issues, which I part of what I observed last year when I first tried building with AI. I should caveat this by saying that I have not ran any huge project with this workflow yet.

Long Claude chats get expensive mainly due to inherent limitations of the attention matrix within the transformer architecture. Every call re-sends the whole history, so the twentieth issue in a chat costs far more than the first. Here each session builds one issue, leaves its notes in the repo, and ends. The next session starts clean and picks up from the branch, the PR and the issue comments. A small script runs the sessions back to back and stops when there is something for you to look at.

## What's in the repo

- `workflow.md` is the process: question the design, write issues, build each one test-first, review, merge, and stop at review gates.
- `skills/codeclr` builds one issue and ends with a status line such as `DONE #12` or `GATE #14`.
- `skills/codereg` is the normal mode, where one chat builds and a subagent reviews. Use it for planning and small tasks.
- `skills/review-artifacts` makes the screenshots and notes for a review gate in `review/<issue>/`.
- `scripts/codeloop.py` runs `/codeclr` on one issue after another.
- `scripts/session-cost.py` prints what a session cost at list prices.
- `labels.sh` creates the GitHub labels the workflow uses.

## Install

You need Claude Code, `git`, `python3`, and `gh` logged in to GitHub.

```
git clone https://github.com/Bjorn-Pettersson/claude-codeclr
cd claude-codeclr
./install.sh
claude plugin install mattpocock-skills@claude-plugins-official
```

`install.sh` copies the files into `~/.claude` and skips any file that already exists. It does not touch `settings.json` or your `CLAUDE.md`.

The plugin provides the `grilling`, `domain-modeling`, `prototype`, `tdd`, `code-review` and `pr` skills that the workflow calls.

Then run `labels.sh` once in each repo you build this way:

```
cd ~/code/my-project
~/path/to/claude-codeclr/labels.sh
```

## How to use it

1. Start Claude in the repo and run `/codereg`. Describe what you want. Claude asks questions one at a time until the design is settled, then writes it to `docs/design-docs/` and splits it into issues.
2. Run `/codeclr` to build the next ready issue. When it ends, run `/clear` and `/codeclr` again.
3. To let it run on its own, start the loop from the repo in a terminal you can see:
   ```
   python3 ~/.claude/scripts/codeloop.py --max 5
   ```
   Each issue opens as a normal Claude chat that you can watch and type into. `--dry-run` shows which issue would run next.
4. The loop stops at a review gate. Look at `review/<issue>/`, then put the label `approved` or `changes-requested` on the issue. If you want changes, say what in a comment on the issue. The [herdr-project-map](https://github.com/Bjorn-Pettersson/herdr-project-map) panel does this with two buttons.

The loop also stops at the end of a milestone, when no issue is ready to build, or when a session fails or hands off. To stop it after the current issue, create the file `~/.claude/state/codeloop/<repo name>.stop`.

## Before you leave it running

- Sessions run without permission prompts. They can use any shell command except those on a deny list: force-push, pushing to main, `git reset --hard`, `git clean`, `rm -rf`, `sudo`, deleting or editing the GitHub repo, releases, and writing to `~/.claude`. Read `DENY` at the top of `codeloop.py`.
- Claude merges its own PRs once a review subagent, which didn't write the code, has checked them. Only use the loop on repos where you accept that.
- Issues labelled `model:sonnet` run on Sonnet and the rest on Opus. If a Sonnet session gives up with `ESCALATE`, the loop runs the issue once more on Opus.
- Each session's cost goes to `~/.claude/scripts/codeloop.csv`.

Tested on Linux with Claude Code and the Opus 5.5 and Sonnet 5.5 models. Prices in `session-cost.py` cover only those models and Haiku 5.5.

## Licence

MIT.
