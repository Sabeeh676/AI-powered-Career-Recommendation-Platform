#!/usr/bin/env bash
# Idempotent repository bootstrap for the CareerAI Platform Cloud Agent environment.
# Installs system packages, Python + Node dependencies, and creates local dev config.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "==> Installing system packages (PostgreSQL, python venv tooling)"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  postgresql postgresql-contrib python3-venv

echo "==> Installing backend Python dependencies"
python3 -m venv backend/venv
backend/venv/bin/pip install --quiet --upgrade pip
backend/venv/bin/pip install --quiet -r backend/requirements.txt

echo "==> Installing frontend Node dependencies"
( cd frontend && npm install )

echo "==> Writing backend/.env (only if missing)"
if [ ! -f backend/.env ]; then
  cat > backend/.env <<'EOF'
DATABASE_URL=postgresql://postgres:sabeeh123@localhost:5432/career_ai_db
SECRET_KEY=local-dev-secret-key-please-change-at-least-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
GEMINI_API_KEY=
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=True
EOF
fi

echo "==> Writing frontend/.env (only if missing)"
if [ ! -f frontend/.env ] && [ -f frontend/.env.example ]; then
  cp frontend/.env.example frontend/.env
fi

echo "==> Initializing PostgreSQL role and database"
PG_VER="$(ls /etc/postgresql 2>/dev/null | sort -V | tail -1)"
sudo pg_ctlcluster "$PG_VER" main start 2>/dev/null || true
for _ in $(seq 1 30); do
  sudo -u postgres pg_isready -q 2>/dev/null && break
  sleep 1
done
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'sabeeh123';" >/dev/null 2>&1 || true
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='career_ai_db';" | grep -q 1; then
  sudo -u postgres createdb career_ai_db
fi

echo "==> Install complete"
