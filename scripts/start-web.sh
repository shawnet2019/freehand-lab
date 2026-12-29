#!/usr/bin/env bash
set -euo pipefail

PORT="${1:-8123}"

cat <<EOF
Starting FreeHand Web UI on 127.0.0.1:${PORT}...

SECURITY REMINDER:
  - In GitHub Codespaces, open the Ports tab and verify port ${PORT} stays PRIVATE.
  - Never change port ${PORT} to Public: anyone with the URL + token can run commands in this Codespace.
  - Press Ctrl-C to stop the server when done.

EOF

exec freehand web --no-open --port "$PORT"
