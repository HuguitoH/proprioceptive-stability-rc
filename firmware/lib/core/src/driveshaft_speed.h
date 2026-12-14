#pragma once

// Driveshaft speed from the Hall timing. Pure logic, tested on the laptop.
// Speed comes from the time of a full turn (two consecutive periods), which is
// exact even if the two magnets are not 180 deg apart.

#include <stdint.h>

namespace core {

struct HallTiming {
  constexpr HallTiming(uint32_t revolution, uint32_t sinceLast, bool hasRev)
      : revolutionUs(revolution), sinceLastPulseUs(sinceLast), hasRevolution(hasRev) {}

  uint32_t revolutionUs;      // time between pulse n and pulse n-2
  uint32_t sinceLastPulseUs;  // time since the most recent pulse
  bool hasRevolution;         // false until three pulses have been seen
};

// Revolutions per second of the driveshaft. Zero before the first full turn and
// when no pulse has arrived for longer than timeoutUs (the car is stopped).
inline float driveshaftRevPerS(const HallTiming& timing, uint32_t timeoutUs) {
  
  if (!timing.hasRevolution || timing.revolutionUs == 0) {
    return 0.0f;
  }
  if (timing.sinceLastPulseUs > timeoutUs) {
    return 0.0f;
  }
  return 1e6f / timing.revolutionUs;
}

}  // namespace core
