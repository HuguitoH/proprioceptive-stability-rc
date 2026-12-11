#pragma once

#include <Arduino.h>
#include <Wire.h>

// Minimal MPU6050 driver: raw counts from one burst read, so every field comes from
// the same instant. Units and calibration belong to the caller.
class Mpu6050 {
 public:
  struct Raw {
    int16_t ax, ay, az;
    int16_t temp;
    int16_t gx, gy, gz;
  };

  explicit Mpu6050(TwoWire& wire, uint8_t address = 0x68);
  bool begin();             // wake it up and set ranges and filter, false if absent
  bool read(Raw& out);      // one 14-byte burst from 0x3B, false on a bus error

 private:
  bool writeRegister(uint8_t reg, uint8_t value);
  TwoWire& wire_;
  const uint8_t address_;
};
