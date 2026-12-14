#include <unity.h>

#include "driveshaft_speed.h"

namespace {
constexpr uint32_t kTimeoutUs = 250'000;
constexpr float kTolerance = 1e-3f;
}  // namespace

void setUp() {}
void tearDown() {}

void test_no_revolution_yet_gives_zero() {
  const core::HallTiming timing{100'000, 1'000, false};
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 0.0f, core::driveshaftRevPerS(timing, kTimeoutUs));
}


void test_one_turn_in_100_ms_gives_10_rev_per_s() {
  const core::HallTiming timing{100'000, 1'000, true};
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, core::driveshaftRevPerS(timing, kTimeoutUs));
}

void test_silence_longer_than_timeout_gives_zero() {
  const core::HallTiming timing{100'000, 250'001, true};
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 0.0f, core::driveshaftRevPerS(timing, kTimeoutUs));
}

void test_just_inside_timeout_still_gives_speed() {
  const core::HallTiming timing{100'000, 249'999, true};
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, core::driveshaftRevPerS(timing, kTimeoutUs));
}

void test_zero_revolution_time_gives_zero() {
  const core::HallTiming timing{0, 1'000, true};
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 0.0f, core::driveshaftRevPerS(timing, kTimeoutUs));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_no_revolution_yet_gives_zero);
  RUN_TEST(test_one_turn_in_100_ms_gives_10_rev_per_s);
  RUN_TEST(test_silence_longer_than_timeout_gives_zero);
  RUN_TEST(test_just_inside_timeout_still_gives_speed);
  RUN_TEST(test_zero_revolution_time_gives_zero);
  return UNITY_END();
}
