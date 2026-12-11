#include <Arduino.h>
#include <ESP32Servo.h>

#include "config.h"

// Bench tool: drives the servo and the ESC straight from the receiver through the
// ESP32, with neutral after 40 ms without a pulse (D7). No speed limit: wheels in the air.

namespace {

constexpr uint32_t kLoopPeriodMs = 10;
constexpr uint32_t kReportPeriodMs = 200;

// What the interrupt of one channel shares with the loop.
struct Channel {
  int pin;
  volatile uint32_t riseUs = 0;
  volatile uint32_t widthUs = 0;
  volatile uint32_t updatedUs = 0;
  volatile uint32_t periodUs = 0;
  volatile bool hasRise = false;
  volatile bool hasPulse = false;
};

Channel steering{config::kSteeringInputPin};
Channel throttle{config::kThrottleInputPin};

portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;

void IRAM_ATTR onEdge(Channel& channel) {
  portENTER_CRITICAL_ISR(&mux);
  const uint32_t now = micros();
  if (digitalRead(channel.pin) == HIGH) {
    if (channel.hasRise) {
      channel.periodUs = now - channel.riseUs;
    }
    channel.riseUs = now;
    channel.hasRise = true;
  } else if (channel.hasRise) {
    const uint32_t widthUs = now - channel.riseUs;
    if (widthUs >= config::kRcPulseMinUs &&
        widthUs <= config::kRcPulseMaxUs) {
      channel.widthUs = widthUs;
      channel.updatedUs = now;
      channel.hasPulse = true;
    }
  }
  portEXIT_CRITICAL_ISR(&mux);
}

void IRAM_ATTR onSteeringEdge() { onEdge(steering); }
void IRAM_ATTR onThrottleEdge() { onEdge(throttle); }

// A consistent copy of one channel, taken by the loop.
struct Reading {
  uint32_t widthUs;
  uint32_t ageUs;
  uint32_t periodUs;
  bool hasPulse;
};

Reading read(const Channel& channel) {
  portENTER_CRITICAL(&mux);
  const uint32_t now = micros();
  Reading reading{};
  reading.widthUs = channel.widthUs;
  reading.periodUs = channel.periodUs;
  reading.hasPulse = channel.hasPulse;
  reading.ageUs = reading.hasPulse ? now - channel.updatedUs : UINT32_MAX;
  portEXIT_CRITICAL(&mux);
  return reading;
}

bool isFresh(const Reading& reading) {
  return reading.hasPulse && reading.ageUs <= config::kLinkTimeoutUs;
}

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

  pinMode(steering.pin, INPUT_PULLDOWN);
  pinMode(throttle.pin, INPUT_PULLDOWN);

  servo.setPeriodHertz(50);
  esc.setPeriodHertz(50);
  servo.attach(config::kServoPin, config::kServoMinUs, config::kServoMaxUs);
  esc.attach(config::kEscPin, config::kEscMinUs, config::kEscMaxUs);
  servo.writeMicroseconds(config::kSteeringCentreUs);
  esc.writeMicroseconds(config::kEscNeutralUs);

  attachInterrupt(digitalPinToInterrupt(steering.pin), onSteeringEdge, CHANGE);
  attachInterrupt(digitalPinToInterrupt(throttle.pin), onThrottleEdge, CHANGE);
  delay(config::kEscArmingMs);
}

void loop() {
  const Reading steeringReading = read(steering);
  const Reading throttleReading = read(throttle);

  // CH1 stops when the link drops, but the receiver keeps CH2 at its own
  // failsafe value (about 1504 us), so the link is judged on both channels.
  const bool linkOk = isFresh(steeringReading) && isFresh(throttleReading);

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
    Serial.println(isFresh(steeringReading) ? "valid" : "failsafe");
    Serial.print("Throttle: width=");
    Serial.print(throttleReading.widthUs);
    Serial.print(" period=");
    Serial.println(throttleReading.periodUs);
    Serial.print("Throttle range: min=");
    Serial.print(throttleRange.minUs);
    Serial.print(" max=");
    Serial.println(throttleRange.maxUs);
    Serial.print("Throttle status=");
    Serial.println(isFresh(throttleReading) ? "valid" : "failsafe");
    Serial.print("Link: ");
    Serial.println(linkOk ? "ok" : "lost");
  }

  delay(kLoopPeriodMs);
}
