#!/usr/bin/env bash
set -o errexit
set -o nounset
set -o pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "==> Building frontend (Node ${NODE_VERSION:-24})"
load_nvm() {
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  if [ -s "$NVM_DIR/nvm.sh" ]; then
    set +e
    # shellcheck disable=SC1091
    . "$NVM_DIR/nvm.sh"
    nvm use "${NODE_VERSION:-24}" >/dev/null 2>&1 || nvm use >/dev/null 2>&1 || true
    set -e
  fi
}
load_nvm

cd frontend
if ! command -v npm >/dev/null 2>&1; then
  echo "npm not found — set NODE_VERSION=24 on Render" >&2
  exit 1
fi
echo "    $(node -v) / npm $(npm -v)"
npm ci
npm run build
cd "$ROOT"

echo "==> Copying SPA into backend/frontend_dist"
rm -rf backend/frontend_dist
mkdir -p backend/frontend_dist
cp -R frontend/dist/. backend/frontend_dist/

echo "==> Installing Python deps"
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt

echo "==> migrate + collectstatic"
cd backend
export DJANGO_DEBUG="${DJANGO_DEBUG:-false}"
python manage.py migrate --noinput
python manage.py collectstatic --noinput

echo "==> done"
