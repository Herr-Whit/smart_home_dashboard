import json
import os
import tempfile
from datetime import datetime
from unittest import TestCase, mock

from server.sources import ev
from server.sources.ev import HyundaiClient


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


class TestCacheSchedule(TestCase):
    def test_last_slot_same_day(self):
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-08 07:00")), at("2026-12-08 06:00"))
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-08 19:30")), at("2026-12-08 18:00"))

    def test_slot_counts_from_the_following_hour(self):
        # unchanged schedule: at 06:xx / 18:xx the previous slot still applies
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-08 06:30")), at("2026-12-07 18:00"))
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-08 18:30")), at("2026-12-08 06:00"))

    def test_early_morning_uses_yesterday_evening(self):
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-08 03:00")), at("2026-12-07 18:00"))

    def test_month_boundary(self):
        self.assertEqual(HyundaiClient.last_cache_slot(at("2026-12-01 02:00")), at("2026-11-30 18:00"))


class TestCacheFreshness(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(ev, "CACHE_FILE", os.path.join(self.tmp.name, "car_state.json"))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def write(self, timestamp, data):
        with open(ev.CACHE_FILE, "w") as f:
            json.dump({"timestamp": timestamp, "data": data}, f)

    def test_fresh_after_slot(self):
        self.write("2026-12-08 06:05:00", {"battery_level": 64})
        self.assertTrue(HyundaiClient().cache_is_fresh(at("2026-12-08 12:00")))

    def test_stale_after_next_slot(self):
        self.write("2026-12-08 06:05:00", {"battery_level": 64})
        self.assertFalse(HyundaiClient().cache_is_fresh(at("2026-12-08 19:00")))

    def test_fresh_overnight_across_month(self):
        self.write("2026-11-30 19:00:00", {"battery_level": 64})
        self.assertTrue(HyundaiClient().cache_is_fresh(at("2026-12-01 05:00")))

    def test_old_bluelinky_format_is_stale(self):
        self.write("2026-12-08 06:05:00", {"evStatus": {"batteryStatus": 64}})
        self.assertFalse(HyundaiClient().cache_is_fresh(at("2026-12-08 12:00")))

    def test_missing_cache(self):
        self.assertFalse(HyundaiClient().cache_is_fresh(at("2026-12-08 12:00")))


class TestBatteryLevel(TestCase):
    def test_service_error_shows_question_marks(self):
        client = HyundaiClient()
        with mock.patch.object(HyundaiClient, "cache_is_fresh", return_value=False), \
                mock.patch.object(ev.requests, "get") as get:
            get.return_value.status_code = 502
            get.return_value.text = '{"error": "login failed"}'
            self.assertEqual(client.get_battery_level()["battery_level"], "??")
