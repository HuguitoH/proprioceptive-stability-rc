#pragma once

#include <stdint.h>

namespace core {

// A sample remains fresh through the inclusive maxAgeUs boundary.
inline bool isImuSampleFresh(bool hasSample, uint32_t sampleUs, uint32_t nowUs,
                             uint32_t maxAgeUs) {
  if (!hasSample) {
    return false;
  }
  const uint32_t ageUs = nowUs - sampleUs;
  return ageUs <= maxAgeUs;
}

}  // namespace core
