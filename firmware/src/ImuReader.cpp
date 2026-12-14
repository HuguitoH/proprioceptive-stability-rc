#include "ImuReader.h"

#include <Arduino.h>
#include <Wire.h>

#include "Mpu6050.h"
#include "config.h"

namespace {

Mpu6050 imu{Wire};
core::GyroBiasCalibrator gyroCalibrator{config::kGyroCalibrationSamples,
                                        config::kGyroStillnessMaxStdCounts};
ImuSnapshot latest;
portMUX_TYPE imuMux = portMUX_INITIALIZER_UNLOCKED;

core::ImuRaw toImuRaw(const Mpu6050::Raw& raw) {
  return {raw.ax, raw.ay, raw.az, raw.temp, raw.gx, raw.gy, raw.gz};
}

void imuTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kImuPeriodMs));

    Mpu6050::Raw raw{};
    const bool ok = imu.read(raw);
    const uint32_t sampleUs = micros();
    if (ok && !gyroCalibrator.ready()) {
      gyroCalibrator.add(raw.gx, raw.gy, raw.gz);
    }

    const bool biasReady = gyroCalibrator.ready();
    const core::GyroBias bias = gyroCalibrator.bias();
    const uint32_t biasRestarts = gyroCalibrator.restarts();

    portENTER_CRITICAL(&imuMux);
    if (ok) {
      latest.raw = toImuRaw(raw);
      latest.sampleUs = sampleUs;
      latest.hasSample = true;
    } else {
      ++latest.readErrors;
    }
    latest.biasReady = biasReady;
    latest.bias = bias;
    latest.biasRestarts = biasRestarts;
    portEXIT_CRITICAL(&imuMux);
  }
}

}  // namespace

bool imuReaderBegin() {
  Wire.begin(config::kImuSdaPin, config::kImuSclPin, 400000);
  Wire.setTimeOut(config::kImuI2cTimeoutMs);
  if (!imu.begin()) {
    return false;
  }

  const BaseType_t created = xTaskCreatePinnedToCore(
      imuTask, "imu", config::kImuTaskStackBytes, nullptr,
      config::kImuTaskPriority, nullptr, config::kImuCore);
  return created == pdPASS;
}

ImuSnapshot imuReaderLatest() {
  portENTER_CRITICAL(&imuMux);
  const ImuSnapshot snapshot = latest;
  portEXIT_CRITICAL(&imuMux);
  return snapshot;
}
