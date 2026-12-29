#!/usr/bin/env bash
set -euo pipefail

# Safely toggle git push on or off inside this Codespace.
# Usage:
#   bash scripts/toggle-git-push.sh status
#   bash scripts/toggle-git-push.sh disable
#   bash scripts/toggle-git-push.sh enable

ACTION="${1:-status}"
FETCH_URL="$(git remote get-url origin)"
PUSH_URL="$(git remote get-url --push origin)"

case "$ACTION" in
  status)
    if [ "$PUSH_URL" = "DISABLED" ]; then
      echo "git push is: DISABLED (safe default)"
    else
      echo "git push is: ENABLED ($PUSH_URL)"
    fi
    ;;
  disable)
    git remote set-url --push origin DISABLED
    echo "git push is now DISABLED."
    ;;
  enable)
    git remote set-url --push origin "$FETCH_URL"
    echo "git push is now ENABLED ($FETCH_URL)."
    echo "Reminder: review 'git status' and 'git diff' carefully before pushing to a public repo!"
    ;;
  *)
    echo "Usage: bash scripts/toggle-git-push.sh [status|disable|enable]" >&2
    exit 2
    ;;
esac
