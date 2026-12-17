#!/usr/bin/env python3
"""SessionStart hook: show the project's STATUS.md to Claude; create a blank one in new git projects."""
import json, os, sys

STUB = """# STATUS

(Rolling memory for this project. Claude updates this after every finished task. Keep under ~60 lines.)

## Now
- (nothing recorded yet)

## Done recently

## Next

## Decisions (and why)

## Open problems

## Don't forget
"""

try:
    data = json.load(sys.stdin)
except Exception:
    data = {}
cwd = data.get("cwd") or os.getcwd()
home = os.path.expanduser("~")
cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")

# project root = nearest parent with .git (never the home folder itself)
root = None
p = os.path.abspath(cwd)
while p and p != home and p != os.path.dirname(p):
    if os.path.isdir(os.path.join(p, ".git")):
        root = p
        break
    p = os.path.dirname(p)
if root is None:
    sys.exit(0)

status = os.path.join(root, "STATUS.md")
created = False
if not os.path.exists(status):
    try:
        with open(status, "w") as f:
            f.write(STUB)
        created = True
    except Exception:
        sys.exit(0)

out = []
try:
    out.append("PROJECT STATUS (from STATUS.md, the rolling memory for this project):\n" + open(status).read())
except Exception:
    pass

snap = os.path.join(cfg, "handoff-snapshots", root.strip("/").replace("/", "_") + ".md")
if data.get("source") in ("compact", "resume") and os.path.exists(snap):
    try:
        out.append("SNAPSHOT taken before the last compact:\n" + open(snap).read())
    except Exception:
        pass

if created:
    out.append("A blank STATUS.md was just created in this project. Fill it in from what you learn about the project, and keep it updated after each task.")
else:
    out.append("Keep STATUS.md updated after every finished task or decision.")
print("\n\n".join(out))
