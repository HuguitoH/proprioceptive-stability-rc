#include <Arduino.h>

#include "config.h"

// Car firmware. Step one of task 2.5: a control task that wakes every 10 ms at fixed
// instants and measures its own period. Sensors, receiver and outputs join it one
// module at a time, so each step can be checked on the car.

namespace {

struct ControlStats {
  uint32_t minUs = UINT32_MAX;
  uint32_t maxUs = 0;
  uint32_t overruns = 0;
  uint32_t samples = 0;
};

ControlStats controlStats;
portMUX_TYPE controlStatsMux = portMUX_INITIALIZER_UNLOCKED;

void controlTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  uint32_t previousStartUs = 0;
  bool hasPreviousStart = false;

  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kControlPeriodMs));
    const uint32_t nowUs = micros();

    if (hasPreviousStart) {
      const uint32_t cycleTimeUs = nowUs - previousStartUs;

      portENTER_CRITICAL(&controlStatsMux);
      if (cycleTimeUs < controlStats.minUs) {
        controlStats.minUs = cycleTimeUs;
      }
      if (cycleTimeUs > controlStats.maxUs) {
        controlStats.maxUs = cycleTimeUs;
      }
      if (cycleTimeUs > config::kControlOverrunThresholdUs) {
        controlStats.overruns++;
      }
      controlStats.samples++;
      portEXIT_CRITICAL(&controlStatsMux);
    }

    previousStartUs = nowUs;
    hasPreviousStart = true;
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);

  const BaseType_t taskCreated = xTaskCreatePinnedToCore(
      controlTask, "Control", config::kControlTaskStackBytes, nullptr,
      config::kControlTaskPriority, nullptr, config::kControlCore);
  if (taskCreated != pdPASS) {
    Serial.println("Failed to create control task; halting.");
    while (true) {
      delay(1000);
    }
  }
}

void loop() {
  static uint32_t lastReportMs = 0;
  const uint32_t nowMs = millis();
  if (nowMs - lastReportMs < 1000) {
    return;
  }
  lastReportMs = nowMs;

  ControlStats snapshot;
  portENTER_CRITICAL(&controlStatsMux);
  snapshot = controlStats;
  portEXIT_CRITICAL(&controlStatsMux);

  Serial.println("Control task stats");
  if (snapshot.samples == 0) {
    Serial.println("No complete cycles measured yet.");
    return;
  }
  Serial.printf("Period min: %lu us, max: %lu us, overruns: %lu / %lu\n",
                static_cast<unsigned long>(snapshot.minUs),
                static_cast<unsigned long>(snapshot.maxUs),
                static_cast<unsigned long>(snapshot.overruns),
                static_cast<unsigned long>(snapshot.samples));
}
