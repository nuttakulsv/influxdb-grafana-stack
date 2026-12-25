// ESP32 + DHT22 -> MQTT ทุก 10 วินาที
// ไลบรารี: PubSubClient (Nick O'Leary), DHT sensor library (Adafruit)
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

const char* WIFI_NAME = "ชื่อ WiFi";
const char* WIFI_PASSWORD = "รหัส WiFi";
const char* SERVER = "192.168.1.10";      // เครื่องที่รัน docker compose
const char* MQTT_PASSWORD = "...";        // MQTT_SENSOR_PASSWORD ใน .env
const char* TOPIC = "sensors/บ้าน/esp32-1"; // sensors/<สถานที่>/<ชื่ออุปกรณ์> ห้ามซ้ำกัน

DHT dht(4, DHT22);  // ขา GPIO 4
WiFiClient wifi;
PubSubClient mqtt(wifi);
unsigned long lastSent = 0;

void setup() {
  Serial.begin(115200);
  dht.begin();
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);  // ESP32 ต่อใหม่เองเมื่อหลุด
  mqtt.setServer(SERVER, 1883);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    delay(500);
    return;
  }
  if (!mqtt.connected()) {
    if (!mqtt.connect(TOPIC, "sensor", MQTT_PASSWORD)) {
      Serial.printf("ต่อ MQTT ไม่ได้ (%d)\n", mqtt.state());  // 5 = รหัสผ่านผิด
      delay(5000);
      return;
    }
    Serial.println("ต่อ MQTT แล้ว");
  }
  mqtt.loop();

  if (millis() - lastSent < 10000) return;
  lastSent = millis();
  float t = dht.readTemperature(), h = dht.readHumidity();
  if (isnan(t) || isnan(h)) {
    Serial.println("อ่านเซนเซอร์ไม่ได้ เช็กสายที่ขา 4");
    return;
  }
  char json[64];
  snprintf(json, sizeof json, "{\"temperature\": %.1f, \"humidity\": %.1f}", t, h);
  mqtt.publish(TOPIC, json);
  Serial.println(json);
}
