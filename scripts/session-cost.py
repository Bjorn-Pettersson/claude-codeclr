#!/usr/bin/env python3
"""List-price cost of Claude Code sessions, subagents included.
Usage: session-cost.py <session-id-prefix>..."""
import json, sys
from pathlib import Path

# $ per million tokens: input, output, cache read. Writes cost 1.25x input (5 min) or 2x (1 h).
PRICE = {"claude-opus-5-5": (4, 20, .20), "claude-sonnet-5-5": (2, 10, .10),
         "claude-haiku-5-5": (.10, .50, .01)}  # Haiku: under-100K-prompt rate, cache read assumed

def run(path):
    msgs = {}
    for line in path.open():
        e = json.loads(line)
        m = e.get("message") or {}
        if e.get("type") == "assistant" and m.get("usage") and m.get("model") != "<synthetic>":
            msgs[m["id"]] = m  # one API call spans several lines; keep the last
    cost, ctx, models, unknown = 0, 0, set(), set()
    for m in msgs.values():
        u, name = m["usage"], m["model"]
        if name not in PRICE:
            unknown.add(name); continue
        i, o, r = PRICE[name]
        cc = u.get("cache_creation") or {}
        w1 = cc.get("ephemeral_1h_input_tokens", 0)
        w = u.get("cache_creation_input_tokens", 0)
        rd, inp = u.get("cache_read_input_tokens", 0), u.get("input_tokens", 0)
        cost += (inp*i + u.get("output_tokens", 0)*o + rd*r + (w-w1)*i*1.25 + w1*i*2) / 1e6
        ctx += inp + rd + w
        models.add(name.replace("claude-", ""))
    if unknown:
        print("  WARNING, not priced:", ", ".join(unknown))
    return cost, len(msgs), ctx // max(len(msgs), 1), ",".join(sorted(models))

total = 0
for sid in sys.argv[1:]:
    hits = list((Path.home()/".claude/projects").glob(f"*/{sid}*.jsonl"))
    if len(hits) != 1:
        sys.exit(f"{sid}: {len(hits)} sessions match")
    print(f"== {hits[0].stem}")
    for p in [hits[0], *sorted(hits[0].with_suffix("").glob("subagents/**/*.jsonl"))]:
        cost, calls, ctx, models = run(p)
        meta = p.with_suffix(".meta.json")
        label = json.loads(meta.read_text()).get("description", "subagent") if meta.exists() else "lead"
        print(f"  ${cost:7.2f}  {calls:4} calls  {ctx//1000:4}k avg ctx  {models:20} {label}")
        total += cost
print(f"TOTAL ${total:.2f}")
