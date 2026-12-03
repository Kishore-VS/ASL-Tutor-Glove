/*
  ASL Tutor Glove — Arduino Sketch
  ==================================
  5 Flex Sensors (one per finger) + MPU6050
  Sends 12-value CSV every 100ms:
    THUMB, INDEX, MIDDLE, RING, PINKY, AX, AY, AZ, GX, GY, GZ, TEMP

  Wiring:
    Thumb  flex → A0   (voltage divider: 3.3V → flex → A0 → 10kΩ → GND)
    Index  flex → A1
    Middle flex → A2
    Ring   flex → A3
    Pinky  flex → A4
    MPU6050      → SDA/SCL (I2C)
    Vibration    → D9 (PWM)
*/

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

Adafruit_MPU6050 mpu;

// ── Flex sensor pins ─────────────────────────────────────────────────────────
#define THUMB_PIN   A0
#define INDEX_PIN   A1
#define MIDDLE_PIN  A2
#define RING_PIN    A3
#define PINKY_PIN   A4

// ── Vibration motor ──────────────────────────────────────────────────────────
#define VIB_PIN     9

void setup() {
  Serial.begin(115200);
  pinMode(VIB_PIN, OUTPUT);
  delay(1000);

  Wire.begin();

  if (!mpu.begin(0x68, &Wire)) {
    Serial.println("ERROR:MPU6050_NOT_FOUND");
    while (1) delay(10);
  }

  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  Serial.println("READY");
}

void loop() {
  // ── Read 5 flex sensors ─────────────────────────────────────────────────
  int thumb  = analogRead(THUMB_PIN);
  int index  = analogRead(INDEX_PIN);
  int middle = analogRead(MIDDLE_PIN);
  int ring   = analogRead(RING_PIN);
  int pinky  = analogRead(PINKY_PIN);

  // ── Read MPU6050 ────────────────────────────────────────────────────────
  sensors_event_t accel, gyro, temp;
  mpu.getEvent(&accel, &gyro, &temp);

  // ── Vibration command from Python ────────────────────────────────────────
  // s = short buzz (correct sign)
  // l = long buzz  (wrong sign)
  // t = triple buzz (level up)
  if (Serial.available()) {
    char cmd = Serial.read();
    if (cmd == 's') {
      analogWrite(VIB_PIN, 200); delay(150); analogWrite(VIB_PIN, 0);
    } else if (cmd == 'l') {
      analogWrite(VIB_PIN, 180); delay(400); analogWrite(VIB_PIN, 0);
    } else if (cmd == 't') {
      for (int i = 0; i < 3; i++) {
        analogWrite(VIB_PIN, 200); delay(100);
        analogWrite(VIB_PIN, 0);  delay(80);
      }
    }
  }

  // ── Send 12-value CSV line ───────────────────────────────────────────────
  // Format: THUMB,INDEX,MIDDLE,RING,PINKY,AX,AY,AZ,GX,GY,GZ,TEMP
  Serial.print(thumb);   Serial.print(",");
  Serial.print(index);   Serial.print(",");
  Serial.print(middle);  Serial.print(",");
  Serial.print(ring);    Serial.print(",");
  Serial.print(pinky);   Serial.print(",");
  Serial.print(accel.acceleration.x, 3); Serial.print(",");
  Serial.print(accel.acceleration.y, 3); Serial.print(",");
  Serial.print(accel.acceleration.z, 3); Serial.print(",");
  Serial.print(gyro.gyro.x, 4);          Serial.print(",");
  Serial.print(gyro.gyro.y, 4);          Serial.print(",");
  Serial.print(gyro.gyro.z, 4);          Serial.print(",");
  Serial.println(temp.temperature, 2);

  delay(100);
}
