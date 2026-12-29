#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "==> [1/6] Installing system tools (PostgreSQL, ffmpeg, fonts, jq, ripgrep)..."
# Remove stale Yarn apt source shipped in some devcontainer base images (missing/rotated GPG key)
grep -rl "dl.yarnpkg.com" /etc/apt/sources.list.d/ 2>/dev/null | xargs -r sudo rm -f
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends \
  postgresql \
  postgresql-client \
  ffmpeg \
  fonts-dejavu-core \
  jq \
  ripgrep

echo "==> [2/6] Installing uv and Microsoft FreeHand (with Copilot extra)..."
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"
if ! grep -q '$HOME/.local/bin' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
fi

uv tool install --python 3.12 --force 'freehand-ai[copilot]'

echo "==> [3/6] Installing FreeHand security guardrails (~/.freehand/config.json + pre_bash hook)..."
mkdir -p "$HOME/.freehand/hooks"
chmod 700 "$HOME/.freehand"
cp "$REPO_ROOT/scripts/freehand-pre-bash-guard.py" "$HOME/.freehand/hooks/pre-bash-guard.py"
chmod 755 "$HOME/.freehand/hooks/pre-bash-guard.py"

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

cfg.setdefault("$schema", "https://raw.githubusercontent.com/microsoft/FreeHand/main/docs/config.schema.json")

# Scrub GitHub tokens, Codespaces metadata, and API keys from FreeHand's bash subprocesses.
cfg["shell_environment_policy"] = {
    "inherit": "core",
    "ignore_default_excludes": False,
    "exclude": [
        "GITHUB_*",
        "GH_*",
        "CODESPACE*",
        "DEV_LOG_*",
        "GEMINI_*",
        "OPENROUTER_*",
        "GROQ_*",
        "OPENAI_*",
        "ANTHROPIC_*",
        "*KEY*",
        "*SECRET*",
        "*TOKEN*",
    ],
}

hooks = cfg.setdefault("hooks", {})
hooks["pre_bash"] = [
    {
        "command": "python3 ~/.freehand/hooks/pre-bash-guard.py",
        "timeout_s": 5,
    }
]

cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
os.chmod(cfg_path, 0o600)
print(f"Wrote hardened FreeHand config to {cfg_path}")
PY

bash "$REPO_ROOT/scripts/install-log-hook.sh"

echo "==> [4/6] Disabling git push inside this Codespace by default (safety for public repo)..."
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git remote set-url --push origin DISABLED || true
fi

echo "==> [5/6] Setting up local PostgreSQL lab database..."
bash "$REPO_ROOT/scripts/setup-postgres.sh"

echo "==> [6/6] Generating synthetic ffmpeg media assets..."
bash "$REPO_ROOT/scripts/setup-media.sh"

cat <<'EOF'

======================================================================
  FreeHand Lab is ready!
======================================================================
  1. Check FreeHand health:
       freehand doctor

  2. Interactive login (pick one or more — FreeHand saves multiple):
       freehand login openrouter --default   # Free-tier models available
       freehand login groq --default         # Free-tier tokens available
       freehand login copilot --default      # GitHub Copilot subscription
       freehand login gemini --default       # Preset: gemini-4-neon

  3. Run FreeHand:
       freehand                              # Terminal CLI
       bash scripts/start-web.sh             # Web UI on port 8123 (keep Private)

  4. Security notes:
     - git push is DISABLED by default (toggle: bash scripts/toggle-git-push.sh)
     - pre_bash guard hook is ON (toggle: bash scripts/toggle-guard-hook.sh)
     - Read SECURITY.md before running untrusted tasks.
======================================================================
EOF
