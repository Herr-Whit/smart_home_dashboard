#!/usr/bin/env bash
# One-off: replace the old systemd service (deploy/install_service.sh, before
# the Docker setup) with the docker compose stack. Needs sudo once.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if systemctl list-unit-files smart-home-dashboard.service > /dev/null 2>&1; then
    sudo systemctl disable --now smart-home-dashboard
    sudo rm -f /etc/systemd/system/smart-home-dashboard.service
    sudo systemctl daemon-reload
    echo "Removed the systemd service."
fi
docker compose up -d --build
docker compose ps
echo "The old .venv is no longer used; delete it with: rm -rf .venv"
