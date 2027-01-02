#include <Arduino.h>
#include <ESP32Servo.h>

#include "config.h"

// Bench tool for task 3.4. Sends the steering servo to an exact pulse width typed
// in the monitor, so each steering photo has a known command. The ESC is never
// attached: without a signal it never arms, so the motor cannot run.

namespace {
constexpr size_t kMaxInputLength = 4;

Servo steeringServo;
// Collect until Enter; readStringUntil() can return partial input on timeout.
char inputBuffer[kMaxInputLength + 1]{};
size_t inputLength = 0;
bool inputTooLong = false;

void moveSteeringServo(uint32_t pulseWidth) {
  steeringServo.writeMicroseconds(pulseWidth);
  Serial.printf("steering=%lu us\n", static_cast<unsigned long>(pulseWidth));
}

void handleLine(const String& line) {
  if (line.length() == 0) {
    return;
  }

  for (size_t i = 0; i < line.length(); ++i) {
    if (!isDigit(line[i])) {
      Serial.println("Rejected: not a number.");
      return;
    }
  }

  const long pulseWidth = line.toInt();
  if (pulseWidth < static_cast<long>(config::kServoMinUs) ||
      pulseWidth > static_cast<long>(config::kServoMaxUs)) {
    Serial.printf("Rejected: %ld us is outside %lu-%lu us.\n", pulseWidth,
                  static_cast<unsigned long>(config::kServoMinUs),
                  static_cast<unsigned long>(config::kServoMaxUs));
    return;
  }
  moveSteeringServo(static_cast<uint32_t>(pulseWidth));
}
}  // namespace

void setup() {
  Serial.begin(115200);
  // D28: attach() resets the timer to 10 bits, so set the width after it and
  // rewrite the pulse immediately because setTimerWidth() rescales it wrongly.
  steeringServo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  steeringServo.setTimerWidth(config::kPwmTimerWidthBits);
  moveSteeringServo(config::kSteeringCentreUs);
  const int timerWidth = steeringServo.readTimerWidth();
  if (timerWidth != config::kPwmTimerWidthBits) {
    steeringServo.detach();
    Serial.printf("ERROR: PWM timer width is %d bits; required %d bits. Probe halted.\n",
                  timerWidth, config::kPwmTimerWidthBits);
    while (true) {
      delay(1000);
    }
  }

  Serial.printf("Steering servo attached with %d-bit PWM. Type a pulse width (in microseconds) to move the servo.\n",
                timerWidth);
  Serial.printf("Valid range: %lu - %lu us\n",
                static_cast<unsigned long>(config::kServoMinUs),
                static_cast<unsigned long>(config::kServoMaxUs));
  Serial.println("Example: 1500");
  Serial.println("Press Enter to submit your input.");
  Serial.println();
}

void loop() {
  while (Serial.available() > 0) {
    const char character = static_cast<char>(Serial.read());
    if (character == '\r') {
      continue;
    }
    if (character == '\n') {
      if (inputTooLong) {
        Serial.println("Rejected: input line is too long.");
      } else {
        inputBuffer[inputLength] = '\0';
        handleLine(String(inputBuffer));
      }
      inputLength = 0;
      inputTooLong = false;
      continue;
    }
    if (inputTooLong) {
      continue;
    }
    if (character == '\b' || character == '\x7f') {
      if (inputLength > 0) {
        --inputLength;
      }
      continue;
    }
    if (inputLength == kMaxInputLength) {
      inputTooLong = true;
      continue;
    }
    inputBuffer[inputLength++] = character;
  }
}
