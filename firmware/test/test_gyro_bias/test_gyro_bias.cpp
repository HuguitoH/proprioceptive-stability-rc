#include <unity.h>

#include "gyro_bias.h"

namespace {
constexpr uint32_t kWindow = 10;
constexpr uint32_t kMaxStd = 15;
constexpr float kTolerance = 1e-4f;
}  // namespace

void setUp() {}
void tearDown() {}

void test_still_window_gives_its_mean_and_not_before_it_is_full() {
  core::GyroBiasCalibrator calibrator{kWindow, kMaxStd};
  for (uint32_t i = 0; i < kWindow - 1; ++i) {
    TEST_ASSERT_FALSE(calibrator.add(50, -20, 10));
  }
  TEST_ASSERT_TRUE(calibrator.add(50, -20, 10));
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 50.0f, calibrator.bias().x);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, -20.0f, calibrator.bias().y);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, calibrator.bias().z);
}

void test_mean_between_two_counts_is_kept() {
  core::GyroBiasCalibrator calibrator{kWindow, kMaxStd};
  for (uint32_t i = 0; i < kWindow - 1; ++i) {
    TEST_ASSERT_FALSE(calibrator.add(i % 2, 0, 0));
  }
  TEST_ASSERT_TRUE(calibrator.add(1, 0, 0));
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 0.5f, calibrator.bias().x);
}

void test_motion_discards_the_window_and_the_next_one_is_used() {
  core::GyroBiasCalibrator calibrator{kWindow, kMaxStd};
  for (uint32_t i = 0; i < kWindow - 1; ++i) {
    TEST_ASSERT_FALSE(calibrator.add(50, -20, 10));
  }
  TEST_ASSERT_FALSE(calibrator.add(500, -20, 10));
  TEST_ASSERT_EQUAL_UINT32(1, calibrator.restarts());
  for (uint32_t i = 0; i < kWindow - 1; ++i) {
    TEST_ASSERT_FALSE(calibrator.add(50, -20, 10));
  }
  TEST_ASSERT_TRUE(calibrator.add(50, -20, 10));
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 50.0f, calibrator.bias().x);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, -20.0f, calibrator.bias().y);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, calibrator.bias().z);
}

void test_bias_does_not_change_once_ready() {
  core::GyroBiasCalibrator calibrator{kWindow, kMaxStd};
  for (uint32_t i = 0; i < kWindow - 1; ++i) {
    TEST_ASSERT_FALSE(calibrator.add(50, -20, 10));
  }
  TEST_ASSERT_TRUE(calibrator.add(50, -20, 10));
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 50.0f, calibrator.bias().x);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, -20.0f, calibrator.bias().y);
  TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, calibrator.bias().z);
  for (uint32_t i = 0; i < kWindow; ++i) {
    TEST_ASSERT_TRUE(calibrator.add(500, -200, 100));
    TEST_ASSERT_FLOAT_WITHIN(kTolerance, 50.0f, calibrator.bias().x);
    TEST_ASSERT_FLOAT_WITHIN(kTolerance, -20.0f, calibrator.bias().y);
    TEST_ASSERT_FLOAT_WITHIN(kTolerance, 10.0f, calibrator.bias().z);
  }
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_still_window_gives_its_mean_and_not_before_it_is_full);
  RUN_TEST(test_mean_between_two_counts_is_kept);
  RUN_TEST(test_motion_discards_the_window_and_the_next_one_is_used);
  RUN_TEST(test_bias_does_not_change_once_ready);
  return UNITY_END();
}
