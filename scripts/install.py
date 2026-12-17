#!/usr/bin/env python3
"""Install (or remove) the Claude Usage Kit.

  python3 scripts/install.py              install
  python3 scripts/install.py --dry-run    show what would change, change nothing
  python3 scripts/install.py --uninstall  remove everything this kit added
  python3 scripts/install.py --compact-pct 40   auto-compact point (percent of the window)

Safe by design: your settings.json is backed up first and MERGED, never replaced;
your own hooks and settings are left alone; running it twice changes nothing.
"""
import argparse, json, os, shlex, shutil, sys, time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
CFG = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
START, END = "<!-- claude-usage-kit:start -->", "<!-- claude-usage-kit:end -->"
HOOKS = [  # (event, matcher or None, script)
    ("SessionStart", "startup|resume|compact|clear", "session-start.py"),
    ("PreCompact", None, "pre-compact.py"),
    ("UserPromptSubmit", None, "usage-guard.py"),
]


def cmd_for(script):
    return f"python3 -I {shlex.quote(str(CFG / 'hooks' / script))}"


def load_settings():
    p = CFG / "settings.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        sys.exit(f"STOP: {p} is not valid JSON. Fix it first; nothing was changed.")


def save_settings(s, dry):
    p = CFG / "settings.json"
    if dry:
        return
    CFG.mkdir(parents=True, exist_ok=True)
    if p.exists():
        shutil.copy2(p, CFG / f"settings.json.bak-{int(time.time())}")
    p.write_text(json.dumps(s, indent=2) + "\n")


def is_ours(entry):
    return any("/hooks/" in h.get("command", "") and any(sc in h.get("command", "") for _, _, sc in HOOKS)
               for h in entry.get("hooks", []))


def install(pct, dry):
    s = load_settings()
    log = []
    # 1. hook scripts
    for _, _, sc in HOOKS:
        log.append(f"copy hooks/{sc} -> {CFG / 'hooks' / sc}")
        if not dry:
            (CFG / "hooks").mkdir(parents=True, exist_ok=True)
            shutil.copy2(KIT / "hooks" / sc, CFG / "hooks" / sc)
    # 2. register hooks (skip ones already registered)
    hooks = s.setdefault("hooks", {})
    for event, matcher, sc in HOOKS:
        entries = hooks.setdefault(event, [])
        if any(cmd_for(sc) == h.get("command") for e in entries for h in e.get("hooks", [])):
            log.append(f"hook {event}: already registered")
            continue
        entry = {"hooks": [{"type": "command", "command": cmd_for(sc)}]}
        if matcher:
            entry["matcher"] = matcher
        entries.append(entry)
        log.append(f"register hook {event} -> {sc}")
    # 3. earlier auto-compact (only if the user has not set their own)
    env = s.setdefault("env", {})
    if "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE" in env:
        log.append(f"auto-compact: you already set {env['CLAUDE_AUTOCOMPACT_PCT_OVERRIDE']}, left alone")
    else:
        env["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = str(pct)
        log.append(f"set CLAUDE_AUTOCOMPACT_PCT_OVERRIDE={pct}")
    # 4. global rule block in CLAUDE.md
    md = CFG / "CLAUDE.md"
    block = f"{START}\n{(KIT / 'global' / 'CLAUDE.md').read_text().strip()}\n{END}\n"
    cur = md.read_text() if md.exists() else ""
    if START in cur:
        log.append("CLAUDE.md: rule block already present")
    else:
        log.append(f"append rule block to {md}")
        if not dry:
            md.parent.mkdir(parents=True, exist_ok=True)
            md.write_text((cur.rstrip() + "\n\n" if cur.strip() else "") + block)
    save_settings(s, dry)
    print(("DRY RUN, nothing changed:\n" if dry else "Installed:\n") + "\n".join("  - " + l for l in log))
    if not dry:
        print("\nOpen a NEW Claude Code session for it to take effect.")


def uninstall(dry):
    s = load_settings()
    log = []
    for event in list(s.get("hooks", {})):
        kept = [e for e in s["hooks"][event] if not is_ours(e)]
        if len(kept) != len(s["hooks"][event]):
            log.append(f"remove our hook from {event}")
        if kept:
            s["hooks"][event] = kept
        else:
            del s["hooks"][event]
    if not s.get("hooks"):
        s.pop("hooks", None)
    if s.get("env", {}).get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"):
        del s["env"]["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"]
        log.append("remove CLAUDE_AUTOCOMPACT_PCT_OVERRIDE")
        if not s["env"]:
            del s["env"]
    md = CFG / "CLAUDE.md"
    if md.exists() and START in md.read_text():
        t = md.read_text()
        a, b = t.index(START), t.index(END) + len(END)
        new = (t[:a].rstrip() + "\n" + t[b:].lstrip()).strip()
        log.append("remove rule block from CLAUDE.md")
        if not dry:
            md.write_text(new + "\n" if new else "")
            if not new:
                md.unlink()
    for _, _, sc in HOOKS:
        f = CFG / "hooks" / sc
        if f.exists():
            log.append(f"delete {f}")
            if not dry:
                f.unlink()
    save_settings(s, dry)
    print(("DRY RUN, nothing changed:\n" if dry else "Removed:\n") + "\n".join("  - " + l for l in log or ["nothing to remove"]))
    print("\nYour STATUS.md files in projects were left in place.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--compact-pct", type=int, default=40)
    a = ap.parse_args()
    uninstall(a.dry_run) if a.uninstall else install(a.compact_pct, a.dry_run)
