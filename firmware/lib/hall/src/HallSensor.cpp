#include "HallSensor.h"

HallSensor::HallSensor(int pin, uint32_t debounceUs) : pin_(pin), debounceUs_(debounceUs) {}

void HallSensor::begin() {
  pinMode(pin_, INPUT);  // external 10k pull-up to 3V3 (D19)
  attachInterruptArg(digitalPinToInterrupt(pin_), onPulse, this, FALLING);
}

void IRAM_ATTR HallSensor::onPulse(void* self) {
  auto* sensor = static_cast<HallSensor*>(self);
  const uint32_t nowUs = micros();
  portENTER_CRITICAL_ISR(&sensor->mux_);

  if (sensor->count_ > 0 && nowUs - sensor->pulseUs_[0] < sensor->debounceUs_) {
    portEXIT_CRITICAL_ISR(&sensor->mux_);
    return;
  }

  sensor->pulseUs_[2] = sensor->pulseUs_[1];
  sensor->pulseUs_[1] = sensor->pulseUs_[0];
  sensor->pulseUs_[0] = nowUs;
  

  sensor->count_++;

  portEXIT_CRITICAL_ISR(&sensor->mux_);
}

core::HallTiming HallSensor::read() const {
  portENTER_CRITICAL(&mux_);
  const uint32_t newestUs = pulseUs_[0];
  const uint32_t oldestUs = pulseUs_[2];
  const uint32_t count = count_;
  portEXIT_CRITICAL(&mux_);
  // micros() after the copy: taken before, a pulse arriving in between would be
  // newer than "now" and the subtraction would wrap to a huge value.
  const uint32_t nowUs = micros();
  return core::HallTiming{newestUs - oldestUs, nowUs - newestUs, count >= 3};
}

uint32_t HallSensor::pulseCount() const {
  portENTER_CRITICAL(&mux_);
  const uint32_t count = count_;
  portEXIT_CRITICAL(&mux_);
  return count;
}
