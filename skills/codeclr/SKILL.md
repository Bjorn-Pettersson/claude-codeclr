---
name: codeclr
description: Clear-per-issue coding mode. Each session builds one issue (or one session group), hands off through the repo, and ends, so the next issue starts with a small context. Run it in a chat, or let ~/.claude/scripts/codeloop.py run issue after issue.
disable-model-invocation: true
---

!`~/.claude/hooks/code-mode.sh set codeclr`

Read `~/.claude/workflow.md` and the current repo's CLAUDE.md. Follow them, with the rules below. Any `/codereg` rules from earlier in this session no longer apply. Confirm the mode in one line, then start.

## Why
A chat that builds issue after issue re-reads its whole history on every call, so each call gets more expensive. In one 40-issue build that history was 56% of the cost, at 325k tokens per call. A fresh session per issue starts near 30k tokens. Rebuilding that context costs about $0.50 per session and saves several dollars per issue. These numbers come from one project: measure your own with `session-cost.py`.

## Start of a session
1. **Which issue.** The argument, if given (`/codeclr 13`). Otherwise the next one: the lowest open milestone, open issues whose `Blocked by #N` issues are all closed and that don't say `Needs human:`, lowest number first. Skip a `review-gate` issue whose PR is merged: it waits for the human's verdict.
2. **Handoff check.** Run `git status --short`, `git branch --no-merged main` and `gh pr list --state open`, and read the issue's comments. If there is a branch `<N>-*`, an open PR, or a `Handoff` comment for this issue, continue from there. If there is unfinished work for a different issue, stop and report it.
3. **Session group.** If open issues say `Same session as #N` for this one, do them in this session after it, in number order.
4. **Read only what the issue needs.** The issue, its plan comment, the design doc sections it names, and the files it touches. Use the `Explore` subagent for wide searches instead of reading many files.

## Model
- An issue carries `model:sonnet` or `model:opus`. The person writing issues labels them:
  - `model:sonnet`: clear done criteria, a check that can fail, and a pattern to follow in existing code.
  - `model:opus`: the milestone's riskiest issue, architecture or data model changes, simulation, networking or concurrency, a bug nobody has reproduced, or any doubt.
  - No label: treat it as `model:opus` and add the label.
- In a chat, if the label says Opus and this session runs Sonnet, tell the user to run `/model` and stop.
- **Escalate** from Sonnet when the same check still fails after 2 fix attempts, the work turns out to meet the Opus line, or a real bug survives one round of review fixes. Push the branch, write a `Handoff` comment (what was tried, the failing output, trimmed), relabel to `model:opus`, and end with `ESCALATE #N`.
- Code review is always a fresh Opus subagent (`model: "opus"`). Docs-only review may use Sonnet.

## Keep the context small
- Pipe long output through `tail`, `grep` or `head`. Never paste a whole log or test run.
- Read file ranges (`offset`/`limit`, `sed -n`) once you know where the code is.
- Open only the screenshots that check this issue.
- Reviewers report in at most 400 words.
- If the session grows past about 150k tokens or 100 calls before the issue is done, push the branch, write a `Handoff` comment, and end with `HANDOFF #N`.
- Perf runs, profiles and log analysis go in a subagent that returns a summary of at most 300 words. Their raw output never enters this session.
- Wait for a background run's end, not its progress: one wake-up when it exits, no polling loops.
- Feedback that is outside this issue becomes a new issue (`gh issue create`), not work in this session.

## End of a session
- Finish the issue as the workflow says: PR, review, fixes, merge. A review gate also gets its artifact.
- If main moved on, merge main into the branch (`git merge origin/main`). Never force-push: the PR is squash-merged anyway.
- **Notes for later sessions.** Put what you learned where the next reader will look, and only if it is new:
  - A gotcha every session needs: the repo's CLAUDE.md, under known mistakes.
  - A settled choice: an ADR.
  - Something one later issue must know: a comment on that issue starting `Note from #N:`. Sessions read their issue's comments first.
  - Decisions you made on your own: the PR body.
  - A problem nobody has fixed: a new issue.
- **Last issue of a milestone.** If this merge leaves the milestone with no open issues, and this was not a review gate, finish the milestone as step 5 of the workflow says, on a branch with a PR, review and merge. Then end with `MILESTONE #N <milestone title>` instead of `DONE`.
- Don't take the next issue. End with one line per issue, as the last line of the reply:
  - `DONE #N <PR url>`: merged.
  - `MILESTONE #N <title>`: merged, and the milestone is finished. The run stops so the user can read the summary.
  - `GATE #N`: a review gate merged and its artifact is ready. The run stops for the user's verdict.
  - `ESCALATE #N`, `HANDOFF #N`, `BLOCKED #N <reason>`: not finished; the comment on the issue says why.
- In a chat, then tell the user: "Run `/clear`, then `/codeclr`." To run several issues unattended, use `python3 ~/.claude/scripts/codeloop.py --max N` from the repo, in a terminal you can see.
