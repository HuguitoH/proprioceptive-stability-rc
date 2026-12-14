#pragma once

#include <stdint.h>

#include "gyro_bias.h"
#include "imu_raw.h"

struct ImuSnapshot {
  core::ImuRaw raw{0, 0, 0, 0, 0, 0, 0};  // last successful burst; zero before the first
  uint32_t sampleUs = 0;                    // micros() when that burst finished
  bool hasSample = false;
  uint32_t readErrors = 0;
  bool biasReady = false;
  core::GyroBias bias{0.0f, 0.0f, 0.0f};
  uint32_t biasRestarts = 0;
};

// Initializes the I2C bus and IMU, then starts the periodic reader task.
// Returns false if the sensor is unavailable or the task cannot be created.
bool imuReaderBegin();

// Returns a synchronized copy; never waits for I2C.
ImuSnapshot imuReaderLatest();
