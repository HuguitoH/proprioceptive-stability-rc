#include <Arduino.h>
#include <ESP32Servo.h>

#include "RcChannel.h"
#include "config.h"

// Bench tool: drives the servo and the ESC straight from the receiver through the
// ESP32, with neutral after 40 ms without a pulse (D7). No speed limit: wheels in the air.

namespace {

constexpr uint32_t kLoopPeriodMs = 10;
constexpr uint32_t kReportPeriodMs = 200;

RcChannel steering{config::kSteeringInputPin, config::kRcPulseMinUs,
                   config::kRcPulseMaxUs};
RcChannel throttle{config::kThrottleInputPin, config::kRcPulseMinUs,
                   config::kRcPulseMaxUs};

Servo servo;
Servo esc;

// Smallest and largest width seen since boot. Reset with the RST button.
struct Range {
  uint32_t minUs = UINT32_MAX;
  uint32_t maxUs = 0;

  void update(uint32_t widthUs) {
    if (widthUs < minUs) {
      minUs = widthUs;
    }
    if (widthUs > maxUs) {
      maxUs = widthUs;
    }
  }
};

Range steeringRange;
Range throttleRange;

}  // namespace

void setup() {
  Serial.begin(921600);

  servo.setPeriodHertz(50);
  esc.setPeriodHertz(50);
  servo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  esc.attach(config::kEscPin, config::kEscMinUs, config::kEscMaxUs);
  servo.writeMicroseconds(config::kSteeringCentreUs);
  esc.writeMicroseconds(config::kEscNeutralUs);

  steering.begin();
  throttle.begin();
  delay(config::kEscArmingMs);
}

void loop() {
  const RcChannel::Reading steeringReading = steering.read();
  const RcChannel::Reading throttleReading = throttle.read();

  // Both channels must be fresh (D21).
  const bool linkOk = isLinkUp(steeringReading, throttleReading, config::kLinkTimeoutUs);

  if (linkOk) {
    servo.writeMicroseconds(steeringReading.widthUs);
    esc.writeMicroseconds(throttleReading.widthUs);
  } else {
    servo.writeMicroseconds(config::kSteeringCentreUs);
    esc.writeMicroseconds(config::kEscNeutralUs);
  }

  // The range measures what the pilot sends, so it only counts while the link is up.
  // With the link lost, CH2 reports the receiver's failsafe width instead.
  if (linkOk) {
    steeringRange.update(steeringReading.widthUs);
    throttleRange.update(throttleReading.widthUs);
  }

  static uint32_t lastReportMs = 0;
  const uint32_t nowMs = millis();
  if (nowMs - lastReportMs >= kReportPeriodMs) {
    lastReportMs = nowMs;
    Serial.print("Steering: width=");
    Serial.print(steeringReading.widthUs);
    Serial.print(" period=");
    Serial.println(steeringReading.periodUs);
    Serial.print("Steering range: min=");
    Serial.print(steeringRange.minUs);
    Serial.print(" max=");
    Serial.println(steeringRange.maxUs);
    Serial.print("Steering status=");
    Serial.println(isFresh(steeringReading, config::kLinkTimeoutUs)
                       ? "valid"
                       : "failsafe");
    Serial.print("Throttle: width=");
    Serial.print(throttleReading.widthUs);
    Serial.print(" period=");
    Serial.println(throttleReading.periodUs);
    Serial.print("Throttle range: min=");
    Serial.print(throttleRange.minUs);
    Serial.print(" max=");
    Serial.println(throttleRange.maxUs);
    Serial.print("Throttle status=");
    Serial.println(isFresh(throttleReading, config::kLinkTimeoutUs)
                       ? "valid"
                       : "failsafe");
    Serial.print("Link: ");
    Serial.println(linkOk ? "ok" : "lost");
  }

  delay(kLoopPeriodMs);
}
