#include "Actuation.h"

#include <Arduino.h>
#include <ESP32Servo.h>

#include "config.h"

namespace {
Servo steeringServo;
Servo esc;
}  // namespace

bool actuationInit() {
  // The limits in attach() are the last line of defence: the library clamps any
  // value outside them, even one that never went through core::decideCommand.
  steeringServo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  steeringServo.setTimerWidth(config::kPwmTimerWidthBits);
  steeringServo.writeMicroseconds(config::kSteeringCentreUs);

  esc.attach(config::kEscPin, config::kEscMinUs, config::kEscMaxUs);
  esc.setTimerWidth(config::kPwmTimerWidthBits);
  esc.writeMicroseconds(config::kEscNeutralUs);

  const int steeringTimerWidth = steeringServo.readTimerWidth();
  const int escTimerWidth = esc.readTimerWidth();
  if (steeringTimerWidth != config::kPwmTimerWidthBits ||
      escTimerWidth != config::kPwmTimerWidthBits) {
    Serial.printf("ERROR: PWM timer width mismatch: servo=%d, ESC=%d, required=%d bits.\n",
                  steeringTimerWidth, escTimerWidth, config::kPwmTimerWidthBits);
    return false;
  }

  delay(config::kEscArmingMs);
  return true;
}

void actuationWrite(const core::ActuatorCommand& command) {
  steeringServo.writeMicroseconds(command.steeringUs);
  esc.writeMicroseconds(command.throttleUs);
}
