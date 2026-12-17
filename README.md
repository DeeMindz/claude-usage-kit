# Claude Usage Kit

Stop your Claude Code limit disappearing, **without losing your project's context** every time you compact or start a new session.

## The problem

Every message you send makes Claude re-read the *entire* conversation so far. A session that runs for hundreds of replies grows huge, and each new message in it costs far more than the same message in a fresh session. In a real week of use, **three marathon sessions made up about 90% of the weekly limit**, and re-reading old context was about two thirds of all usage.

The obvious fix (short sessions) has a catch: a fresh session knows nothing about your project. This kit fixes both halves.

## What it does

| Part | What happens |
|---|---|
| **`STATUS.md` in every project** | A short rolling file (now / done / next / decisions / open problems / traps). Claude reads it at the start of every session and updates it after every finished task, so a new session starts already knowing the project. A blank one is created automatically in any new git project. |
| **Long-session guard** | When a session passes ~150K tokens or ~300 replies, Claude is told to save `STATUS.md` first, then ask you to `/compact` or start fresh. |
| **Pre-compact snapshot** | Just before a compact, the branch, changed files and recent commits are saved (outside your repo) and shown to Claude afterwards. |
| **Earlier auto-compact** | Sets `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=40` so sessions compact at ~40% of the window instead of ~90%. Only if you haven't set your own value. |
| **Usage analyzer** | `scripts/analyze_usage.py` shows which projects and sessions used your limit. |

## Install

Needs Python 3 and Claude Code. Nothing else, no network, no dependencies.

```bash
git clone <this repo> claude-usage-kit
cd claude-usage-kit
python3 scripts/install.py --dry-run   # see exactly what it will change
python3 scripts/install.py             # install
```

Then **open a new Claude Code session**. Hooks load at session start.

What the installer touches (all under `~/.claude`, or `$CLAUDE_CONFIG_DIR`):
- copies three scripts into `hooks/`
- **merges** three hook entries into `settings.json` (backs it up first as `settings.json.bak-<time>`; your own settings and hooks stay untouched)
- appends one clearly marked block to `CLAUDE.md`

Safe to run twice. Remove everything with `python3 scripts/install.py --uninstall` (your `STATUS.md` files stay).

## See where your usage goes

```bash
python3 scripts/analyze_usage.py          # last 7 days
python3 scripts/analyze_usage.py --days 3
```

It reads only your local session logs and prints the split between re-reading old context, writing and output, your biggest projects and sessions, and usage per day. Sessions marked "very long" are your biggest saving.

## Habits that matter more than any tool

1. **One session per task.** Finish the task, commit, start a new session. `STATUS.md` carries the context over.
2. **Compact at natural breaks**, with instructions: `/compact keep the current task, files touched, decisions and open bugs`.
3. **Turn off connectors you don't use while coding.** Every enabled connector adds its tool list to *every* message (often 20K+ tokens).
4. **Use a cheaper model for simple edits.**
5. **Don't leave retry loops running.** A 1,000-reply session usually means repeated retries.

## Tuning

- Warning thresholds: set `USAGE_KIT_WARN_TOKENS` (default 150000) and `USAGE_KIT_WARN_TURNS` (default 300) in the `env` block of `settings.json`.
- Auto-compact point: `python3 scripts/install.py --compact-pct 50`, or edit the value in `settings.json`. Check on your version that sessions really compact earlier than before; the variable is an undocumented-style tuning knob and may change.
- Keep the warning a little below the auto-compact point so you get to choose when to compact.

## Limits (honest ones)

- Updating `STATUS.md` relies on Claude following the rule in `CLAUDE.md`. It is a strong instruction backed by the guard hook, but not enforced by code. Glance at the file now and then.
- If a session ends suddenly you lose only the work since Claude's last small update.
- The analyzer weights (re-read x0.1, write x2, output x5) are estimates, so numbers won't match your plan meter exactly. The ranking of what is expensive is what matters.
- `STATUS.md` files are plain text in your repos. Commit them or add `STATUS.md` to `.gitignore`, your choice. Never put secrets in them.

## Test

```bash
bash tests/smoke.sh
```

Installs into a throwaway folder, checks it is idempotent and keeps your own hooks, and checks a clean uninstall.

## License

MIT
