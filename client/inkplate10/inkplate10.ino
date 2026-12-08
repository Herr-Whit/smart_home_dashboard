#include <Inkplate.h>
#include "secrets.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

Inkplate display(INKPLATE_3BIT);
int count = 0;
char str[20];
// Base URL of the dashboard server. Prefer a fixed IP (or a hostname whose DNS
// entry is unambiguous): the ESP32 uses only the first DNS answer it gets.
const String SERVER_URL = "http://raspberrypi:8000";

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
        return 60000;  // retry in a minute
    }
}

void setup() {
    Serial.begin(115200);

  display.begin();
  while (!display.connectWiFi(ssid, pass)) {
    Serial.println("Connecting to wifi...");
    delay(1000);
  }
  Serial.println("Connected to wifi!");
  Serial.print("IP: "); Serial.println(WiFi.localIP());
  IPAddress server_ip;
  if (WiFi.hostByName("raspberrypi", server_ip)) {
    Serial.print("raspberrypi resolves to "); Serial.println(server_ip);
  } else {
    Serial.println("Could not resolve raspberrypi!");
  }
  display.clearDisplay();
}

void loop() {
  Serial.println("Starting Loop!");
  Serial.printf("Free heap: %d bytes\n", ESP.getFreeHeap());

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
    delay(60000);
    return;
  }
  Serial.println("Triggered dashboard construction!");
  delay(30000);

  display.clearDisplay();
  Serial.println("Cleared Display!");

  if (!display.image.drawBitmapFromWeb((SERVER_URL + "/dashboard/").c_str(), 0, 0)) {
    Serial.println("Could not download bitmap!");
    delay(60000);
    return;
  }
  Serial.println("drew bitmap!");
  display.display();
  Serial.println("Displayed dashboard!");
  int sleep_duration = getTimingInfo();
  Serial.printf("sleeping for %d ms...\n", sleep_duration);
  delay(sleep_duration);
}
