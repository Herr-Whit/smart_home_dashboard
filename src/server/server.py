"""
A fastapi server that serves dashboard as an image
"""

import argparse
import os
from datetime import datetime, timedelta

import uvicorn as uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from src.server.dashboard_builder import SimpleDashboardBuilder
from src.server.hyundai import HyundaiClient
from src.server.tibber import TibberClient
from src.server.helpers import calculate_update_time
from src.server.trash_collection import GoogleCalendarClient

app = FastAPI()
tibber_client = TibberClient()
hyundai_client = HyundaiClient()
builder = SimpleDashboardBuilder()
dashboard_file = {'path': ''}


@app.post("/dashboard/")
def create_dashboard():
    print(f"{datetime.now()}: create dashboard")
    tibber_data = tibber_client.get_price()
    # EV battery indicator disabled for now
    # hyundai_data = hyundai_client.get_battery_level()
    trash_collection_data = GoogleCalendarClient().get_next_trash_collection()
    dashboard_file['path'] = builder.build_dashboard(
        {
            "tibber_data": tibber_data,
            "trash_collection": trash_collection_data,
        }
    )
    return HTMLResponse()


@app.get("/dashboard/")
def create_dashboard():
    return FileResponse(dashboard_file['path'], media_type="image/bmp")


@app.get("/timing/")
def get_timing_info():
    """
    returns the time and duration in ms, when the dashboard is going to be available. Tibber usually publishes the
    prices for the next day at 13:00.
    :return: object with target time and sleep duration in seconds
    """
    print(f"{datetime.now()}: get timing info")
    if sleep_time:
        update_time = {
            "target_time": datetime.now() + timedelta(seconds=sleep_time),
            "time_to_sleep": sleep_time,
        }
    else:
        update_time = calculate_update_time()
    print(f"{update_time=}")
    return update_time


# set default sleep time
sleep_time = None

if __name__ == "__main__":
    # retrieve kwarg sleep time from command line if applicable
    parser = argparse.ArgumentParser()
    parser.add_argument("--sleep_time", type=int)
    args = parser.parse_args()
    if args.sleep_time:
        sleep_time = args.sleep_time
    uvicorn.run(app, host="0.0.0.0", port=8000)
