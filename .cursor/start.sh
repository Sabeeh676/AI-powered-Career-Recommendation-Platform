#!/usr/bin/env bash
# Per-boot startup for the CareerAI Platform Cloud Agent environment.
# Starts PostgreSQL and ensures the application database exists. Must be idempotent.
set -euo pipefail

echo "==> Starting PostgreSQL"
PG_VER="$(ls /etc/postgresql 2>/dev/null | sort -V | tail -1)"
if [ -z "${PG_VER}" ]; then
  echo "PostgreSQL is not installed; run .cursor/install.sh first." >&2
  exit 1
fi
sudo pg_ctlcluster "$PG_VER" main start 2>/dev/null || true

echo "==> Waiting for PostgreSQL to accept connections"
for _ in $(seq 1 30); do
  sudo -u postgres pg_isready -q 2>/dev/null && break
  sleep 1
done

echo "==> Ensuring role password and database exist"
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'sabeeh123';" >/dev/null 2>&1 || true
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='career_ai_db';" | grep -q 1; then
  sudo -u postgres createdb career_ai_db
fi

echo "==> PostgreSQL is ready"
