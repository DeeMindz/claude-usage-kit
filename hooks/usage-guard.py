#!/usr/bin/env python3
"""UserPromptSubmit hook: when a session gets long and costly, make Claude save STATUS.md and warn the user.

Thresholds can be changed with environment variables:
  USAGE_KIT_WARN_TOKENS (default 150000)  context size where each message gets expensive
  USAGE_KIT_WARN_TURNS  (default 300)     number of replies in one session
"""
import json, os, sys, time

WARN_TOKENS = int(os.environ.get("USAGE_KIT_WARN_TOKENS", "150000"))
WARN_TURNS = int(os.environ.get("USAGE_KIT_WARN_TURNS", "300"))

try:
    data = json.load(sys.stdin)
    path = data.get("transcript_path")
    last_ctx, turns = 0, 0
    seen = set()
    with open(path, errors="ignore") as f:
        for line in f:
            try:
                d = json.loads(line)
            except Exception:
                continue
            m = d.get("message")
            if d.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage"):
                continue
            key = (m.get("id"), d.get("requestId"))
            if key in seen:
                continue
            seen.add(key)
            turns += 1
            u = m["usage"]
            last_ctx = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                        + u.get("cache_read_input_tokens", 0))

    # don't nag if STATUS.md was just updated (last 10 minutes)
    recent = False
    p = os.path.abspath(data.get("cwd") or os.getcwd())
    while p != os.path.dirname(p):
        s = os.path.join(p, "STATUS.md")
        if os.path.exists(s):
            recent = time.time() - os.path.getmtime(s) < 600
            break
        p = os.path.dirname(p)

    if (last_ctx >= WARN_TOKENS or turns >= WARN_TURNS) and not recent:
        print(f"USAGE WARNING: this session is long ({turns} replies, about {last_ctx // 1000}K tokens of context). "
              "Every new message re-reads all of it and drains the user's usage limit fast. "
              "FIRST, before anything else, update STATUS.md in the project root so it fully captures: what is being worked on, "
              "what is done, what is next, decisions and why, open problems, and traps to remember. "
              "THEN, at the start of your reply, briefly tell the user the handoff is saved and to run /compact or start a "
              "fresh session for the next task, unless they are about to finish.")
except Exception:
    pass
