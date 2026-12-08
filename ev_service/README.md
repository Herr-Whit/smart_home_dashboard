# EV service

Small HTTP service that reports the car's battery level for the dashboard,
using [hyundai_kia_connect_api](https://github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api).

| Endpoint | Response |
|---|---|
| `GET /car_state` | `200` JSON: `battery_level`, `is_charging`, `is_plugged_in`, `driving_range_km`, `battery_12v_level`, `last_updated_at`, … — `502` `{"error": ...}` on failure |
| `GET /health` | `200 ok` |

It only reads the state cached on Hyundai's servers and never wakes the car.
The dashboard decides when to ask (06:00 and 18:00, see `server/sources/ev.py`).

## Credentials

`credentials/ev_credentials.json` (mounted read-only by docker compose):

```json
{
  "username": "you@example.com",
  "password": "...",
  "pin": "1234",
  "brand": "hyundai",
  "region": "EU",
  "vin": "KMH..."
}
```

`brand`: `hyundai` | `kia` | `genesis`. `region`: `EU`, `US`, `CA`, … `vin` picks the
car if the account has several.

History: this started as a Node service using bluelinky (`hyundai_controller`).
Hyundai blocked bluelinky's EU login in 2026, so it was rewritten in Python.
