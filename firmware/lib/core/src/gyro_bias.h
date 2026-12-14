#pragma once

// Gyroscope bias estimated at startup with the car still (D22). Pure logic on raw
// counts, tested on the laptop. Sums are kept in exact integers, and only the final
// mean is a float, because the bias is known to about 0.1 count.

#include <stdint.h>

namespace core {

// Bias of each axis in raw counts, to subtract from the raw readings.
struct GyroBias {
  constexpr GyroBias(float x_, float y_, float z_) : x(x_), y(y_), z(z_) {}
  float x;
  float y;
  float z;
};

// Collects windows of samples until one shows no motion, then keeps its mean.
class GyroBiasCalibrator {
 public:
  constexpr GyroBiasCalibrator(uint32_t windowSamples, uint32_t maxStdCounts)
      : window_(windowSamples), maxStd_(maxStdCounts) {}

  // Adds one sample. Ignored once the bias is ready. Returns ready().
  bool add(int16_t gx, int16_t gy, int16_t gz) {
    if (ready_) {
      return true;
    }
    x_.sum += gx;
    x_.sumSquares += static_cast<int64_t>(gx) * gx;
    y_.sum += gy;
    y_.sumSquares += static_cast<int64_t>(gy) * gy;
    z_.sum += gz;
    z_.sumSquares += static_cast<int64_t>(gz) * gz;
    count_++;

    if (count_ < window_) {
      return false;
    }
    
    if (isStill(x_) && isStill(y_) && isStill(z_)) {
      bias_ = GyroBias(mean(x_), mean(y_), mean(z_));
      ready_ = true;
    } else {
      restarts_++;
    }

    x_ = Axis{};
    y_ = Axis{};
    z_ = Axis{};
    count_ = 0;

    return ready_;
  }

  bool ready() const { return ready_; }
  GyroBias bias() const { return bias_; }  // meaningful only when ready()
  uint32_t restarts() const { return restarts_; }  // windows discarded for motion

 private:
  struct Axis {
    int64_t sum = 0;
    int64_t sumSquares = 0;
  };

  // std <= max, written as N * sum(x^2) - sum(x)^2 <= N^2 * max^2 to stay in integers.
  bool isStill(const Axis& a) const {
    const int64_t n = count_;
    const int64_t spread = n * a.sumSquares - a.sum * a.sum;
    const int64_t max = maxStd_;
    return spread <= n * n * max * max;
  }

  float mean(const Axis& a) const {
    return static_cast<float>(static_cast<double>(a.sum) / count_);
  }

  uint32_t window_;
  uint32_t maxStd_;
  Axis x_{}, y_{}, z_{};
  uint32_t count_ = 0;
  uint32_t restarts_ = 0;
  bool ready_ = false;
  GyroBias bias_{0.0f, 0.0f, 0.0f};
};

}  // namespace core
