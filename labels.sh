#!/usr/bin/env bash
# Creates the labels the workflow and codeloop.py use, in the repo of the current folder.
# Safe to run again: --force updates a label that exists.
set -e
l() { gh label create "$1" --color "$2" --description "$3" --force >/dev/null && echo "label $1"; }
l feature           1d76db "New behaviour"
l bug               d73a4a "Something broken"
l tech-debt         c5def5 "Cleanup to do later"
l review-gate       fbca04 "The build stops here for a human to look"
l prototype         d4c5f9 "Throwaway code that settles a design question"
l approved          2da44e "Review gate approved"
l changes-requested d93f0b "Review gate sent back with changes"
l model:sonnet      bfd4f2 "Clear task: Sonnet builds it"
l model:opus        5319e7 "Risky task: Opus builds it"
