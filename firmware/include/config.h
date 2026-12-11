#pragma once

// Hardware wiring and calibration of this vehicle, in one place.
// Every module reads its constants from here, so a pin or a limit is never
// defined twice (it was duplicated in Control and Actuation before).

namespace config {

// Pins (D20)
// Receiver inputs
constexpr int kSteeringInputPin = 7;
constexpr int kThrottleInputPin = 15;

// Outputs to the servo and the ESC
constexpr int kServoPin = 6;
constexpr int kEscPin   = 5;

// Sensors
constexpr int kImuSdaPin = 17;
constexpr int kImuSclPin = 18;
constexpr int kHallPin   = 4;  // D19
// ADC1: ADC2 stops working when WiFi is on (D12).
constexpr int kTractionVoltagePin = 8;

// microSD (SPI)
constexpr int kSdCardCsPin   = 10;
constexpr int kSdCardMosiPin = 11;
constexpr int kSdCardSckPin  = 12;
constexpr int kSdCardMisoPin = 13;

// Hall sensor on the driveshaft
constexpr int kMagnetsOnShaft = 2;
// Pulses closer than this are switch bounce.
constexpr unsigned long kHallDebounceUs = 2000;

// Steering servo (degrees as written to the servo)
constexpr int kSteerCentre = 90;
constexpr int kSteerLeft   = 145;   // mechanical limit
constexpr int kSteerRight  = 35;    // mechanical limit

// ESC
constexpr int kMotorNeutral = 90;
constexpr unsigned long kEscArmingMs = 3000;

// Telemetry
constexpr int kTelemetryPort = 8080;

} // namespace config
