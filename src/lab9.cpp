#include <Arduino.h>
#include <WiFi.h>
#include "PubSubClient.h"

const char *ssid = "#Turin.uz"; 
const char *password = "Turin_2024@!"; 

const char *mqttServer = "turin.iotserver.uz";
const int mqttPort = 2890;
const char *mqttUser = "userTTPU";
const char *mqttPassword = "mqttpass";

const char *partnerSurname = "shavkatov"; // Replace with your partner's surname
const bool isTeamA = true;

const uint8_t buttonPin = 25;
const uint8_t pinRed = 26;
const uint8_t pinGreen = 27;
const uint8_t pinYellow = 12;
const uint8_t pinBlue = 14;

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

String ownButtonTopic;
String partnerButtonTopic;
bool lastButtonState = false;
int ledStep = 0;

void wifiReconnect();
void mqttReconnect();
void mqttCallback(char *topic, byte *payload, unsigned int length);
void buttonCheck();
void setLedStep(int step);

void setup()
{
  Serial.begin(115200);

  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(pinRed, OUTPUT);
  pinMode(pinGreen, OUTPUT);
  pinMode(pinYellow, OUTPUT);
  pinMode(pinBlue, OUTPUT);

  setLedStep(0);

  if (isTeamA)
  {
    ownButtonTopic = "ttpu/msod/button";
    partnerButtonTopic = "ttpu/" + String(partnerSurname) + "/button";
  }
  else
  {
    ownButtonTopic = "ttpu/" + String(partnerSurname) + "/button";
    partnerButtonTopic = "ttpu/shavkatov/button";
  }

  wifiReconnect();

  mqttClient.setServer(mqttServer, mqttPort);
  mqttClient.setCallback(mqttCallback);
}

void loop()
{
  wifiReconnect();
  mqttReconnect();
  mqttClient.loop();
  buttonCheck();
}

void wifiReconnect()
{
  if (WiFi.status() == WL_CONNECTED)
  {
    return;
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED)
  {
    Serial.print(".");
    delay(500);
  }

  Serial.println();
  Serial.print("Connected! IP address: ");
  Serial.println(WiFi.localIP());
}

void mqttReconnect()
{
  if (mqttClient.connected())
  {
    return;
  }

  Serial.print("Connecting to MQTT broker...");

  String clientId = "ESP32-Lab9-";
  clientId += WiFi.macAddress();

  if (mqttClient.connect(clientId.c_str(), mqttUser, mqttPassword))
  {
    Serial.println("Connected!");
    mqttClient.subscribe(partnerButtonTopic.c_str());
  }
  else
  {
    Serial.print("Failed, rc=");
    Serial.print(mqttClient.state());
    Serial.println(". Try again in 5 seconds");
    delay(5000);
  }
}

void mqttCallback(char *topic, byte *payload, unsigned int length)
{
  String message;
  for (unsigned int i = 0; i < length; i++)
  {
    message += (char)payload[i];
  }

  message.trim();
  message.toLowerCase();

  if (String(topic) == partnerButtonTopic && message == "pressed")
  {
    ledStep++;
    if (ledStep > 5)
    {
      ledStep = 0;
    }

    setLedStep(ledStep);
  }
}

void buttonCheck()
{
  bool currentButtonState = digitalRead(buttonPin);
  if (currentButtonState != lastButtonState)
  {
    delay(30);

    
     if (mqttClient.connected())
      {
        if (currentButtonState)
        {
          mqttClient.publish(ownButtonTopic.c_str(), "pressed");
          Serial.println("Button pressed");
        }
        else
        {
          mqttClient.publish(ownButtonTopic.c_str(), "released");
        }
      }

      lastButtonState = currentButtonState;
    }
  }

void setLedStep(int step)
{
  digitalWrite(pinRed, LOW);
  digitalWrite(pinGreen, LOW);
  digitalWrite(pinYellow, LOW);
  digitalWrite(pinBlue, LOW);

  if (step == 1)
  {
    digitalWrite(pinRed, HIGH);
  }
  else if (step == 2)
  {
    digitalWrite(pinGreen, HIGH);
  }
  else if (step == 3)
  {
    digitalWrite(pinBlue, HIGH);
  }
  else if (step == 4)
  {
    digitalWrite(pinYellow, HIGH);
  }
}