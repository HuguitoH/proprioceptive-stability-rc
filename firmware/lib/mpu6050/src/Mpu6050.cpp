#include "Mpu6050.h"


namespace {

// Register map (MPU-6000/6050 register map, rev. 4.2).
constexpr uint8_t kRegConfig = 0x1A;
constexpr uint8_t kRegGyroConfig = 0x1B;
constexpr uint8_t kRegAccelConfig = 0x1C;
constexpr uint8_t kRegAccelXHigh = 0x3B;   // start of the 14-byte burst
constexpr uint8_t kRegPowerMgmt1 = 0x6B;

// Values written by begin().
constexpr uint8_t kWakeWithGyroXClock = 0x01;   // more stable than the internal oscillator
constexpr uint8_t kDlpf44Hz = 0x03;             // below the 50 Hz Nyquist of a 100 Hz loop, provisional until 3.3
constexpr uint8_t kGyro500Dps = 0x08;
constexpr uint8_t kAccel8G = 0x10;

constexpr uint8_t kBurstBytes = 14;

int16_t toInt16(const uint8_t* bytes, size_t offset) {
  const uint16_t value =
      (static_cast<uint16_t>(bytes[offset]) << 8) | bytes[offset + 1];
  return static_cast<int16_t>(value);
}

}  // namespace

Mpu6050::Mpu6050(TwoWire& wire, uint8_t address) : wire_(wire), address_(address) {}

bool Mpu6050::writeRegister(uint8_t reg, uint8_t value) {
  wire_.beginTransmission(address_);
  wire_.write(reg);
  wire_.write(value);
  return wire_.endTransmission() == 0;
}

bool Mpu6050::begin() {
  if (!writeRegister(kRegPowerMgmt1, kWakeWithGyroXClock)) {
    return false;
  }
  // The gyro needs about 30 ms to start after waking (datasheet). 100 ms leaves margin.
  delay(100);
  if (!writeRegister(kRegConfig, kDlpf44Hz)) {
    return false;
  }
  if (!writeRegister(kRegGyroConfig, kGyro500Dps)) {
    return false;
  }
  if (!writeRegister(kRegAccelConfig, kAccel8G)) {
    return false;
  }
  return true;
}

bool Mpu6050::read(Raw& out) {
  wire_.beginTransmission(address_);
  wire_.write(kRegAccelXHigh);
  if (wire_.endTransmission(false) != 0) {
    return false;
  }
  if (wire_.requestFrom(address_, kBurstBytes) != kBurstBytes) {
    return false;
  }

  uint8_t bytes[kBurstBytes];
  for (size_t i = 0; i < kBurstBytes; ++i) {
    const int value = wire_.read();
    if (value < 0) {
      return false;
    }
    bytes[i] = static_cast<uint8_t>(value);
  }

  out.ax = toInt16(bytes, 0);
  out.ay = toInt16(bytes, 2);
  out.az = toInt16(bytes, 4);
  out.temp = toInt16(bytes, 6);
  out.gx = toInt16(bytes, 8);
  out.gy = toInt16(bytes, 10);
  out.gz = toInt16(bytes, 12);

  return true;
}
