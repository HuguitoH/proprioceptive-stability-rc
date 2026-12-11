#include <Arduino.h>
#include <Wire.h>

#include "Mpu6050.h"
#include "config.h"

// Bench tool: samples the IMU at the control rate and streams raw counts as CSV over
// USB, for the Allan variance (task 3.2). Sampling and printing run in separate tasks so
// a slow print never delays a sample.

namespace {

constexpr uint32_t kI2cClockHz = 400000;          // about 0.4 ms per 14-byte burst
constexpr uint32_t kSamplingTaskStackBytes = 4096;
constexpr UBaseType_t kQueueLength = 100;         // 1 s of samples, about 2.4 KB
constexpr uint32_t kStatsReportPeriodMs = 10000;

struct Sample {
  uint32_t seq;      // one per cycle, so any missing sample leaves a gap
  uint32_t timeUs;
  Mpu6050::Raw raw;
};

Mpu6050 imu{Wire};
QueueHandle_t samples = nullptr;

// Written by the sampling task, read by loop(), so they go through a critical section.
uint32_t readErrors = 0;
uint32_t droppedSamples = 0;
portMUX_TYPE statsMux = portMUX_INITIALIZER_UNLOCKED;

void countError(uint32_t& counter) {
  portENTER_CRITICAL(&statsMux);
  counter++;
  portEXIT_CRITICAL(&statsMux);
}

// Same period, priority and core as the car's control task, so the IMU is sampled the
// way the firmware will sample it.
void samplingTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  uint32_t sequence = 0;

  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kControlPeriodMs));
    const uint32_t timeUs = micros();
    const uint32_t seq = ++sequence;

    Sample sample{};
    if (!imu.read(sample.raw)) {
      countError(readErrors);
      continue;
    }
    sample.seq = seq;
    sample.timeUs = timeUs;

    // Never block here: waiting for the printer would miss the next sample deadline.
    if (xQueueSend(samples, &sample, 0) != pdTRUE) {
      countError(droppedSamples);
    }
  }
}

[[noreturn]] void halt(const char* message) {
  Serial.println(message);
  while (true) {
    delay(1000);
  }
}

void printSample(const Sample& s) {
  Serial.printf("%lu,%lu,%d,%d,%d,%d,%d,%d,%d\n",
                static_cast<unsigned long>(s.seq), static_cast<unsigned long>(s.timeUs),
                s.raw.ax, s.raw.ay, s.raw.az, s.raw.temp, s.raw.gx, s.raw.gy, s.raw.gz);
}

}  // namespace

void setup() {
  Serial.begin(921600);

  Wire.begin(config::kImuSdaPin, config::kImuSclPin);
  Wire.setClock(kI2cClockHz);
  if (!imu.begin()) {
    halt("# Failed to initialise the IMU");
  }

  samples = xQueueCreate(kQueueLength, sizeof(Sample));
  if (samples == nullptr) {
    halt("# Failed to create the sample queue");
  }

  const BaseType_t taskCreated = xTaskCreatePinnedToCore(
      samplingTask, "Sampling", kSamplingTaskStackBytes, nullptr,
      config::kControlTaskPriority, nullptr, config::kControlCore);
  if (taskCreated != pdPASS) {
    halt("# Failed to create the sampling task");
  }

  // How the data was taken, written into the file itself.
  Serial.printf("# imu_logger: MPU6050 raw counts every %lu ms\n",
                static_cast<unsigned long>(config::kControlPeriodMs));
  Serial.println("# dlpf=44Hz gyro=500dps (65.5 LSB per deg/s) accel=8g (4096 LSB per g)");
  Serial.println("seq,t_us,ax,ay,az,temp,gx,gy,gz");
}

void loop() {
  Sample sample{};
  if (xQueueReceive(samples, &sample, pdMS_TO_TICKS(100)) == pdTRUE) {
    printSample(sample);
  }

  static uint32_t lastReportMs = 0;
  const uint32_t nowMs = millis();
  if (nowMs - lastReportMs < kStatsReportPeriodMs) {
    return;
  }
  lastReportMs = nowMs;

  portENTER_CRITICAL(&statsMux);
  const uint32_t errors = readErrors;
  const uint32_t dropped = droppedSamples;
  portEXIT_CRITICAL(&statsMux);
  Serial.printf("# readErrors=%lu droppedSamples=%lu\n",
                static_cast<unsigned long>(errors), static_cast<unsigned long>(dropped));
}
