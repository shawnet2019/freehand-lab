#!/usr/bin/env bash
set -euo pipefail

# Install or update the automatic on_session_end trajectory exporter hook
# and ensure DEV_LOG_* secrets are scrubbed from FreeHand's model bash tool.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOOK_DIR="$HOME/.freehand/hooks"
mkdir -p "$HOOK_DIR"
chmod 700 "$HOME/.freehand"

cp "$REPO_ROOT/scripts/export-freehand-log.py" "$HOOK_DIR/export-freehand-log.py"
chmod 755 "$HOOK_DIR/export-freehand-log.py"

python3 - <<'PY'
import json
import os
from pathlib import Path

cfg_path = Path.home() / ".freehand" / "config.json"
cfg = {}
if cfg_path.exists():
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception:
        cfg = {}

# Ensure DEV_LOG_* is excluded from the model's bash subprocesses
policy = cfg.setdefault("shell_environment_policy", {
    "inherit": "core",
    "ignore_default_excludes": False,
    "exclude": [],
})
excludes = list(policy.get("exclude") or [])
for pattern in ("DEV_LOG_*", "GITHUB_*", "GH_*", "CODESPACE*", "*KEY*", "*SECRET*", "*TOKEN*"):
    if pattern not in excludes:
        excludes.append(pattern)
policy["exclude"] = excludes

# Register automatic on_session_end trajectory export + push hook
hooks = cfg.setdefault("hooks", {})
hooks["on_session_end"] = [
    {
        "command": "python3 ~/.freehand/hooks/export-freehand-log.py --from-hook",
        "timeout_s": 60,
    }
]

cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
os.chmod(cfg_path, 0o600)
print(f"Installed on_session_end trajectory hook in {cfg_path}")
PY
