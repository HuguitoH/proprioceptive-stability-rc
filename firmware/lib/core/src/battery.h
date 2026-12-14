#pragma once

// Traction battery voltage from the ADC reading of the divider tap. Pure logic,
// tested on the laptop.

#include <stdint.h>

namespace core {

// Battery voltage in volts from the millivolts at the divider tap.
// dividerFactor is battery voltage over tap voltage (measured, not nominal).
inline float tractionVolts(uint32_t tapMilliVolts, float dividerFactor) {
  return tapMilliVolts * dividerFactor / 1000.0f;
}

}  // namespace core
