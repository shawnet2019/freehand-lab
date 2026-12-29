#!/usr/bin/env bash
set -euo pipefail

# Manual helper to export, redact, and push FreeHand trajectories to your private log repo.
# Usage:
#   bash scripts/push-log.sh                # Export & push the latest session
#   bash scripts/push-log.sh --all          # Export & push all local sessions
#   bash scripts/push-log.sh --dry-run      # Export & redact locally only (no push)
#   bash scripts/push-log.sh --status       # Check hook + secret configuration & push log

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPORTER="$REPO_ROOT/scripts/export-freehand-log.py"

case "${1:-}" in
  --status)
    echo "==> FreeHand trajectory logging status"
    if [ -n "${DEV_LOG_REPO:-}" ]; then
      echo "  DEV_LOG_REPO  : set (${DEV_LOG_REPO})"
    else
      echo "  DEV_LOG_REPO  : NOT SET (add as a Codespaces Secret, e.g. owner/private-repo)"
    fi
    if [ -n "${DEV_LOG_TOKEN:-}" ]; then
      echo "  DEV_LOG_TOKEN : set (hidden)"
    else
      echo "  DEV_LOG_TOKEN : NOT SET (add a fine-grained PAT with Contents: Read & Write)"
    fi
    echo "  DEV_LOG_SUBDIR: ${DEV_LOG_SUBDIR:-freehand-log}"
    python3 - <<'PY'
import json
from pathlib import Path
cfg = Path.home() / ".freehand" / "config.json"
on_end = False
if cfg.exists():
    data = json.loads(cfg.read_text(encoding="utf-8"))
    hooks = (data.get("hooks") or {}).get("on_session_end") or []
    on_end = any("export-freehand-log.py" in (h.get("command", "") if isinstance(h, dict) else str(h)) for h in (hooks if isinstance(hooks, list) else [hooks]))
print(f"  on_session_end: {'ON (auto-push enabled)' if on_end else 'OFF (run: bash scripts/install-log-hook.sh)'}")
PY
    if [ -f "$HOME/.freehand/dev-log-push.log" ]; then
      echo ""
      echo "==> Recent push log (~/.freehand/dev-log-push.log):"
      tail -n 10 "$HOME/.freehand/dev-log-push.log"
    fi
    ;;
  --dry-run)
    python3 "$EXPORTER" --latest --no-push
    ;;
  --all)
    python3 "$EXPORTER" --all
    ;;
  "")
    python3 "$EXPORTER" --latest
    ;;
  *)
    python3 "$EXPORTER" "$@"
    ;;
esac
