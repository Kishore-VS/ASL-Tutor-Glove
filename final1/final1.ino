void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("Flex Sensor Test");
}

void loop() {
  int flexValue = analogRead(A0);

  Serial.print("Flex Value: ");
  Serial.println(flexValue);

  delay(200);
}