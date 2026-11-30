#!/usr/bin/env bash
# Local development: PostgreSQL + FastAPI with auto-reload.
set -euo pipefail

cd "$(dirname "$0")"

VENV=".venv"
PYTHON_BIN="${PYTHON_BIN:-python3.13}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python3"
fi

if [ ! -d "$VENV" ]; then
  echo "==> Создаю виртуальное окружение $VENV ($("$PYTHON_BIN" -V))"
  "$PYTHON_BIN" -m venv "$VENV"
  "$VENV/bin/python" -m pip install --upgrade pip
  "$VENV/bin/python" -m pip install -r requirements-dev.txt
elif ! "$VENV/bin/python" -c "import psycopg, alembic" >/dev/null 2>&1; then
  echo "==> Устанавливаю зависимости backend"
  PIP_CACHE_DIR="${PIP_CACHE_DIR:-/tmp/pip-cache}" \
    "$VENV/bin/python" -m pip install -r requirements-dev.txt
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "==> Создан .env из .env.example — проверьте DATABASE_URL и SECRET_KEY."
fi

echo "==> Применяю миграции PostgreSQL"
"$VENV/bin/alembic" upgrade head

echo "==> Запуск на http://127.0.0.1:${PORT:-8000} (документация: /docs)"
exec "$VENV/bin/python" -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port "${PORT:-8000}" \
  --reload
