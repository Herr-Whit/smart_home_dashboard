#include <Inkplate.h>
#include "secrets.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <esp_task_wdt.h>

Inkplate display(INKPLATE_3BIT);
int count = 0;
char str[20];
// Base URL of the dashboard server. Prefer a fixed IP (or a hostname whose DNS
// entry is unambiguous): the ESP32 uses only the first DNS answer it gets.
const String SERVER_URL = "http://raspberrypi:8000";

const int RETRY_DELAY_MS = 60000;
// Reboot after this many failed cycles in a row, in case the Wi-Fi stack is stuck.
const int MAX_FAILURES = 5;
// Reboot if the sketch hangs. Must be longer than the slowest blocking call
// (the dashboard POST, up to 60 s).
const int WATCHDOG_TIMEOUT_S = 180;
int failures = 0;

// delay() that keeps feeding the watchdog, so it can last for hours.
void sleepFor(int ms) {
    const int STEP_MS = 10000;
    while (ms > 0) {
        esp_task_wdt_reset();
        delay(min(ms, STEP_MS));
        ms -= STEP_MS;
    }
    esp_task_wdt_reset();
}

// Reconnects if the connection was lost, e.g. while sleeping between refreshes.
bool ensureWiFi() {
    if (WiFi.status() == WL_CONNECTED) {
        return true;
    }
    Serial.println("Wifi not connected, connecting...");
    WiFi.disconnect();
    if (!display.connectWiFi(ssid, pass)) {
        return false;
    }
    Serial.print("Connected to wifi! IP: "); Serial.println(WiFi.localIP());
    return true;
}

void handleFailure() {
    failures++;
    Serial.printf("Failed cycle %d of %d\n", failures, MAX_FAILURES);
    if (failures >= MAX_FAILURES) {
        Serial.println("Restarting...");
        Serial.flush();
        ESP.restart();
    }
    sleepFor(RETRY_DELAY_MS);
}

int getTimingInfo() {
    Serial.println("Getting timing info...");
    HTTPClient http;
    http.begin(SERVER_URL + "/timing/");
    int httpResponseCode = http.GET();

    if (httpResponseCode == 200) {
        String payload = http.getString();
        http.end();

        // Deserialize JSON
        DynamicJsonDocument doc(1024);
        deserializeJson(doc, payload);

        // Access "time_to_sleep" from JSON response
        int sleep_duration = doc["time_to_sleep"].as<int>() * 1000;
        return sleep_duration;

    } else {
        Serial.printf("Could not get timing info: %d (%s)\n", httpResponseCode,
                      http.errorToString(httpResponseCode).c_str());
        http.end();
        return RETRY_DELAY_MS;
    }
}

void setup() {
    Serial.begin(115200);

  // See esp_reset_reason_t: 1 = power on, 3 = restart after failures, 6 = watchdog
  Serial.printf("Reset reason: %d\n", esp_reset_reason());
  esp_task_wdt_init(WATCHDOG_TIMEOUT_S, true);
  esp_task_wdt_add(NULL);

  display.begin();
  display.clearDisplay();
}

void loop() {
  Serial.println("Starting Loop!");
  Serial.printf("Free heap: %d bytes\n", ESP.getFreeHeap());

  if (!ensureWiFi()) {
    Serial.println("Could not connect to wifi!");
    handleFailure();
    return;
  }
  IPAddress server_ip;
  if (WiFi.hostByName("raspberrypi", server_ip)) {
    Serial.print("raspberrypi resolves to "); Serial.println(server_ip);
  } else {
    Serial.println("Could not resolve raspberrypi!");
  }

  HTTPClient http;
  http.begin(SERVER_URL + "/dashboard/");
  // Building the dashboard (Tibber, Hyundai, Google Calendar) takes several
  // seconds, more than HTTPClient's 5 s default read timeout.
  http.setTimeout(60000);
  int httpResponseCode = http.POST("");
  http.end();
  if (httpResponseCode != 200) {
    Serial.printf("Dashboard construction failed: %d (%s)\n", httpResponseCode,
                  HTTPClient::errorToString(httpResponseCode).c_str());
    handleFailure();
    return;
  }
  Serial.println("Triggered dashboard construction!");
  sleepFor(30000);

  display.clearDisplay();
  Serial.println("Cleared Display!");

  if (!display.image.drawBitmapFromWeb((SERVER_URL + "/dashboard/").c_str(), 0, 0)) {
    Serial.println("Could not download bitmap!");
    handleFailure();
    return;
  }
  Serial.println("drew bitmap!");
  display.display();
  Serial.println("Displayed dashboard!");
  failures = 0;
  int sleep_duration = getTimingInfo();
  Serial.printf("sleeping for %d ms...\n", sleep_duration);
  sleepFor(sleep_duration);
}
