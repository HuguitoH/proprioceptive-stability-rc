#pragma once

// Decides what the actuators receive from the receiver input. Pure logic, so the
// safety rules that will grow here (task 2.7) are tested on the laptop first.

#include <stdint.h>
#include <algorithm>

namespace core {

// Every value type here has a constructor that takes all its fields, so a
// forgotten field is a compile error instead of a silent zero.

// Limits of one actuator channel. safeUs is where the actuator goes when there
// is no valid command: steering centre or throttle neutral.
// Requires minUs <= maxUs and safeUs within them.
struct ChannelLimits {
  constexpr ChannelLimits(uint32_t min, uint32_t max, uint32_t safe)
      : minUs(min), maxUs(max), safeUs(safe) {}

  uint32_t minUs;
  uint32_t maxUs;
  uint32_t safeUs;
};

struct RcInput {
  constexpr RcInput(uint32_t steering, uint32_t throttle, bool link)
      : steeringUs(steering), throttleUs(throttle), linkUp(link) {}

  uint32_t steeringUs;
  uint32_t throttleUs;
  bool linkUp;
};

struct ActuatorCommand {
  constexpr ActuatorCommand(uint32_t steering, uint32_t throttle)
      : steeringUs(steering), throttleUs(throttle) {}

  uint32_t steeringUs;
  uint32_t throttleUs;
};

// Throttle widths within deadbandUs of neutral (inclusive) become exactly
// neutral, so a released trigger never leaves the motor creeping.
inline uint32_t applyNeutralDeadband(uint32_t widthUs, uint32_t neutralUs,
                                     uint32_t deadbandUs) {
  const uint32_t distance =
      widthUs >= neutralUs ? widthUs - neutralUs : neutralUs - widthUs;
  return distance <= deadbandUs ? neutralUs : widthUs;
}

// Startup is handled by the same path as a lost link: until the first valid
// pulses arrive, linkUp is false and the actuators stay safe (D21).
inline ActuatorCommand decideCommand(const RcInput& input,
                                     const ChannelLimits& steering,
                                     const ChannelLimits& throttle,
                                     uint32_t throttleDeadbandUs) {
  if (!input.linkUp) {
    return {steering.safeUs, throttle.safeUs};
  }
  const uint32_t throttleUs =
      std::clamp(input.throttleUs, throttle.minUs, throttle.maxUs);
  return {
    std::clamp(input.steeringUs, steering.minUs, steering.maxUs),
    applyNeutralDeadband(throttleUs, throttle.safeUs, throttleDeadbandUs),
  };
}

}  // namespace core
