"""
Client for the EV service (ev_service/), which reports the car's battery level.

The car state is fetched at most once per slot in CACHE_TIMES (06:00 and 18:00)
and cached in data/car_state.json in between.
"""
import datetime
import json
import os

import requests

URL = os.environ.get("EV_SERVICE_URL", "http://localhost:3000")
CACHE_FILE = "data/car_state.json"
CACHE_TIMES = [6, 18]
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


class HyundaiClient:
    def get_car_state(self):
        if self.cache_is_fresh():
            return self.cache
        response = requests.get(URL + "/car_state", timeout=120)
        if response.status_code != 200:
            raise ValueError(
                f"Could not get car state: {response.status_code} {response.text[:300]}"
            )
        cache = {
            "timestamp": datetime.datetime.now().strftime(TIMESTAMP_FORMAT),
            "data": response.json(),
        }
        self.save_cache(cache)
        return cache

    def get_battery_level(self):
        try:
            car_state = self.get_car_state()
            return {
                "battery_level": car_state["data"]["battery_level"],
                "timestamp": car_state["timestamp"],
            }
        except Exception as e:
            print(f"EV: {e}")
            return {
                "battery_level": "??",
                "timestamp": datetime.datetime.now().strftime(TIMESTAMP_FORMAT),
            }

    @property
    def cache(self):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    @staticmethod
    def last_cache_slot(now: datetime.datetime) -> datetime.datetime:
        """
        The most recent CACHE_TIMES slot that has passed (may be yesterday).
        A slot counts as passed from the following hour on, as before.
        """
        today = now.replace(minute=0, second=0, microsecond=0)
        slots = [today.replace(hour=h) for h in CACHE_TIMES if h < now.hour]
        if slots:
            return slots[-1]
        return (today - datetime.timedelta(days=1)).replace(hour=CACHE_TIMES[-1])

    def cache_is_fresh(self, now: datetime.datetime = None):
        """
        The cache is fresh if it was written after the most recent slot in
        CACHE_TIMES, and it has the current format (written by ev_service/).
        """
        cache = self.cache
        if not cache or "battery_level" not in cache.get("data", {}):
            return False
        now = now or datetime.datetime.now()
        cache_time = datetime.datetime.strptime(cache["timestamp"], TIMESTAMP_FORMAT)
        return cache_time >= self.last_cache_slot(now)

    @staticmethod
    def save_cache(response):
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w") as f:
            json.dump(response, f)
