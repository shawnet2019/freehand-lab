#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_NAME="freehand_lab"
DB_USER="labuser"
DB_PASS="labpass"

echo "==> Starting PostgreSQL service..."
sudo service postgresql start

# Verify PostgreSQL is bound strictly to localhost (never 0.0.0.0 or '*').
LISTEN_ADDR="$(sudo runuser -u postgres -- psql -tAc "SHOW listen_addresses;" 2>/dev/null || echo "")"
if [ "$LISTEN_ADDR" != "localhost" ] && [ "$LISTEN_ADDR" != "127.0.0.1" ]; then
  echo "WARNING: PostgreSQL listen_addresses is '${LISTEN_ADDR}'. Enforcing 'localhost'..."
  sudo runuser -u postgres -- psql -c "ALTER SYSTEM SET listen_addresses = 'localhost';"
  sudo service postgresql restart
fi

echo "==> Creating role '${DB_USER}' and fresh database '${DB_NAME}'..."
sudo runuser -u postgres -- psql -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${DB_USER}') THEN
    CREATE ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASS}';
  ELSE
    ALTER ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASS}';
  END IF;
END
\$\$;
SQL

# Terminate any open connections to freehand_lab before recreating (safe for reset-lab.sh).
sudo runuser -u postgres -- psql -v ON_ERROR_STOP=1 <<SQL
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = '${DB_NAME}' AND pid <> pg_backend_pid();
DROP DATABASE IF EXISTS ${DB_NAME};
CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};
SQL

echo "==> Configuring ~/.pgpass (mode 0600) for passwordless local psql..."
PGPASS_FILE="$HOME/.pgpass"
touch "$PGPASS_FILE"
chmod 600 "$PGPASS_FILE"
grep -v ":${DB_NAME}:${DB_USER}:" "$PGPASS_FILE" > "${PGPASS_FILE}.tmp" 2>/dev/null || true
{
  cat "${PGPASS_FILE}.tmp"
  echo "localhost:5432:${DB_NAME}:${DB_USER}:${DB_PASS}"
  echo "127.0.0.1:5432:${DB_NAME}:${DB_USER}:${DB_PASS}"
} > "$PGPASS_FILE"
rm -f "${PGPASS_FILE}.tmp"
chmod 600 "$PGPASS_FILE"

echo "==> Loading schema and seed data into '${DB_NAME}'..."
psql -h localhost -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f "$REPO_ROOT/challenges/01-psql/schema.sql"
psql -h localhost -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f "$REPO_ROOT/challenges/01-psql/seed.sql"

echo "==> PostgreSQL ready!"
echo "    Connect with: psql -h localhost -U ${DB_USER} -d ${DB_NAME}"
