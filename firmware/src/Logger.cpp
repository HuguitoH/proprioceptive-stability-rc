#include "Logger.h"

#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include <esp_system.h>

#include "Mpu6050.h"
#include "config.h"

namespace {

QueueHandle_t queue = nullptr;
File file;
bool recording = false;
char fileName[16] = "";
uint32_t droppedSamples = 0;
portMUX_TYPE droppedMux = portMUX_INITIALIZER_UNLOCKED;
// A 32-bit aligned write is atomic on the ESP32, so loop() can read it directly.
volatile uint32_t batteryMv = 0;

// First free /log_NNNN.csv, so a new power-up never overwrites an earlier run.
bool openNextFile() {
  for (int n = 1; n <= 9999; ++n) {
    snprintf(fileName, sizeof(fileName), "/log_%04d.csv", n);
    if (!SD.exists(fileName)) {
      file = SD.open(fileName, FILE_WRITE);
      if (!file) {
        fileName[0] = '\0';
      }
      return static_cast<bool>(file);
    }
  }
  fileName[0] = '\0';
  return false;
}

void writeHeader() {
  file.printf("# car firmware %s, built %s %s\n", FIRMWARE_VERSION, __DATE__, __TIME__);
  file.printf("# pwm timer %d bit\n", config::kPwmTimerWidthBits);
  // Why the chip last started (1 power-on, 4 panic, 6 task watchdog, 9 brownout).
  file.printf("# reset reason %d\n", static_cast<int>(esp_reset_reason()));
  file.printf("# throttle us: reverse cap %lu, forward cap %lu, neutral %lu, deadband %lu\n",
              static_cast<unsigned long>(config::kThrottleReverseCapUs),
              static_cast<unsigned long>(config::kThrottleForwardCapUs),
              static_cast<unsigned long>(config::kEscNeutralUs),
              static_cast<unsigned long>(config::kThrottleNeutralDeadbandUs));
  file.printf("# control period %lu ms, battery every %lu ms, flush every %lu ms\n",
              static_cast<unsigned long>(config::kControlPeriodMs),
              static_cast<unsigned long>(config::kBatteryReadIntervalMs),
              static_cast<unsigned long>(config::kLogFlushIntervalMs));
  file.printf("# traction divider factor %.3f (battery_mv is raw, at the tap)\n",
              config::kTractionDividerFactor);
  file.printf("# imu: gyro %.1f LSB per deg/s, accel %.0f LSB per g, "
              "DLPF accel %lu Hz, gyro %lu Hz\n",
              Mpu6050::kGyroLsbPerDegS, Mpu6050::kAccelLsbPerG,
              static_cast<unsigned long>(Mpu6050::kDlpfAccelHz),
              static_cast<unsigned long>(Mpu6050::kDlpfGyroHz));
  file.println(core::kLogHeader);
}

void loggerTask(void*) {
  char line[core::kLogLineMaxBytes];
  uint32_t lastFlushMs = millis();
  uint32_t lastBatteryMs = 0;
  core::LogSample sample{0, 0, 0, 0, false, 0, 0, 0, 0,
                         core::ImuRaw{0, 0, 0, 0, 0, 0, 0}, false};

  for (;;) {
    if (millis() - lastBatteryMs >= config::kBatteryReadIntervalMs) {
      batteryMv = analogReadMilliVolts(config::kTractionVoltagePin);
      lastBatteryMs = millis();
    }

    // Wait at most 100 ms, so the battery and the flush keep going with an empty queue.
    if (xQueueReceive(queue, &sample, pdMS_TO_TICKS(100)) == pdTRUE && recording) {
      if (core::formatLogLine(sample, batteryMv, line, sizeof(line)) != -1) {
        file.println(line);
      }
    }

    if (recording && millis() - lastFlushMs >= config::kLogFlushIntervalMs) {
      file.flush();
      lastFlushMs = millis();
    }
  }
}

}  // namespace

bool loggerBegin() {
  queue = xQueueCreate(config::kLogQueueLength, sizeof(core::LogSample));
  if (!queue) {
    return false;
  }

  SPI.begin(config::kSdCardSckPin, config::kSdCardMisoPin, config::kSdCardMosiPin,
            config::kSdCardCsPin);
  recording = SD.begin(config::kSdCardCsPin, SPI, config::kSdSpiHz) && openNextFile();
  if (recording) {
    writeHeader();
  }

  const BaseType_t created = xTaskCreatePinnedToCore(
      loggerTask, "logger", config::kLoggerTaskStackBytes, nullptr,
      config::kLoggerTaskPriority, nullptr, config::kLoggerCore);
  if (created != pdPASS) {
    recording = false;
    return false;
  }

  return recording;
}

void loggerPush(const core::LogSample& sample) {
  if (!queue) {
    return;
  }
  if (xQueueSend(queue, &sample, 0) != pdTRUE) {
    portENTER_CRITICAL(&droppedMux);
    ++droppedSamples;
    portEXIT_CRITICAL(&droppedMux);
  }
}

uint32_t loggerDroppedSamples() {
  portENTER_CRITICAL(&droppedMux);
  const uint32_t dropped = droppedSamples;
  portEXIT_CRITICAL(&droppedMux);
  return dropped;
}

uint32_t loggerBatteryMv() { return batteryMv; }
const char* loggerFileName() { return fileName; }
