#!/usr/bin/env python3
"""See where your Claude Code usage went. Reads only your local session logs; sends nothing anywhere.

  python3 scripts/analyze_usage.py            last 7 days
  python3 scripts/analyze_usage.py --days 3

"Weighted tokens" counts re-reading old context as cheap (x0.1), writing context as x2 and
output as x5, which is closer to what actually drains a limit than raw token counts.
"""
import argparse, collections, datetime, glob, json, os
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--days", type=float, default=7)
ap.add_argument("--top", type=int, default=8)
a = ap.parse_args()

cfg = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
root = cfg / "projects"
since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)

seen = set()
proj, sess = collections.Counter(), collections.Counter()
turns, ctxmax = collections.Counter(), collections.Counter()
comp, day, kind = collections.Counter(), collections.Counter(), collections.Counter()

for f in glob.glob(str(root / "**" / "*.jsonl"), recursive=True):
    rel = Path(f).relative_to(root).parts
    p, sid = rel[0], Path(rel[1]).stem[:8]
    is_sub = len(rel) > 2
    for line in open(f, errors="ignore"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        m = d.get("message")
        if d.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage"):
            continue
        try:
            t = datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
        except Exception:
            continue
        if t < since:
            continue
        k = (m.get("id"), d.get("requestId"))
        if k in seen:
            continue
        seen.add(k)
        u = m["usage"]
        i, cw = u.get("input_tokens", 0), u.get("cache_creation_input_tokens", 0)
        cr, o = u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0)
        e = i + 2 * cw + 0.1 * cr + 5 * o
        proj[p] += e
        sess[(p, sid)] += e
        turns[(p, sid)] += 1
        ctxmax[(p, sid)] = max(ctxmax[(p, sid)], i + cw + cr)
        day[t.astimezone().strftime("%Y-%m-%d")] += e
        kind["subagents" if is_sub else "main sessions"] += e
        comp["re-reading old context"] += 0.1 * cr
        comp["writing context"] += 2 * cw + i
        comp["Claude's output"] += 5 * o

tot = sum(proj.values()) or 1
M = lambda v: f"{v / 1e6:6.1f}M"
print(f"\nWeighted usage, last {a.days:g} days: {tot / 1e6:.1f}M\n")
print("What it was spent on")
for k, v in comp.most_common():
    print(f"  {k:26s}{M(v)}  {100 * v / tot:4.0f}%")
print("\nBy project")
for k, v in proj.most_common():
    print(f"  {k[-40:]:40s}{M(v)}  {100 * v / tot:4.0f}%")
print("\nBiggest sessions (long sessions are the usual culprit)")
for (p, s), v in sess.most_common(a.top):
    flag = "  <- very long, start fresh more often" if turns[(p, s)] > 300 or ctxmax[(p, s)] > 200000 else ""
    print(f"  {p[-26:]:26s} {s}  {M(v)}  {turns[(p, s)]:5d} replies  {ctxmax[(p, s)] // 1000:4d}K context{flag}")
print("\nBy day")
for k, v in sorted(day.items()):
    print(f"  {k}  {M(v)}  " + "#" * int(40 * v / max(day.values())))
print(f"\nSubagents: {100 * kind['subagents'] / tot:.0f}% of usage")
