#pragma once

// Decides what the actuators receive from the receiver input. Pure logic, so the
// safety rules that will grow here (task 2.7) are tested on the laptop first.

#include <stdint.h>
#include <algorithm>

namespace core {

// Limits of one actuator channel. safeUs is where the actuator goes when there
// is no valid command: steering centre or throttle neutral.
// Requires minUs <= maxUs and safeUs within them.
struct ChannelLimits {
  uint32_t minUs;
  uint32_t maxUs;
  uint32_t safeUs;
};

struct RcInput {
  uint32_t steeringUs;
  uint32_t throttleUs;
  bool linkUp;
};

struct ActuatorCommand {
  uint32_t steeringUs;
  uint32_t throttleUs;
};

// Startup is handled by the same path as a lost link: until the first valid
// pulses arrive, linkUp is false and the actuators stay safe (D21).
inline ActuatorCommand decideCommand(const RcInput& input,
                                     const ChannelLimits& steering,
                                     const ChannelLimits& throttle) {
  if (!input.linkUp) {
    return {steering.safeUs, throttle.safeUs};
  }
  return {
    std::clamp(input.steeringUs, steering.minUs, steering.maxUs),
    std::clamp(input.throttleUs, throttle.minUs, throttle.maxUs),
  };
}

}  // namespace core
