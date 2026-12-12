#include "Actuation.h"

#include <Arduino.h>
#include <ESP32Servo.h>

#include "config.h"

namespace {
Servo steeringServo;
Servo esc;
}  // namespace

void actuationInit() {
  // The limits in attach() are the last line of defence: the library clamps any
  // value outside them, even one that never went through core::decideCommand.
  steeringServo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  esc.attach(config::kEscPin, config::kEscMinUs, config::kEscMaxUs);

  steeringServo.writeMicroseconds(config::kSteeringCentreUs);
  esc.writeMicroseconds(config::kEscNeutralUs);
  delay(config::kEscArmingMs);
}

void actuationWrite(const core::ActuatorCommand& command) {
  steeringServo.writeMicroseconds(command.steeringUs);
  esc.writeMicroseconds(command.throttleUs);
}
