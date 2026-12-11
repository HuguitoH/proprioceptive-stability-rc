#pragma once

#include <Arduino.h>

// One RC receiver channel, measured with pin interrupts (#9). Safe to read from any task.
class RcChannel {
 public:
  struct Reading {
    uint32_t widthUs;
    uint32_t ageUs;
    uint32_t periodUs;
    bool hasPulse;
  };

  // Widths outside [minUs, maxUs] are glitches and are ignored.
  RcChannel(int pin, uint32_t minUs, uint32_t maxUs);
  void begin();            // input mode with pull-down, and the interrupt
  Reading read() const;    // a consistent copy

 private:
  static void IRAM_ATTR onEdge(void* self);   // the same handler for every channel

  const int pin_;
  const uint32_t minUs_;
  const uint32_t maxUs_;
  volatile uint32_t riseUs_ = 0;
  volatile uint32_t widthUs_ = 0;
  volatile uint32_t updatedUs_ = 0;
  volatile uint32_t periodUs_ = 0;
  volatile bool hasRise_ = false;
  volatile bool hasPulse_ = false;
  mutable portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;
};

// True if the reading arrived within timeoutUs (D7).
bool isFresh(const RcChannel::Reading& reading, uint32_t timeoutUs);

// The link is up only if both channels are fresh, because the receiver keeps CH2 at
// its own failsafe value when the link drops (D21).
bool isLinkUp(const RcChannel::Reading& steering, const RcChannel::Reading& throttle,
              uint32_t timeoutUs);
