#!/usr/bin/env bash
# Installs the dashboard server as a systemd service that starts at boot and
# restarts after crashes. Run it on the Pi from any directory, as the user that
# should run the server (not as root); it asks for sudo where needed.
# Safe to run again: it updates the venv and the unit and restarts the service.
set -euo pipefail

SERVICE_NAME="smart-home-dashboard"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_USER="$(id -un)"
VENV_DIR="$REPO_DIR/.venv"
UNIT_DST="/etc/systemd/system/$SERVICE_NAME.service"

if [[ "$RUN_USER" == "root" ]]; then
    echo "Run this as the user that should own the server, not as root." >&2
    exit 1
fi

for f in credentials/google_credentials.json credentials/calendar_config.json; do
    if [[ ! -f "$REPO_DIR/$f" ]]; then
        echo "Warning: $f is missing; the server will fail to start without it." >&2
    fi
done
# Accepts any layout dotenv reads (spaces around "=", "export" prefix, ...)
if ! grep -qsE "TIBBER_API_TOKEN[[:space:]]*=" "$REPO_DIR/.env"; then
    echo "Warning: no TIBBER_API_TOKEN in .env; price data will fail without it." >&2
fi
mkdir -p "$REPO_DIR/data" "$REPO_DIR/img"

echo "==> Python environment in $VENV_DIR"
# A venv without a working pip is left behind if creating it was interrupted
if [[ -d "$VENV_DIR" ]] && ! "$VENV_DIR/bin/python" -m pip --version > /dev/null 2>&1; then
    echo "Removing incomplete venv"
    rm -rf "$VENV_DIR"
fi
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    echo "Creating venv; this can take a few minutes on a Raspberry Pi without output"
    # --system-site-packages reuses packages already installed on the Pi
    # (e.g. via apt), which saves long builds on small boards.
    python3 -m venv --system-site-packages "$VENV_DIR" || {
        echo "Could not create the venv. Install it with: sudo apt install python3-venv" >&2
        exit 1
    }
fi
"$VENV_DIR/bin/python" -m pip install --upgrade pip
echo "Installing requirements; this can also take a while"
"$VENV_DIR/bin/python" -m pip install -r "$REPO_DIR/requirements.txt"

echo "==> Installing $UNIT_DST"
sed -e "s|__USER__|$RUN_USER|g" -e "s|__REPO_DIR__|$REPO_DIR|g" \
    "$REPO_DIR/deploy/$SERVICE_NAME.service" | sudo tee "$UNIT_DST" > /dev/null

sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

sleep 5
sudo systemctl --no-pager --lines=15 status "$SERVICE_NAME" || true
echo
echo "Logs:    journalctl -u $SERVICE_NAME -f"
echo "Check:   curl http://localhost:8000/timing/"
