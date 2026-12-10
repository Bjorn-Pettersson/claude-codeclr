# Coding workflow

This is the process the `/codeclr` and `/codereg` skills follow. GitHub issues structure the work, a fresh session builds each issue, and a human looks at the result at review gates. Install it as `~/.claude/workflow.md`. A repo's own CLAUDE.md overrides it.

Alignment uses the `grilling`, `domain-modeling`, `prototype`, `tdd`, `code-review` and `pr` skills from the mattpocock-skills plugin. The rest is Claude Code's explore, plan, code, verify, commit and review stages, per issue.

## How we split the work
- The human states intent and answers the grilling. The agent runs the rest of the process, including merging.
- All the questions happen in the grilling. After the design is approved, ask as little as possible.
- The repo and its GitHub issues are the record. Decisions, plans and conventions go into the repo's docs or issues, not only into chat, so a fresh session can pick up the work.
- When the agent gets something wrong, ask what the repo was missing: a doc, a test, a lint rule or a script. Add it, then retry.

## Repo layout
The repo's CLAUDE.md is a map of at most about 100 lines. It holds the build, test and lint commands with an example of healthy output, the key conventions, known mistakes, and pointers into `docs/`.

```
GLOSSARY.md               domain terms, no implementation detail
review/<issue>/           review gate artifacts: images and NOTES.md (review-artifacts skill)
docs/
  ARCHITECTURE.md         the modules, what depends on what, the boundaries
  adr/                    one file per decision
  design-docs/<slug>.md   one design per feature, with status: draft, approved or built
  diagrams/<name>.mmd     overview diagrams in Mermaid
```

Plans, progress and tech debt live in GitHub issues, not in files. Create each doc when there is something to write in it.

## Scale the process to the task
- Trivial (a typo, a copy change, a one-line fix): do it on a branch, verify, PR, merge.
- Small (one file or one clear behaviour): one issue, then the per-issue stages below.
- Non-trivial (a new feature, several files, a schema or architecture change): the full flow below.

## Build modes
Both modes use the flow below. They differ in how sessions are split.
- **Regular (default, `/codereg`).** This chat builds each issue itself. Use it for grilling, planning, trivial and small tasks, and when the human wants to watch. Subagents do the review, the review gate artifact and side research with long output. After the design doc and issues exist, and after each milestone closes, tell the human to run `/clear`.
- **Clear per issue (`/codeclr`).** One fresh session per issue, handing off through the repo. The default for building a milestone. `~/.claude/scripts/codeloop.py` runs it unattended.
- When the human reports problems from testing, file each one as an issue in a short session, then build each in a fresh `/codeclr` session. Never fix a string of reports in one long chat.

## Full flow
### 1. Grill
Run the `grilling` and `domain-modeling` skills together. Ask one question at a time, each with a recommended answer, until the problem, scope, constraints and done criteria are concrete. Write ADRs and glossary terms as they are settled.

End the grilling with three questions, each with a recommendation:
- **Expensive decisions.** Which choices get costly once code depends on them, and can't be judged from text (look and feel, art style, core interaction, data model, simulation model)? Each becomes a vision prototype.
- **Review gates.** Where does the build stop for the human to look, and what does each gate show (screenshots, an asset sheet, a plot)? About one per milestone, on its riskiest visible slice.
- **Diagrams.** Which overviews the project keeps: `architecture` always, plus one or two that fit (game systems, UX flow, API map, data pipeline).

Write `docs/design-docs/<slug>.md` with a section for each answer.

### 1b. Vision prototypes
Only when the grilling named expensive decisions. Make milestone `M0 Vision` with one issue per decision, labelled `review-gate` and `prototype`. Build each with the `prototype` skill as throwaway code, then its review artifact. After the human's verdicts, add "What the prototypes taught" to the design doc, write ADRs for what they settled, and wait for approval of the design.

### 2. Issues
- Split the approved design into GitHub issues with `gh issue create`. Each issue is one vertical slice that works end to end, with its done criteria and the check that proves it.
- Group them in a milestone per build phase. Labels: `feature`, `bug`, `tech-debt`, and `review-gate` for the gates the design names.
- A gate issue's body has a line `**Review artifact:** <what the human will see>`.
- Label each issue `model:sonnet` (clear done criteria, a failing check, a pattern to follow) or `model:opus` (the riskiest issue, architecture, data model, simulation, networking, an unreproduced bug, or any doubt).
- One issue is one session by default. When a small issue needs what an earlier one learned and touches the same files, add `Same session as #N` so both run in one session. Keep a group to 2 or 3 small issues.
- An issue that needs the human (a real device, an account, a judgment call) says `Needs human:` and why. The loop skips it.
- Order them so each one builds on merged work. An issue that needs another unmerged one says `Blocked by #N`.
- Later milestones may stay empty until the one before closes. Their description says what they deliver.
- Show the list in a few lines and start. Don't wait for approval unless an issue changes something the design settled.

### 3. Per issue
Work on a branch named `<issue-number>-<slug>`, one issue at a time. In `/codeclr` mode a session builds one issue (or one session group), hands off through the repo and ends.
1. **Explore.** Read the relevant code and docs. Write nothing yet.
2. **Plan.** Post a short plan as an issue comment: the files it touches, the tests, the check.
3. **Code test-first.** Use the `tdd` skill in vertical slices: one failing test, the least code that passes it, then the next. Commit as you go.
4. **Verify.** Run every check and show the output. UI work gets a screenshot compared with the design.
5. **Commit and PR.** Push the branch and open a PR with the `pr` skill. The body says `Closes #N` and lists decisions made on your own.

When a choice comes up, follow the design doc, the ADRs and the existing code. If they don't settle it, pick the option that is easiest to undo, note it in the PR, and keep going. New problems found along the way become new issues, not scope creep.

### 4. Review and merge
- A reviewer with a fresh context reviews the PR diff: a subagent that did not write the code, or `/code-review`. Tell it to skip style. Use the stronger model for code, including code a weaker builder wrote, and the cheaper one for a docs-only diff.
- Fix what it finds, re-run the checks, then merge with `gh pr merge --squash --delete-branch`.
- Then take the next issue, unless it was a review gate.

### Review gates
After a gate issue merges, produce its artifact with the `review-artifacts` skill: images and a NOTES.md in `review/<N>/`. Then stop and wait for the human's verdict. It arrives in your prompt (typed by the Herdr project-map panel, if used) and as the label `approved` or `changes-requested` on the issue.
- **Approved:** take the next issue.
- **Changes requested:** small changes go on a new branch for the same issue; regenerate `review/<N>/` and stop again. After two rounds, or when the change touches the design, update the design doc, turn the rest into issues, and re-plan the milestone.

### 5. Finish a milestone
Update `ARCHITECTURE.md`, `docs/diagrams/*.mmd` and the repo's CLAUDE.md if the work changed what they say. Diagrams are Mermaid flowcharts (`flowchart TD`, nodes, labelled edges, subgraphs; first line `%% <Title>`), one file per diagram. Keep each file under 3 KB (about 25 nodes) and edit only the lines that changed. If the next milestone is empty, write its issues now. Close the milestone. Tell the human what was built, what to try, and the decisions you made on your own.

Stop and ask only when:
- a review gate's artifact is ready,
- the next step would break something the design doc or an ADR settled,
- it needs a secret, an account, a payment or an install outside the repo,
- it can't be undone: deploying, deleting data, rewriting git history, force-pushing.

## Verification (required before saying "done")
- Every task needs a check that can fail: tests, a build, the linter, or a screenshot compared with the mock.
- Show the check's output. Don't claim success without it.
- Bug fixes: first write a failing test that reproduces the bug and confirm it fails for the expected reason. Then fix the code. Don't change that test to make the fix pass.
- UI work: implement, screenshot, compare with the mock, adjust. Expect 2 or 3 rounds.
- Wrap checks in single commands that exit non-zero on failure (`npm test`, `make test`).
- Rules that must always hold go into a linter rule, a test, a hook or CI, not only into prose.

## GitHub
- Each repo gets a private GitHub remote (`gh repo create <name> --private --source=. --remote=origin`).
- Every change goes through a branch and a PR, then the agent merges it after review. Never commit straight to main.

## Repo hygiene
- If you make the same mistake twice in a repo, add the correction to that repo's CLAUDE.md.
- Run parallel tasks in separate git worktrees. Tasks that touch the same files run one after another.

## Safety
- No deploying to production without the human's explicit go-ahead.
- Keep secrets and credentials out of diffs, logs and commits.
- Your own review doesn't prove the code correct. In the milestone summary, point out what the human should try or check.
