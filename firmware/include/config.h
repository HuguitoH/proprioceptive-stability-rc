#pragma once

#include <stdint.h>

// Hardware wiring and calibration of this vehicle, in one place.
// Every module reads its constants from here, so a pin or a limit is never
// defined twice.

namespace config {

// - Pins (D20)
// Receiver inputs
constexpr int kSteeringInputPin = 7;
constexpr int kThrottleInputPin = 15;

// Outputs to the servo and the ESC
constexpr int kServoPin = 6;
constexpr int kEscPin   = 5;

// Sensors
constexpr int kImuSdaPin = 17;
constexpr int kImuSclPin = 18;
// Asked of the I2C driver, but on this core it does not bound a hung bus:
// 14 Dec, a pulled SDA stalled one call 1.43 s, then about 7 ms per failed read.
// The separate reader task (D25) is what keeps the control loop safe.
constexpr uint16_t kImuI2cTimeoutMs = 2;
constexpr uint32_t kImuPeriodMs = 10;  // same rate as the control loop
// Normal age is at most about 11 ms with both tasks at 10 ms. One missed read
// gives about 21 ms. 25 ms tolerates a single miss and flags anything worse.
constexpr uint32_t kImuMaxSampleAgeUs = 25'000;
// 4096 bytes for the I2C driver and gyro-calibration call stack.
constexpr uint32_t kImuTaskStackBytes = 4096;
// Below control priority 5: a hung I2C bus can never delay a control cycle.
constexpr uint32_t kImuTaskPriority = 4;
// Same core as control, so its higher priority preempts the IMU task.
constexpr int kImuCore = 1;
constexpr int kHallPin   = 4;  // D19
// ADC1: ADC2 stops working when WiFi is on (D12).
constexpr int kTractionVoltagePin = 8;

// microSD (SPI)
constexpr int kSdCardCsPin   = 10;
constexpr int kSdCardMosiPin = 11;
constexpr int kSdCardSckPin  = 12;
constexpr int kSdCardMisoPin = 13;

// - Control loop
constexpr uint32_t kControlPeriodMs = 10;  // 100 Hz
// 10,500 us is halfway between the 10 ms target and a full extra 1 ms tick.
// That filters normal microsecond jitter while flagging a cycle delayed a tick.
constexpr uint32_t kControlOverrunThresholdUs = 10'500;

// ESP-IDF FreeRTOS stack depth is in bytes. Priority 5 runs ahead of Arduino's
// loop task (priority 1), keeping control work independent of telemetry prints.
constexpr uint32_t kControlTaskStackBytes = 4096;
constexpr uint32_t kControlTaskPriority = 5;
// Core 0 handles system and WiFi work, so the periodic control task runs on core 1.
constexpr int kControlCore = 1;
// Task watchdog on the control task (D8). This core counts the timeout in whole
// seconds, so a hang keeps the last pulse for up to 1 s, then the reset stops the
// pulses and setup() re-arms the ESC at neutral.
constexpr uint32_t kControlWatchdogTimeoutS = 1;

// - Receiver
// #9: measured widths were about 1000 to 2031 us. The wider 900 to 2100 us window
// accepts normal variation and rejects glitches.
constexpr uint32_t kRcPulseMinUs = 900;
constexpr uint32_t kRcPulseMaxUs = 2100;

// D7, #9: frames arrive every 16 ms and none were lost in 10 min at 5 m.
// 40 ms tolerates one lost frame and still stops the car quickly.
constexpr uint32_t kLinkTimeoutUs = 40'000;

// - PWM outputs (servo and ESC)
// D28: ESP32Servo defaults to a 10-bit timer, so every width was rounded down to
// a 19.5 us step and the ESC and the servo saw only a few distinct widths (room
// session, 16 Dec). In the air, 1581 and 1583 us gave 2.8 and 4.4 m/s. The S3
// allows 14 bits, about 1.22 us per step. It must be set after attach(), because
// attach() resets the width to the library default.
constexpr int kPwmTimerWidthBits = 14;

// - Steering servo
// Range the receiver sends at full stick, measured with rc_passthrough on 11 Dec.
// The left end has no contact with the mechanical stops (D23).
constexpr uint32_t kServoMinUs = 999;
// Lowered from 2026 (D27). Past about 1975 us the right wheel, the inner one,
// binds under drive torque and slows the car by 10 to 25 % (logs 0010 to 0018,
// 15 Dec). The turning radius at this limit matches the left side at full lock
// (0.89 and 0.90 m, room session 16 Dec, at the old 10-bit resolution), so no
// usable lock is lost.
constexpr uint32_t kServoMaxUs = 1950;
constexpr uint32_t kSteeringCentreUs = 1509;  // measured with rc_passthrough, 11 Dec

// - ESC
// Full trigger travel, measured with rc_passthrough on 11 Dec.
constexpr uint32_t kEscMinUs = 970;
constexpr uint32_t kEscMaxUs = 1965;
constexpr uint32_t kEscNeutralUs = 1462;      // measured with rc_passthrough, 11 Dec
constexpr unsigned long kEscArmingMs = 3000;
// A released trigger gives 1462 to 1467 us plus receiver jitter. Anything this
// close to neutral is sent as exact neutral, so the motor never creeps.
constexpr uint32_t kThrottleNeutralDeadbandUs = 25;
// Throttle caps: a test and safety limit, not a measurement. The full trigger
// travel stays in kEscMinUs and kEscMaxUs because the ESC driver needs it.
// With the cap, full trigger sends exactly this width, so the cap is also the
// fixed pulse of a speed run (3.5). It is set per run. The room session on
// 16 Dec used 1570 to 1610 us at the old 10-bit resolution (D28), so those runs
// saw only a few distinct widths. The runs are repeated in the hallway at 14 bits.
constexpr uint32_t kThrottleForwardCapUs = 1570;
// Reverse is only used to move the car back to the start mark, so it gets a
// low cap instead of the full travel.
constexpr uint32_t kThrottleReverseCapUs = 1300;

// - Traction battery (Zeee)
// Voltage divider: 100k at the battery tap, 33k to GND (D12). Its ratio alone is
// 4.396 (11 Dec, #8), but the ESP32 ADC reads about 5.6% high on this divider.
// End-to-end factor from two points, multimeter at the battery against the ADC
// reading: 6.41 V at 1538 mV (14 Dec) and 8.52 V at 2050 mV (14 Dec). A single
// gain fits both within 0.011 V, so no offset is needed.
constexpr float kTractionDividerFactor = 4.161f;

// - Hall sensor on the driveshaft
constexpr int kMagnetsOnShaft = 2;
// Pulses closer than this are switch bounce.
constexpr uint32_t kHallDebounceUs = 2000;
// No pulse for this long means the driveshaft is stopped. Sets the slowest
// measurable speed: one pulse every 250 ms.
constexpr uint32_t kHallTimeoutUs = 250'000;

// - SD logger (task 2.6)
// 2 s of samples: an SD stall that long loses nothing.
constexpr uint32_t kLogQueueLength = 200;
// snprintf and the SD and FAT code need more stack than the control task.
constexpr uint32_t kLoggerTaskStackBytes = 8192;
// Below the control task (5) and above Arduino's loop (1).
constexpr uint32_t kLoggerTaskPriority = 2;
constexpr int kLoggerCore = 0;
// At most this much data is lost if the power is cut.
constexpr uint32_t kLogFlushIntervalMs = 1000;
// Battery read at 10 Hz in the logger task: in the control task the ADC delayed
// some cycles by about 450 us (14 Dec).
constexpr uint32_t kBatteryReadIntervalMs = 100;
// Conservative SPI clock for the Dupont wires to the SD module.
constexpr uint32_t kSdSpiHz = 10'000'000;

// - Serial monitor
// Status lines for bench work only. Printing runs on core 1 with the control task
// and delays about 1 cycle start in 1000 by roughly 490 us (D24). 0 turns it off
// for test runs: the SD log has everything.
constexpr uint32_t kStatusPrintIntervalMs = 0;

// - IMU gyroscope bias (D22)
// 5 s at 100 Hz with the car still. Beyond that, the Allan curve improves the
// bias estimate by less than the thermal drift of the first minutes.
constexpr uint32_t kGyroCalibrationSamples = 500;
// Static noise is about 3 counts (0.04 deg/s, nights 1 and 2). 15 counts is five
// times that: noise alone never exceeds it, and any real motion (1 deg/s is 65
// counts) does.
constexpr uint32_t kGyroStillnessMaxStdCounts = 15;

// - Telemetry
constexpr int kTelemetryPort = 8080;

}  // namespace config
