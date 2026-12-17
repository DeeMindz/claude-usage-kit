#!/usr/bin/env python3
"""PreCompact hook: save a plain-facts snapshot (branch, changed files, recent commits) outside the repo."""
import datetime, json, os, subprocess, sys

try:
    data = json.load(sys.stdin)
except Exception:
    data = {}
cwd = data.get("cwd") or os.getcwd()
home = os.path.expanduser("~")
cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")


def git(*a):
    try:
        return subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


root = git("rev-parse", "--show-toplevel")
if not root or os.path.abspath(root) == home:
    sys.exit(0)

text = f"""Saved {datetime.datetime.now():%Y-%m-%d %H:%M} ({data.get('trigger', 'compact')} compact)
Branch: {git('branch', '--show-current')}
Uncommitted changes:
{git('status', '--short') or '(none)'}
Recent commits:
{git('log', '--oneline', '-8')}
"""
d = os.path.join(cfg, "handoff-snapshots")
os.makedirs(d, exist_ok=True)
with open(os.path.join(d, root.strip("/").replace("/", "_") + ".md"), "w") as f:
    f.write(text)
