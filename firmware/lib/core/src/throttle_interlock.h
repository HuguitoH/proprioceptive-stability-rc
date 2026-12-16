#pragma once

#include <stdint.h>

namespace core {

// After startup or a lost link, throttle stays at neutral until the pilot has
// released the trigger once. Without it, a watchdog reset or a returning link
// with the trigger held could jump straight to that throttle.
class ThrottleInterlock {
 public:
  explicit constexpr ThrottleInterlock(uint32_t neutralUs) : neutralUs_(neutralUs) {}

  // throttleUs is the command after the deadband, so neutral is an exact value.
  // Returns the throttle to send.
  uint32_t apply(bool linkUp, uint32_t throttleUs) {
    if (!linkUp) {
      armed_ = false;
      return neutralUs_;
    }

    if (!armed_) {
      if (throttleUs != neutralUs_) {
        return neutralUs_;
      }
      armed_ = true;
    }

    return throttleUs;
  }

  bool armed() const { return armed_; }

 private:
  uint32_t neutralUs_;
  bool armed_ = false;
};

}  // namespace core
