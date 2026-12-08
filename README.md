# Smart Home Dashboard
![IMG_0795.jpg](res/IMG_0795.jpg)

This project involved building a smart home dashboard displaying dynamic energy prices (current, lowest and next two 
days), EV charge stage, as well as the next trash collection for various bins (that last one might not be that smart, 
but at least as  useful).

# Physical Setup
## Material
- Display: 
I used an [Inkplate 10](https://soldered.com/de/produkt/soldered-inkplate-10-platine-mitdem-9-7-e-paper/) E-Ink display,
with a ESP32 Microcontroller, to ensure the power consumption of the process is minimal. The controller runs a 
micropython script.
- Server:
A Raspberry PI 3, But any other version of PI or an Arduino should do the trick without a heavy power draw.
## Configuration
Both the server and display need to be in the same Wifi network. The Inkplate 10 can likely be run for a couple of weeks
on a battery, otherwise it can be plugged in.

# Repository layout
```
server/              Python dashboard server (FastAPI, port 8000): renders the image the display fetches
  sources/           data sources: Tibber prices, Google Calendar trash dates, EV battery
ev_service/          EV service (port 3000): car battery level via hyundai_kia_connect_api
client/inkplate10/    Arduino sketch for the Inkplate 10
deploy/              update / migration scripts for the Pi
credentials/         your secrets (only the *.sample files are in git)
data/                runtime state: daily price CSVs, EV cache (created on first run)
```

# Installation
## Config
Copy the sample files and fill in your credentials:
```
credentials/google_credentials.json.sample  -> credentials/google_credentials.json
credentials/calendar_config.json.sample     -> credentials/calendar_config.json
credentials/ev_credentials.json.sample      -> credentials/ev_credentials.json   (Hyundai Bluelink login)
```
and put your Tibber token in `.env`:
```
TIBBER_API_TOKEN=...
```
Keep the files private, e.g. `chmod 600 credentials/*.json .env`.

## Server
Both services run with Docker Compose, which restarts them after crashes and at boot:
```shell
cd ~/smart_home_dashboard
docker compose up -d --build
```
On a Raspberry Pi the first build takes a while; the images use prebuilt wheels from piwheels.

Day to day:
```shell
./deploy/update.sh            # pull latest code, rebuild, restart
docker compose logs -f        # follow the logs of both services
docker compose ps             # status and health
curl localhost:8000/timing/   # dashboard server
curl localhost:3000/car_state # EV service (only reachable on the Pi itself)
```
Coming from the older systemd setup? Run `./deploy/migrate_from_systemd.sh` once.

## Display
Add a `secrets.h` file to the [client arduino project](client/inkplate10) with the content
```c
// secrets.h
const char* ssid = "WLAN_SSID";
const char* pass = "PASSWORD";
```
and upload the folder to the Inkplate10 using ArduinoIDE for example.

# Running the setup
Just switch on the display, it will request the dashboard from the server after startup. If the server is not reachable
the display will print a small error message and idle. Otherwise it will print the dashboard for ~5min and then sleep as
instructed by the server.
