#include <Arduino.h>
#include <algorithm>
#include <esp_task_wdt.h>

#include "Actuation.h"
#include "ImuReader.h"
#include "RcChannel.h"
#include "battery.h"
#include "config.h"
#include "drive_command.h"
#include "driveshaft_speed.h"
#include "imu_freshness.h"
#include "HallSensor.h"
#include "Logger.h"
#include "throttle_interlock.h"

// Car firmware, task 2.5. A control task wakes every 10 ms at fixed instants,
// reads the receiver and Hall sensor, takes the latest IMU sample from its reader
// task, decides the command, drives the servo and ESC, and logs one sample per cycle.

namespace {

RcChannel steeringChannel(config::kSteeringInputPin, config::kRcPulseMinUs, config::kRcPulseMaxUs);
RcChannel throttleChannel(config::kThrottleInputPin, config::kRcPulseMinUs, config::kRcPulseMaxUs);
HallSensor hallSensor(config::kHallPin, config::kHallDebounceUs);

constexpr core::ChannelLimits kSteeringLimits{config::kServoMinUs,
                                              config::kServoMaxUs,
                                              config::kSteeringCentreUs};

constexpr core::ChannelLimits kThrottleLimits{config::kThrottleReverseCapUs,
                                              config::kThrottleForwardCapUs,
                                              config::kEscNeutralUs};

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
  bool imuOk = false;
};

ControlStatus controlStatus;
portMUX_TYPE controlStatusMux = portMUX_INITIALIZER_UNLOCKED;

void controlTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  uint32_t previousStartUs = 0;
  uint32_t cycle = 0;
  bool hasPreviousStart = false;
  core::ThrottleInterlock throttleInterlock{config::kEscNeutralUs};
  const esp_err_t watchdogAddResult = esp_task_wdt_add(nullptr);
  bool watchdogSubscribed = watchdogAddResult == ESP_OK;
  if (!watchdogSubscribed) {
    Serial.printf("WARNING: control task watchdog subscription failed (%d).\n",
                  static_cast<int>(watchdogAddResult));
  }

  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kControlPeriodMs));
    const uint32_t nowUs = micros();

    // Sense
    const auto steering = steeringChannel.read();
    const auto throttle = throttleChannel.read();
    const bool linkUp = isLinkUp(steering, throttle, config::kLinkTimeoutUs);
    const core::HallTiming hallTiming = hallSensor.read();
    const uint32_t hallPulses = hallSensor.pulseCount();
    const ImuSnapshot imuSnap = imuReaderLatest();
    const bool imuOk = core::isImuSampleFresh(imuSnap.hasSample, imuSnap.sampleUs,
                                               nowUs, config::kImuMaxSampleAgeUs);
    const core::ImuRaw imuSample =
        imuOk ? imuSnap.raw : core::ImuRaw{0, 0, 0, 0, 0, 0, 0};

    // Decide
    const core::RcInput input{steering.widthUs, throttle.widthUs, linkUp};
    const auto decided = core::decideCommand(input, kSteeringLimits, kThrottleLimits,
                                             config::kThrottleNeutralDeadbandUs);
    const core::ActuatorCommand command{
        decided.steeringUs, throttleInterlock.apply(linkUp, decided.throttleUs)};
    const float driveshaftRevPerS = core::driveshaftRevPerS(hallTiming, config::kHallTimeoutUs);

    // Act
    actuationWrite(command);
    loggerPush(core::LogSample{cycle, nowUs, steering.widthUs, throttle.widthUs, linkUp,
                               command.steeringUs, command.throttleUs, hallPulses,
                               hallTiming.revolutionUs,
                               imuSample, imuOk});
    const uint32_t workUs = micros() - nowUs;

    portENTER_CRITICAL(&controlStatusMux);
    controlStatus.maxWorkUs = std::max(controlStatus.maxWorkUs, workUs);
    controlStatus.lastCommand = command;
    controlStatus.linkUp = linkUp;
    controlStatus.driveshaftRevPerS = driveshaftRevPerS;
    controlStatus.hallPulses = hallPulses;
    controlStatus.imuOk = imuOk;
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
    ++cycle;

    // Feed only after the complete cycle, including Act, has finished.
    if (watchdogSubscribed) {
      esp_task_wdt_reset();
    }

#ifdef WATCHDOG_SELF_TEST
    // Bench only: hang with whatever throttle is applied, to prove the reset stops the motor.
    if (cycle == 2000) {
      for (;;) {}
    }
#endif
  }
}

void printStatus() {
  // controlStatus is written by controlTask on the same core; copy it under its mux.
  portENTER_CRITICAL(&controlStatusMux);
  const auto status = controlStatus;
  controlStatus.maxWorkUs = 0;
  controlStatus.minPeriodUs = UINT32_MAX;
  controlStatus.maxPeriodUs = 0;
  portEXIT_CRITICAL(&controlStatusMux);
  const ImuSnapshot imu = imuReaderLatest();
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
  if (imu.biasReady) {
    Serial.printf("IMU ok=%d errors=%lu bias=(%.1f, %.1f, %.1f) counts restarts=%lu\n",
                  status.imuOk ? 1 : 0,
                  static_cast<unsigned long>(imu.readErrors),
                  imu.bias.x, imu.bias.y, imu.bias.z,
                  static_cast<unsigned long>(imu.biasRestarts));
  } else {
    Serial.printf("IMU ok=%d errors=%lu calibrating restarts=%lu\n",
                  status.imuOk ? 1 : 0,
                  static_cast<unsigned long>(imu.readErrors),
                  static_cast<unsigned long>(imu.biasRestarts));
  }
  Serial.printf("Battery: %.2f V  log: %s  dropped: %lu\n",
                core::tractionVolts(loggerBatteryMv(), config::kTractionDividerFactor),
                loggerFileName(),
                static_cast<unsigned long>(loggerDroppedSamples()));
}

}  // namespace

void setup() {
  Serial.begin(115200);
  if (!imuReaderBegin()) {
    Serial.println("WARNING: IMU unavailable or reader task could not start; continuing without IMU.");
  }

  steeringChannel.begin();
  throttleChannel.begin();
  hallSensor.begin();
  // IMU calibration is already running during ESC arming; control starts afterward.
  if (!actuationInit()) {
    Serial.println("Actuation initialization failed; ESC arming and control startup halted.");
    while (true) {
      delay(1000);
    }
  }

  if (loggerBegin()) {
    Serial.printf("Logging to %s\n", loggerFileName());
  } else {
    Serial.println("WARNING: SD card not available, nothing is being recorded.");
  }

  // The core starts the task watchdog at boot (5 s, watching core 0's idle task).
  // Reconfiguring it in place returned ESP_OK but measured about 7.3 s, so rebuild
  // it. Core 0's idle task stays out: an SD stall can last longer than 1 s.
  const esp_err_t idleRemoved = esp_task_wdt_delete(xTaskGetIdleTaskHandleForCPU(0));
  Serial.printf("WDT delete idle0: %d\n",
                static_cast<int>(idleRemoved));
  const esp_err_t watchdogStopped = esp_task_wdt_deinit();
  Serial.printf("WDT deinit: %d\n", static_cast<int>(watchdogStopped));
  const esp_err_t watchdogStarted =
      esp_task_wdt_init(config::kControlWatchdogTimeoutS, true);
  Serial.printf("WDT init: %d\n", static_cast<int>(watchdogStarted));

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
  if (config::kStatusPrintIntervalMs == 0) {
    delay(1000);
    return;
  }
  printStatus();
  delay(config::kStatusPrintIntervalMs);
}
