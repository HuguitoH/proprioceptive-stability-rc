#include <unity.h>

#include "imu_freshness.h"

void setUp() {}
void tearDown() {}

void test_missing_sample_is_not_fresh() {
  TEST_ASSERT_FALSE(core::isImuSampleFresh(false, 100, 100, 25));
}

void test_sample_is_fresh_at_zero_age() {
  TEST_ASSERT_TRUE(core::isImuSampleFresh(true, 100, 100, 25));
}

void test_sample_is_fresh_at_inclusive_maximum_age() {
  TEST_ASSERT_TRUE(core::isImuSampleFresh(true, 100, 125, 25));
}

void test_sample_is_stale_after_maximum_age() {
  TEST_ASSERT_FALSE(core::isImuSampleFresh(true, 100, 126, 25));
}

void test_sample_age_handles_micros_wraparound() {
  TEST_ASSERT_TRUE(core::isImuSampleFresh(true, 0xFFFFFF00u, 0x100u, 1000));
}

void test_stale_sample_across_micros_wraparound() {
  TEST_ASSERT_FALSE(core::isImuSampleFresh(true, 0xFFFFFF00u, 0x100u, 100));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_missing_sample_is_not_fresh);
  RUN_TEST(test_sample_is_fresh_at_zero_age);
  RUN_TEST(test_sample_is_fresh_at_inclusive_maximum_age);
  RUN_TEST(test_sample_is_stale_after_maximum_age);
  RUN_TEST(test_sample_age_handles_micros_wraparound);
  RUN_TEST(test_stale_sample_across_micros_wraparound);
  return UNITY_END();
}
