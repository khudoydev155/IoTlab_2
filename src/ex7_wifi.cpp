
#include "Arduino.h"
#include "WiFi.h"
#include "HTTPClient.h"

const char *ssid = "Iphone (mosuvo)";
const char *pass = "11111111";
HTTPClient http;

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);

  WiFi.begin(ssid, pass);

  while ((WiFi.status() != WL_CONNECTED)) {
    delay(1000);
    Serial.print(".");
  }
  Serial.println("Connected to WiFi");

  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());

  http.begin("https://spm.iotserver.uz/esp32");
  http.GET();
}

void loop() {}