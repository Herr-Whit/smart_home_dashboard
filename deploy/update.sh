#!/usr/bin/env bash
# Pulls the latest code, updates dependencies and restarts the service.
set -euo pipefail

SERVICE_NAME="smart-home-dashboard"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$REPO_DIR"
git pull --ff-only
"$REPO_DIR/.venv/bin/python" -m pip install -r requirements.txt
sudo systemctl restart "$SERVICE_NAME"
sleep 5
sudo systemctl --no-pager --lines=15 status "$SERVICE_NAME" || true
