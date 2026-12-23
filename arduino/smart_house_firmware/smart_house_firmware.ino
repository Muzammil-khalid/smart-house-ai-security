/*
  Smart House Security & Automation System
  Researchathon 2026 — Aga Khan Higher Secondary School, Karachi

  Pin map matches the project's wiring diagram exactly:
    D2  - Wire alarm loop      (INPUT_PULLUP; HIGH = cut/tampered)
    D3  - IR Flame sensor DO   (active LOW on most modules)
    D4  - Rain sensor DO       (active LOW on most modules)
    A0  - Rain sensor AO       (analog, graded wetness reading)
    D5  - Piezo Buzzer 1
    D6  - SG90 servo (clothes rack)
    D7  - Piezo Buzzer 2
    D8  - HC-SR04 Echo
    D9  - HC-SR04 Trig

  No water pump / Rail B in this build — the servo is powered
  directly from the Arduino's own 5V and GND pins, same as the
  buzzers and sensors. There's only one power rail now.

  Fire detection no longer drives a pump (there isn't one) — it
  now triggers the same alarm buzzers as an intrusion/tamper event,
  so the flame sensor still produces an audible response.

  Safety logic (alarm, clothes rack) is fully self-contained on this
  board and keeps working even if the laptop/USB link is down. This
  sketch only ADDS a serial telemetry line for the laptop — it
  changes nothing about how the safety responses are decided.
*/

#include <Servo.h>

// ---- Pin definitions ----
#define WIRE_PIN    2   // INPUT_PULLUP
#define FLAME_PIN   3
#define RAIN_PIN    4   // digital (DO) — drives the automation logic
#define RAIN_AO_PIN A0  // analog (AO) — graded reading, telemetry only
#define BUZZER1_PIN 5
#define SERVO_PIN   6
#define BUZZER2_PIN 7
#define ECHO_PIN    8
#define TRIG_PIN    9

// ---- Tunables ----
const int INTRUDER_DISTANCE_CM = 30;   // trigger alarm if closer than this
const unsigned long LOOP_DELAY_MS = 500;

Servo clothesRackServo;

void setup() {
  Serial.begin(9600);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(FLAME_PIN, INPUT);
  pinMode(RAIN_PIN, INPUT);
  pinMode(WIRE_PIN, INPUT_PULLUP);
  pinMode(BUZZER1_PIN, OUTPUT);
  pinMode(BUZZER2_PIN, OUTPUT);

  digitalWrite(BUZZER1_PIN, LOW);
  digitalWrite(BUZZER2_PIN, LOW);

  clothesRackServo.attach(SERVO_PIN);
  clothesRackServo.write(0); // Default position: rack outside
}

long getDistanceCM() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  long duration = pulseIn(ECHO_PIN, HIGH, 30000); // 30ms timeout (~5m max range)
  if (duration == 0) return -1; // no echo received
  return duration * 0.034 / 2;
}

void loop() {
  long distance = getDistanceCM();

  bool fireDetected = (digitalRead(FLAME_PIN) == LOW);  // active LOW
  bool rainDetected  = (digitalRead(RAIN_PIN)  == LOW);  // active LOW — drives the servo/alarm logic below
  int  rainAnalog    = analogRead(RAIN_AO_PIN);          // 0-1023, lower = wetter on most modules; telemetry only
  bool wireCut       = (digitalRead(WIRE_PIN)  == HIGH); // pullup broken = cut
  bool intruder      = (distance > 0 && distance < INTRUDER_DISTANCE_CM);

  // --- Clothes rack automation ---
  clothesRackServo.write(rainDetected ? 90 : 0);

  // --- Alarm: wire tamper, intruder, OR fire — all three ring both buzzers ---
  bool alarmCondition = (wireCut || intruder || fireDetected);
  digitalWrite(BUZZER1_PIN, alarmCondition ? HIGH : LOW);
  digitalWrite(BUZZER2_PIN, alarmCondition ? HIGH : LOW);

  // --- Telemetry for the laptop (informational only) ---
  Serial.print("SENSOR DATA: Dist:");
  Serial.print(distance);
  Serial.print(" Intruder:");
  Serial.print(intruder ? 1 : 0);
  Serial.print(" WireCut:");
  Serial.print(wireCut ? 1 : 0);
  Serial.print(" Fire:");
  Serial.print(fireDetected ? 1 : 0);
  Serial.print(" Rain:");
  Serial.print(rainDetected ? 1 : 0);
  Serial.print(" RainAnalog:");
  Serial.println(rainAnalog);

  delay(LOOP_DELAY_MS);
}
