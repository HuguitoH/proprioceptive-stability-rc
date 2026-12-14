#include <Arduino.h>
#include <algorithm>

#include "Actuation.h"
#include "RcChannel.h"
#include "config.h"
#include "drive_command.h"
#include "driveshaft_speed.h"
#include "HallSensor.h"

// Car firmware, task 2.5. A control task wakes every 10 ms at fixed instants,
// reads the receiver, decides the command and drives the servo and ESC. It also
// measures its own period and work time. Sensors join it one module at a time.

namespace {

RcChannel steeringChannel(config::kSteeringInputPin, config::kRcPulseMinUs, config::kRcPulseMaxUs);
RcChannel throttleChannel(config::kThrottleInputPin, config::kRcPulseMinUs, config::kRcPulseMaxUs);
HallSensor hallSensor(config::kHallPin, config::kHallDebounceUs);

constexpr core::ChannelLimits kSteeringLimits{config::kServoMinUs, config::kServoMaxUs, config::kSteeringCentreUs};
constexpr core::ChannelLimits kThrottleLimits{config::kEscMinUs, config::kEscMaxUs, config::kEscNeutralUs};

struct ControlStatus {
  uint32_t minPeriodUs = UINT32_MAX;
  uint32_t maxPeriodUs = 0;
  uint32_t overruns = 0;
  uint32_t samples = 0;
  uint32_t maxWorkUs = 0;
  core::ActuatorCommand lastCommand{config::kSteeringCentreUs, config::kEscNeutralUs};
  bool linkUp = false;
  float driveshaftRevPerS = 0.0f;
  uint32_t hallPulses = 0;
};

ControlStatus controlStatus;
portMUX_TYPE controlStatusMux = portMUX_INITIALIZER_UNLOCKED;

void controlTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  uint32_t previousStartUs = 0;
  bool hasPreviousStart = false;

  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kControlPeriodMs));
    const uint32_t nowUs = micros();

    const auto steering = steeringChannel.read();
    const auto throttle = throttleChannel.read();
    const bool linkUp = isLinkUp(steering, throttle, config::kLinkTimeoutUs);
    const core::RcInput input{steering.widthUs, throttle.widthUs, linkUp};
    const auto command = core::decideCommand(input, kSteeringLimits, kThrottleLimits);

    const core::HallTiming hallTiming = hallSensor.read();
    const float driveshaftRevPerS =
        core::driveshaftRevPerS(hallTiming, config::kHallTimeoutUs);
    const uint32_t hallPulses = hallSensor.pulseCount();

    actuationWrite(command);
    const uint32_t workUs = micros() - nowUs;

    portENTER_CRITICAL(&controlStatusMux);
    controlStatus.maxWorkUs = std::max(controlStatus.maxWorkUs, workUs);
    controlStatus.lastCommand = command;
    controlStatus.linkUp = linkUp;
    controlStatus.driveshaftRevPerS = driveshaftRevPerS;
    controlStatus.hallPulses = hallPulses;
    if (hasPreviousStart) {
      const uint32_t periodUs = nowUs - previousStartUs;
      controlStatus.minPeriodUs = std::min(controlStatus.minPeriodUs, periodUs);
      controlStatus.maxPeriodUs = std::max(controlStatus.maxPeriodUs, periodUs);
      if (periodUs > config::kControlOverrunThresholdUs) {
        ++controlStatus.overruns;
      }
      ++controlStatus.samples;
    }
    portEXIT_CRITICAL(&controlStatusMux);

    previousStartUs = nowUs;
    hasPreviousStart = true;
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);
  steeringChannel.begin();
  throttleChannel.begin();
  hallSensor.begin();
  // Arming happens here, before the task exists, so no throttle command can
  // reach the ESC until it is armed.
  actuationInit();

  const BaseType_t taskCreated = xTaskCreatePinnedToCore(
      controlTask, "control", config::kControlTaskStackBytes, nullptr,
      config::kControlTaskPriority, nullptr, config::kControlCore);
  if (taskCreated != pdPASS) {
    Serial.println("Failed to create control task; halting.");
    while (true) {
      delay(1000);
    }
  }
}

void loop() {
  portENTER_CRITICAL(&controlStatusMux);
  const auto status = controlStatus;
  portEXIT_CRITICAL(&controlStatusMux);
  if (status.samples == 0) {
    Serial.println("No complete cycles measured yet.");
  } else {
    Serial.printf("Control: min %lu us  max %lu us  overruns %lu  samples %lu  work max %lu us\n",
                  static_cast<unsigned long>(status.minPeriodUs),
                  static_cast<unsigned long>(status.maxPeriodUs),
                  static_cast<unsigned long>(status.overruns),
                  static_cast<unsigned long>(status.samples),
                  static_cast<unsigned long>(status.maxWorkUs));
  }
  Serial.printf("Link: %s  steering: %lu us  throttle: %lu us\n",
                status.linkUp ? "up" : "lost",
                static_cast<unsigned long>(status.lastCommand.steeringUs),
                static_cast<unsigned long>(status.lastCommand.throttleUs));
  Serial.printf("Hall: %.2f rev/s  pulses: %lu\n", status.driveshaftRevPerS,
                static_cast<unsigned long>(status.hallPulses));
  delay(1000);
}
