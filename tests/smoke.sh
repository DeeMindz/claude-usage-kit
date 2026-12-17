#!/usr/bin/env bash
# Smoke test: installs into a throwaway config folder, checks idempotence and a clean uninstall.
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
export CLAUDE_CONFIG_DIR="$T/cfg"; mkdir -p "$CLAUDE_CONFIG_DIR"
cat > "$CLAUDE_CONFIG_DIR/settings.json" <<'EOF'
{"model":"sonnet","hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"echo mine"}]}]}}
EOF
printf '# My own rules\n- be nice\n' > "$CLAUDE_CONFIG_DIR/CLAUDE.md"
cp "$CLAUDE_CONFIG_DIR/settings.json" "$T/orig.json"; cp "$CLAUDE_CONFIG_DIR/CLAUDE.md" "$T/orig.md"

python3 "$KIT/scripts/install.py" --dry-run >/dev/null
cmp -s "$CLAUDE_CONFIG_DIR/settings.json" "$T/orig.json" || { echo "FAIL: dry run changed settings"; exit 1; }

python3 "$KIT/scripts/install.py" >/dev/null
python3 "$KIT/scripts/install.py" >/dev/null   # second run must change nothing
python3 - <<'EOF'
import json, os
s = json.load(open(os.environ["CLAUDE_CONFIG_DIR"] + "/settings.json"))
assert s["model"] == "sonnet"
assert s["env"]["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] == "40"
ups = [h["command"] for e in s["hooks"]["UserPromptSubmit"] for h in e["hooks"]]
assert "echo mine" in ups and sum("usage-guard" in c for c in ups) == 1, ups
assert len(s["hooks"]["SessionStart"]) == 1 and len(s["hooks"]["PreCompact"]) == 1
print("install ok, idempotent, your own hook kept")
EOF

# hooks work in a fresh git project
P="$T/proj"; mkdir "$P"; git -C "$P" init -q
echo "{\"cwd\":\"$P\",\"source\":\"startup\"}" | python3 -I "$CLAUDE_CONFIG_DIR/hooks/session-start.py" | grep -q "STATUS" && test -f "$P/STATUS.md"
echo "{\"cwd\":\"$P\"}" | python3 -I "$CLAUDE_CONFIG_DIR/hooks/pre-compact.py"
test -n "$(ls "$CLAUDE_CONFIG_DIR/handoff-snapshots")"
echo "hooks ok"

python3 "$KIT/scripts/install.py" --uninstall >/dev/null
python3 - <<'EOF'
import json, os
s = json.load(open(os.environ["CLAUDE_CONFIG_DIR"] + "/settings.json"))
assert s == {"model": "sonnet", "hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}, s
print("uninstall ok, settings restored")
EOF
diff -q "$CLAUDE_CONFIG_DIR/CLAUDE.md" "$T/orig.md" && echo "CLAUDE.md restored"
echo "ALL PASSED"
