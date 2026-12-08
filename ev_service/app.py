"""
EV service: serves the car's state over HTTP for the dashboard.

    GET /car_state  -> 200 JSON with battery level etc., 502 JSON {"error": ...} on failure
    GET /health     -> 200 "ok"

Uses hyundai_kia_connect_api, which follows Hyundai's current EU login flow
(the old bluelinky login has been blocked by Hyundai since August 2026).

Only the state cached on Hyundai's servers is read; the car itself is never
woken up, so frequent requests do not drain the 12V battery. How often the
state is fetched is decided by the dashboard (server/sources/ev.py).
"""

import json
import logging
import os
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

from hyundai_kia_connect_api import VehicleManager

CREDENTIALS_FILE = os.environ.get("EV_CREDENTIALS", "credentials/ev_credentials.json")
PORT = int(os.environ.get("PORT", "3000"))

# Values used in ev_credentials.json -> hyundai_kia_connect_api ids
REGIONS = {"EU": 1, "CA": 2, "US": 3, "CN": 4, "AU": 5, "IN": 6, "NZ": 7, "BR": 8}
BRANDS = {"kia": 1, "hyundai": 2, "genesis": 3}

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger("ev_service")


class CarStateSource:
    """Keeps one logged-in VehicleManager and reuses its token between requests."""

    def __init__(self, credentials_file: str):
        with open(credentials_file) as f:
            creds = json.load(f)
        self.vin = creds.get("vin")
        self.manager = VehicleManager(
            region=REGIONS[str(creds.get("region", "EU")).upper()],
            brand=BRANDS[str(creds.get("brand", "hyundai")).lower()],
            username=creds["username"],
            password=creds["password"],
            pin=str(creds.get("pin", "")),
        )
        self.lock = threading.Lock()

    def car_state(self) -> dict:
        with self.lock:
            # Logs in on first use, afterwards only refreshes the token when it expires
            self.manager.check_and_refresh_token()
            # Cached state from Hyundai's servers; does not wake the car
            self.manager.update_all_vehicles_with_cached_state()
            vehicles = list(self.manager.vehicles.values())
        if not vehicles:
            raise RuntimeError("No vehicles on this account")
        vehicle = next((v for v in vehicles if v.VIN == self.vin), vehicles[0])
        return {
            "model": vehicle.model,
            "battery_level": vehicle.ev_battery_percentage,
            "is_charging": vehicle.ev_battery_is_charging,
            "is_plugged_in": vehicle.ev_battery_is_plugged_in,
            "driving_range_km": vehicle.ev_driving_range,
            "battery_12v_level": vehicle.car_battery_percentage,
            "last_updated_at": _iso(vehicle.last_updated_at),
            "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }


def _iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


class Handler(BaseHTTPRequestHandler):
    source: CarStateSource = None

    def do_GET(self):
        if self.path == "/health":
            self._send(200, "ok", "text/plain")
        elif self.path == "/car_state":
            try:
                state = self.source.car_state()
                log.info("car state: battery %s%%", state["battery_level"])
                self._send(200, json.dumps(state))
            except Exception as e:  # report every failure to the caller
                log.exception("fetching car state failed")
                self._send(502, json.dumps({"error": f"{type(e).__name__}: {e}"}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def _send(self, status, body, content_type="application/json"):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):  # keep health checks out of the log
        if "/health" not in (args[0] if args else ""):
            log.info("%s %s", self.address_string(), fmt % args)


def main():
    Handler.source = CarStateSource(CREDENTIALS_FILE)
    log.info("listening on port %s", PORT)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
