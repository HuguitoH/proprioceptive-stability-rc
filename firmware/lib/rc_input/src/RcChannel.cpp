
#include "RcChannel.h"

RcChannel::RcChannel(int pin, uint32_t minUs, uint32_t maxUs)
    : pin_(pin), minUs_(minUs), maxUs_(maxUs) {}

void RcChannel::begin() {
  pinMode(pin_, INPUT_PULLDOWN);
  attachInterruptArg(pin_, onEdge, this, CHANGE);
}

void IRAM_ATTR RcChannel::onEdge(void* self) {
  RcChannel* channel = static_cast<RcChannel*>(self);
  portENTER_CRITICAL_ISR(&channel->mux_);
  const uint32_t now = micros();

  if (digitalRead(channel->pin_) == HIGH) {
    if (channel->hasRise_) {
      channel->periodUs_ = now - channel->riseUs_;
    }
    channel->riseUs_ = now;
    channel->hasRise_ = true;
  } else if (channel->hasRise_) {
    const uint32_t widthUs = now - channel->riseUs_;
    if (widthUs >= channel->minUs_ && widthUs <= channel->maxUs_) {
      channel->widthUs_ = widthUs;
      channel->updatedUs_ = now;
      channel->hasPulse_ = true;
    }
  }

  portEXIT_CRITICAL_ISR(&channel->mux_);
}

RcChannel::Reading RcChannel::read() const {
  portENTER_CRITICAL(&mux_);
  const uint32_t now = micros();

  Reading reading{};
  reading.widthUs = widthUs_;
  reading.periodUs = periodUs_;
  reading.hasPulse = hasPulse_;
  reading.ageUs = reading.hasPulse ? now - updatedUs_ : UINT32_MAX;

  portEXIT_CRITICAL(&mux_);
  return reading;
}

bool isFresh(const RcChannel::Reading& reading, uint32_t timeoutUs) {
  return reading.hasPulse && reading.ageUs <= timeoutUs;
}

bool isLinkUp(const RcChannel::Reading& steering,
              const RcChannel::Reading& throttle, uint32_t timeoutUs) {
  return isFresh(steering, timeoutUs) && isFresh(throttle, timeoutUs);
}
