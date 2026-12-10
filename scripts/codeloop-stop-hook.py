#!/usr/bin/env python3
"""Stop hook for codeloop's visible sessions. When the agent's last message ends with a status line
(DONE #N, GATE #N, ...), write it to $CODELOOP_STATUS so codeloop.py can close the session."""
import json, os, re, sys

STATUS = re.compile(r"^(DONE|MILESTONE|GATE|ESCALATE|HANDOFF|BLOCKED) #(\d+)", re.M)
out = os.environ.get("CODELOOP_STATUS")
if not out:
    sys.exit(0)
data = json.load(sys.stdin)
text = data.get("last_assistant_message") or ""
if not text and data.get("transcript_path"):
    for line in open(data["transcript_path"]):
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("type") == "assistant":
            c = e.get("message", {}).get("content")
            parts = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"] if isinstance(c, list) else [c or ""]
            if any(parts):
                text = "\n".join(parts)
if STATUS.search(text):
    with open(out, "w") as f:
        f.write(text)
