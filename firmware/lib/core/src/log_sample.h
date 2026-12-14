#pragma once

// One control cycle as written to the SD card. Raw values only, so speed, angles
// or battery voltage can be recomputed offline if a calibration changes.

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#include "imu_raw.h"

namespace core {

struct LogSample {
  constexpr LogSample(uint32_t seq_, uint32_t tUs_, uint32_t steeringInUs_,
                      uint32_t throttleInUs_, bool linkUp_, uint32_t steeringCmdUs_,
                      uint32_t throttleCmdUs_, uint32_t hallPulses_, uint32_t hallRevolutionUs_,
                      ImuRaw imu_, bool imuOk_)
      : seq(seq_), tUs(tUs_), steeringInUs(steeringInUs_), throttleInUs(throttleInUs_),
        linkUp(linkUp_), steeringCmdUs(steeringCmdUs_), throttleCmdUs(throttleCmdUs_),
        hallPulses(hallPulses_), hallRevolutionUs(hallRevolutionUs_), imu(imu_), imuOk(imuOk_) {}

  uint32_t seq;               // counts every control cycle, so gaps show lost samples
  uint32_t tUs;               // micros() at the start of the cycle
  uint32_t steeringInUs;      // receiver
  uint32_t throttleInUs;
  bool linkUp;
  uint32_t steeringCmdUs;     // what the actuators received
  uint32_t throttleCmdUs;
  uint32_t hallPulses;        // total since boot
  uint32_t hallRevolutionUs;  // time of the last full driveshaft turn
  ImuRaw imu;
  bool imuOk;                 // false if no sample exists or the last sample is stale; then imu is zero
};

constexpr const char* kLogHeader =
    "seq,t_us,steer_in_us,throttle_in_us,link,steer_cmd_us,throttle_cmd_us,"
    "hall_pulses,hall_rev_us,battery_mv,imu_ok,ax,ay,az,temp,gx,gy,gz";

// Longest line: 9 uint32 fields (10 chars), 2 flags (1 char), 7 int16 fields
// ("-32768", 6 chars) and 17 commas = 151 chars, plus the terminating '\0'.
constexpr size_t kLogLineMaxBytes = 152;

// Writes one CSV line, without the newline, into buffer. batteryMv is added by the
// logger, which reads the ADC itself. Returns the number of characters written, or
// -1 if the line did not fit, so a truncated line is never written to the card.
inline int formatLogLine(const LogSample& s, uint32_t batteryMv, char* buffer, size_t size) {
  const int length = snprintf(buffer, size, "%lu,%lu,%lu,%lu,%d,%lu,%lu,%lu,%lu,%lu,%d,%d,%d,%d,%d,%d,%d,%d",
                              static_cast<unsigned long>(s.seq),
                              static_cast<unsigned long>(s.tUs),
                              static_cast<unsigned long>(s.steeringInUs),
                              static_cast<unsigned long>(s.throttleInUs),
                              s.linkUp ? 1 : 0,
                              static_cast<unsigned long>(s.steeringCmdUs),
                              static_cast<unsigned long>(s.throttleCmdUs),
                              static_cast<unsigned long>(s.hallPulses),
                              static_cast<unsigned long>(s.hallRevolutionUs),
                              static_cast<unsigned long>(batteryMv),
                              s.imuOk ? 1 : 0,
                              s.imu.ax, s.imu.ay, s.imu.az, s.imu.temp,
                              s.imu.gx, s.imu.gy, s.imu.gz);
  if (length < 0 || static_cast<size_t>(length) >= size) {
    return -1;
  }
  return length;
}

}  // namespace core
