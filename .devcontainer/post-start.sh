#!/usr/bin/env bash
set -euo pipefail

echo "==> Ensuring local PostgreSQL service is running on 127.0.0.1:5432..."
sudo service postgresql start >/dev/null 2>&1 || sudo service postgresql start

if pg_isready -h 127.0.0.1 -p 5432 -q; then
  echo "    PostgreSQL is ready on 127.0.0.1:5432 (database: freehand_lab)"
else
  echo "    WARNING: PostgreSQL did not respond on 127.0.0.1:5432. Run: bash scripts/setup-postgres.sh"
fi
