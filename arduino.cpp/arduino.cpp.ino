#include <WiFi.h>
#include <ESP32Servo.h>

// ===== WiFi Credentials =====
const char* ssid     = "EBORA_WIFI_v1";        
const char* password = "v86exkM-E-yL";  

// ===== Static IP Config =====
IPAddress local_IP(192, 168, 1, 45);   // Static IP
IPAddress gateway(192, 168, 1, 1);     // Router IP
IPAddress subnet(255, 255, 255, 0);    // Subnet mask

// ===== Servo Setup =====
Servo servo;
const int servoPin = 18;

// ===== Buzzer Setup =====
const int buzzerPin = 19;

// ===== Server Setup =====
WiFiServer server(8080);

void setup() {
  Serial.begin(115200);

  // Configure Static IP
  if (!WiFi.config(local_IP, gateway, subnet)) {
    Serial.println("⚠️ Failed to configure static IP");
  }

  // Connect to WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\n✅ Connected to WiFi!");
  Serial.print("📡 ESP32 IP Address: ");
  Serial.println(WiFi.localIP());

  server.begin();

  // Setup servo
  servo.attach(servoPin, 500, 2400); // typical servo range
  servo.write(0);

  // Setup buzzer
  pinMode(buzzerPin, OUTPUT);
  digitalWrite(buzzerPin, LOW);

  // ===== Servo Test Sweep =====
  Serial.println("🔄 Testing servo sweep...");
  servo.write(0);
  delay(1000);
  servo.write(90);
  delay(1000);
  servo.write(135);   // changed from 180 → 135
  delay(1000);
  servo.write(0);
  Serial.println("✅ Servo test complete. Waiting for commands...");
}

void loop() {
  WiFiClient client = server.available();
  if (client) {
    String command = client.readStringUntil('\n');
    command.trim();
    if (command.length() > 0) {
      Serial.println("📥 Received: " + command);
    }

    if (command == "DETECTED") {
      Serial.println("⚠️ DETECTED command recognized. Activating servo + buzzer...");

      // Move Servo
      servo.write(135);   // changed from 180 → 135
      delay(2000);
      servo.write(0);

      // Buzzer beep for 5 seconds
      unsigned long startTime = millis();
      while (millis() - startTime < 5000) {
        digitalWrite(buzzerPin, HIGH);
        delay(100);
        digitalWrite(buzzerPin, LOW);
        delay(100);
      }

      Serial.println("✅ Action complete.");
    }
    client.stop();
  }
}
