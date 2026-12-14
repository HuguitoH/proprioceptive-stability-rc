#pragma once

#include <Arduino.h>

#include "driveshaft_speed.h"

// Hall sensor on the driveshaft (D19). The interrupt keeps the times of the last
// three pulses, read() hands out a consistent copy for core::driveshaftRevPerS.
class HallSensor {
 public:
  HallSensor(int pin, uint32_t debounceUs);
  void begin();
  core::HallTiming read() const;
  uint32_t pulseCount() const;  // total pulses, for the roll-out (task 3.1)

 private:
  static void IRAM_ATTR onPulse(void* self);

  int pin_;
  uint32_t debounceUs_;
  volatile uint32_t pulseUs_[3] = {};  // [0] most recent
  volatile uint32_t count_ = 0;
  mutable portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;
};
