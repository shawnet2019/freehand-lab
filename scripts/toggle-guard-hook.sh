#!/usr/bin/env bash
set -euo pipefail

# Toggle the FreeHand pre_bash guard hook on or off (or show status).
# Usage:
#   bash scripts/toggle-guard-hook.sh status
#   bash scripts/toggle-guard-hook.sh on
#   bash scripts/toggle-guard-hook.sh off

ACTION="${1:-status}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 - "$ACTION" "$REPO_ROOT" <<'PY'
import json
import os
import shutil
import sys
from pathlib import Path

action = sys.argv[1].lower()
repo_root = Path(sys.argv[2])
cfg_path = Path.home() / ".freehand" / "config.json"
hook_dst = Path.home() / ".freehand" / "hooks" / "pre-bash-guard.py"
hook_cmd = "python3 ~/.freehand/hooks/pre-bash-guard.py"

cfg = {}
if cfg_path.exists():
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

hooks = cfg.get("hooks") or {}
pre_bash = hooks.get("pre_bash") or []
is_on = any(
    (isinstance(h, dict) and h.get("command") == hook_cmd) or h == hook_cmd
    for h in (pre_bash if isinstance(pre_bash, list) else [pre_bash])
)

if action == "status":
    print(f"pre_bash guard hook is: {'ON' if is_on else 'OFF'}")
    sys.exit(0)

if action == "on":
    hook_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo_root / "scripts" / "freehand-pre-bash-guard.py", hook_dst)
    os.chmod(hook_dst, 0o755)
    cfg.setdefault("hooks", {})["pre_bash"] = [{"command": hook_cmd, "timeout_s": 5}]
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    os.chmod(cfg_path, 0o600)
    print("pre_bash guard hook enabled.")
elif action == "off":
    if isinstance(cfg.get("hooks"), dict) and "pre_bash" in cfg["hooks"]:
        del cfg["hooks"]["pre_bash"]
        if not cfg["hooks"]:
            del cfg["hooks"]
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    os.chmod(cfg_path, 0o600)
    print("pre_bash guard hook disabled (pure FreeHand mode; shell_environment_policy still active).")
else:
    print("Usage: bash scripts/toggle-guard-hook.sh [status|on|off]", file=sys.stderr)
    sys.exit(2)
PY
