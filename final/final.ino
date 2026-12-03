#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

Adafruit_MPU6050 mpu;

// Three flex sensors
#define FLEX1_PIN A0
#define FLEX2_PIN A1
#define FLEX3_PIN A2
#define FLEX4_PIN A3
#define FLEX5_PIN A4

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Start I2C
  Wire.begin();

  Serial.println("MPU6050 + 3 FLEX SENSOR TEST");
  Serial.println();

  // Initialize MPU6050
  if (!mpu.begin(0x68, &Wire)) {
    Serial.println("MPU6050 NOT FOUND!");
    while (1) {
      delay(10);
    }
  }

  Serial.println("MPU6050 FOUND!");

  // MPU6050 configuration
  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);

  Serial.println("MPU6050 initialized successfully.");
  Serial.println();
}

void loop() {

  // -------------------------
  // Read 3 Flex Sensors
  // -------------------------
  int flex1 = analogRead(FLEX1_PIN);
  int flex2 = analogRead(FLEX2_PIN);
  int flex3 = analogRead(FLEX3_PIN);
  int flex4 = analogRead(FLEX4_PIN);
  int flex5 = analogRead(FLEX5_PIN);

  // -------------------------
  // Read MPU6050
  // -------------------------
  sensors_event_t accel, gyro, temp;
  mpu.getEvent(&accel, &gyro, &temp);

  // -------------------------
  // Print Flex Sensors
  // -------------------------
  Serial.print("FLEX1: ");
  Serial.print(flex1);

  Serial.print(" | FLEX2: ");
  Serial.print(flex2);

  Serial.print(" | FLEX3: ");
  Serial.print(flex3);

  Serial.print(" | FLEX4: ");
  Serial.print(flex4);

  Serial.print(" | FLEX5: ");
  Serial.print(flex5);

  // -------------------------
  // Accelerometer
  // -------------------------
  Serial.print(" | ACC X: ");
  Serial.print(accel.acceleration.x);

  Serial.print(" Y: ");
  Serial.print(accel.acceleration.y);

  Serial.print(" Z: ");
  Serial.print(accel.acceleration.z);

  // -------------------------
  // Gyroscope
  // -------------------------
  Serial.print(" | GYRO X: ");
  Serial.print(gyro.gyro.x);

  Serial.print(" Y: ");
  Serial.print(gyro.gyro.y);

  Serial.print(" Z: ");
  Serial.print(gyro.gyro.z);

  // -------------------------
  // Temperature
  // -------------------------
  Serial.print(" | TEMP: ");
  Serial.print(temp.temperature);

  Serial.println(" C");

  delay(200);
}