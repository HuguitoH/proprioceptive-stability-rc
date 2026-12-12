#include <Arduino.h>
#include <ESP32Servo.h>

#include "config.h"

// Bench tool for task 3.4. Sends the steering servo to an exact pulse width typed
// in the monitor, so each steering photo has a known command. The ESC is never
// attached: without a signal it never arms, so the motor cannot run.

namespace {
Servo steeringServo;

void moveSteeringServo(uint32_t pulseWidth) {
  steeringServo.writeMicroseconds(pulseWidth);
  Serial.printf("steering=%lu us\n", static_cast<unsigned long>(pulseWidth));
}
}  // namespace

void setup() {
  Serial.begin(115200);
  steeringServo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  moveSteeringServo(config::kSteeringCentreUs);
  Serial.println("Steering servo attached. Type a pulse width (in microseconds) to move the servo.");
  Serial.printf("Valid range: %lu - %lu us\n",
                static_cast<unsigned long>(config::kServoMinUs),
                static_cast<unsigned long>(config::kServoMaxUs));
  Serial.println("Example: 1500");
  Serial.println("Press Enter to submit your input.");
  Serial.println();
}

void loop() {
  if (!Serial.available()) {
    return;
  }
  String inputString = Serial.readStringUntil('\n');
  inputString.trim();
  if (inputString.length() == 0) {
    return;  // Ignore empty input
  }
  const long pulseWidth = inputString.toInt();
  if (pulseWidth < static_cast<long>(config::kServoMinUs) ||
      pulseWidth > static_cast<long>(config::kServoMaxUs)) {
    Serial.printf("Rejected: %ld us is outside %lu-%lu us.\n", pulseWidth,
                  static_cast<unsigned long>(config::kServoMinUs),
                  static_cast<unsigned long>(config::kServoMaxUs));
    return;
  }
  moveSteeringServo(static_cast<uint32_t>(pulseWidth));
}
