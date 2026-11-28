#include <WiFi.h>
#include <PubSubClient.h>
#include "DHT.h"
#include <ESP32Servo.h>

// ---------- Réseau ----------
const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASS = "";
const char* MQTT_SERVER = "broker.hivemq.com";
const int   MQTT_PORT = 1883;
#define BASE "tdia2-chaymae-oumayma/maison"

// ---------- Broches ----------
#define DHTPIN 25
#define DHTTYPE DHT22
#define PIR_PIN 27
#define LDR_PIN 34
#define LED_PIN 26       // lampe salon
#define LED2_PIN 33      // lampe chambre
#define RELAY_PIN 14     // ventilateur
#define SERVO_PIN 13     // porte
#define BUZZER_PIN 12    // alarme

// Mettre true si la luminosité est inversée (100 = sombre au lieu de clair)
const bool LDR_INVERSE = false;

DHT dht(DHTPIN, DHTTYPE);
Servo porte;
WiFiClient espClient;
PubSubClient client(espClient);

unsigned long dernierEnvoi = 0;
const unsigned long INTERVALLE = 2000;
int dernierePresence = -1;
int angleActuel = 0;
bool buzzerActif = false;

// ---------- Publication ----------
void publier(const char* topic, const char* valeur, bool retain = false) {
  client.publish(topic, valeur, retain);
}

// ---------- Réception des commandes ----------
void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  msg.trim();
  msg.toUpperCase();
  String t = String(topic);
  Serial.println("Recu [" + t + "] : " + msg);

  bool on = (msg == "ON");

  if (t == BASE "/salon/lampe1/set") {
    digitalWrite(LED_PIN, on ? HIGH : LOW);
    publier(BASE "/salon/lampe1/state", digitalRead(LED_PIN) ? "ON" : "OFF", true);
  }
  else if (t == BASE "/chambre/lampe1/set") {
    digitalWrite(LED2_PIN, on ? HIGH : LOW);
    publier(BASE "/chambre/lampe1/state", digitalRead(LED2_PIN) ? "ON" : "OFF", true);
  }
  else if (t == BASE "/salon/ventilateur/set") {
    digitalWrite(RELAY_PIN, on ? HIGH : LOW);
    publier(BASE "/salon/ventilateur/state", digitalRead(RELAY_PIN) ? "ON" : "OFF", true);
  }
  else if (t == BASE "/salon/porte/set") {
    angleActuel = constrain(msg.toInt(), 0, 180);
    porte.write(angleActuel);
    publier(BASE "/salon/porte/state", String(angleActuel).c_str(), true);
  }
  else if (t == BASE "/salon/buzzer/set") {
    buzzerActif = on;
    if (on) tone(BUZZER_PIN, 1000); else noTone(BUZZER_PIN);
    publier(BASE "/salon/buzzer/state", buzzerActif ? "ON" : "OFF", true);
  }
}

// ---------- WiFi ----------
void connecterWiFi() {
  Serial.print("Connexion WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(" OK");
}

// ---------- MQTT ----------
void connecterMQTT() {
  while (!client.connected()) {
    Serial.print("Connexion MQTT...");
    // Identifiant fixe + testament : "offline" si l'ESP32 disparait
    if (client.connect("tdia2-chaymae-oumayma-esp32", NULL, NULL,
                       BASE "/salon/status", 0, true, "offline")) {
      Serial.println(" OK");
      client.subscribe(BASE "/salon/lampe1/set");
      client.subscribe(BASE "/chambre/lampe1/set");
      client.subscribe(BASE "/salon/ventilateur/set");
      client.subscribe(BASE "/salon/porte/set");
      client.subscribe(BASE "/salon/buzzer/set");

      // Statut + états réels publiés à la connexion
      publier(BASE "/salon/status", "online", true);
      publier(BASE "/salon/lampe1/state", digitalRead(LED_PIN) ? "ON" : "OFF", true);
      publier(BASE "/chambre/lampe1/state", digitalRead(LED2_PIN) ? "ON" : "OFF", true);
      publier(BASE "/salon/ventilateur/state", digitalRead(RELAY_PIN) ? "ON" : "OFF", true);
      publier(BASE "/salon/porte/state", String(angleActuel).c_str(), true);
      publier(BASE "/salon/buzzer/state", buzzerActif ? "ON" : "OFF", true);
    } else {
      Serial.print(" echec, code=");
      Serial.println(client.state());
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();

  pinMode(PIR_PIN, INPUT);
  pinMode(LED_PIN, OUTPUT);
  pinMode(LED2_PIN, OUTPUT);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(LED_PIN, LOW);
  digitalWrite(LED2_PIN, LOW);
  digitalWrite(RELAY_PIN, LOW);

  porte.attach(SERVO_PIN);
  porte.write(0);

  connecterWiFi();
  client.setServer(MQTT_SERVER, MQTT_PORT);
  client.setKeepAlive(60);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) connecterMQTT();
  client.loop();

  // Présence : publiée à chaque changement
  int presence = digitalRead(PIR_PIN);
  if (presence != dernierePresence) {
    dernierePresence = presence;
    publier(BASE "/salon/presence", presence ? "1" : "0");
  }

  // Mesures : publiées toutes les 2 s, sans retain
  if (millis() - dernierEnvoi >= INTERVALLE) {
    dernierEnvoi = millis();
    publier(BASE "/salon/status", "online", true);

    float h = dht.readHumidity();
    float t = dht.readTemperature();
    int brut = analogRead(LDR_PIN);
    int lumiere = map(brut, 0, 4095, 0, 100);   // 0 à 100
    if (LDR_INVERSE) lumiere = 100 - lumiere;

    if (!isnan(h) && !isnan(t)) {
      publier(BASE "/salon/temperature", String(t, 1).c_str());
      publier(BASE "/salon/humidite", String(h, 0).c_str());
    } else {
      Serial.println("Erreur lecture DHT22");
    }
    publier(BASE "/salon/luminosite", String(lumiere).c_str());

    Serial.printf("T=%.1f H=%.0f Pres=%d Lum=%d (brut %d)\n", t, h, presence, lumiere, brut);
  }
}