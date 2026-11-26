#include <Arduino.h>
#include <WiFi.h>

#include "PubSubClient.h"

const char *ssid = "#Turin.uz"; // Replace with your Wi-Fi SSID
const char *password = "Turin_2024@!";    // Replace with your Wi-Fi password

const char *mqtt_server =
    "turin.iotserver.uz";   // Replace with your MQTT broker address
const int mqtt_port = 2890; // Replace with your MQTT broker port

const char *mqtt_user = "userTTPU";     // Replace with your MQTT username
const char *mqtt_password = "mqttpass"; // Replace with your MQTT password

const uint8_t buttonPin = 25;
const char *buttonTopic = "ttpu/xudoyberganov/button";
bool lastButtonState = false;

const uint8_t pinRed = 26;
const uint8_t pinGreen = 27;
const uint8_t pinYellow = 12;
const uint8_t pinBlue = 14;
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

void wifi_reconnect();

void mqtt_callback(char* topic, byte* payload, unsigned int length);

void mqtt_reconnect();
void buttoncheck();

void setup() {
  Serial.begin(115200);
  pinMode(buttonPin, INPUT_PULLUP);

  wifi_reconnect();

  mqttClient.setServer(mqtt_server, mqtt_port); // Replace with your MQTT broker address and port
  mqttClient.setCallback(mqtt_callback);
  pinMode(pinRed, OUTPUT);
pinMode(pinGreen, OUTPUT);
pinMode(pinYellow, OUTPUT);
pinMode(pinBlue, OUTPUT);

}

void loop() {
  wifi_reconnect();

  mqtt_reconnect();
  
  mqttClient.loop();

  buttoncheck();
}


void wifi_reconnect() {
  if (WiFi.status() == WL_CONNECTED) {
    return; // Already connected
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    delay(500);
  }
  Serial.println();
  Serial.print("Connected! IP address: ");
  Serial.println(WiFi.localIP());
}

void mqtt_reconnect() {
  if (mqttClient.connected()) {
    return; // Already connected
  }

  Serial.print("Connecting to MQTT broker...");

  String uniqueClientId = "ESP32Client-";
  uniqueClientId +=
      WiFi.macAddress(); // Use MAC address to create a unique client ID

  if (mqttClient.connect(uniqueClientId.c_str(), mqtt_user, mqtt_password)) {
    Serial.println("Connected to MQTT broker!");

    // publish name to ttpu/led
    mqttClient.publish("ttpu/led", "Muhammad");
    mqttClient.subscribe("time/now");
    mqttClient.subscribe("ttpu/xudoyberganov/led");
  } else {

    Serial.print("Failed to connect, rc=");
    Serial.print(mqttClient.state());
    Serial.println(" try again in 5 seconds");
    delay(5000);
  }
}

void mqtt_callback(char* topic, byte* payload, unsigned int length)
{
    String message;
    for (unsigned int i = 0; i < length; i++)
    {
        message += (char)payload[i];
    }

    if (String(topic) == "time/now")
    {
        Serial.print("Current time: ");
        Serial.println(message);
    }

    if (String(topic) == "ttpu/xudoyberganov/led")
    {
        message.toLowerCase();
        message.trim();

        if (message == "redon") digitalWrite(pinRed, HIGH);
        else if (message == "redoff") digitalWrite(pinRed, LOW);
        else if (message == "yellowon") digitalWrite(pinYellow, HIGH);
        else if (message == "yellowoff") digitalWrite(pinYellow, LOW);
        else if (message == "greenon") digitalWrite(pinGreen, HIGH);
        else if (message == "greenoff") digitalWrite(pinGreen, LOW);
        else if (message == "blueon") digitalWrite(pinBlue, HIGH);
        else if (message == "blueoff") digitalWrite(pinBlue, LOW);

        Serial.print("LED command: ");
        Serial.println(message);
    }
}

void buttoncheck(){

 bool currentButtonState = (digitalRead);
  if (currentButtonState != lastButtonState) {
    if (mqttClient.connected()) {
      if (currentButtonState) {
        mqttClient.publish(buttonTopic, "pressed");
        Serial.println("Button: pressed -> published");
      } else {
        mqttClient.publish(buttonTopic, "released");
        Serial.println("Button: released -> published");
      }
    }
    lastButtonState = currentButtonState;
    delay(30); // 30ms debounce to prevent noisy bounce triggers
  }
}