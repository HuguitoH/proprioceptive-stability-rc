#pragma once

#include <stdint.h>

namespace core {

struct ImuRaw {
  constexpr ImuRaw(int16_t ax_, int16_t ay_, int16_t az_, int16_t temp_,
                   int16_t gx_, int16_t gy_, int16_t gz_)
      : ax(ax_), ay(ay_), az(az_), temp(temp_), gx(gx_), gy(gy_), gz(gz_) {}

  int16_t ax, ay, az, temp, gx, gy, gz;  // MPU6050 registers, raw counts
};

}  // namespace core
