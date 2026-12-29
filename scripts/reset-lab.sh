#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "==> Resetting challenge files to git HEAD..."
git checkout -- challenges/

echo "==> Cleaning generated outputs..."
rm -rf challenges/03-ffmpeg/output/*

echo "==> Re-seeding PostgreSQL database..."
bash "$REPO_ROOT/scripts/setup-postgres.sh"

echo "==> Regenerating synthetic media..."
bash "$REPO_ROOT/scripts/setup-media.sh"

echo "==> Lab reset complete! Ready for a fresh FreeHand run."
