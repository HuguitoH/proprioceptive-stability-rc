#include <unity.h>

#include "log_sample.h"

namespace {
// Every field has a different value, so two swapped columns make the test fail.
constexpr core::ImuRaw kImu{1, -2, 3, -4, 5, -6, 7};
constexpr core::LogSample kSample{
    4512, 123456789, 1510, 1473, true, 1509, 1462, 57, 98765, kImu, true};
constexpr uint32_t kBatteryMv = 1538;
}  // namespace

void setUp() {}
void tearDown() {}

void test_line_follows_the_header_order() {
  char buffer[core::kLogLineMaxBytes];
  const int length = core::formatLogLine(kSample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_STRING(
      "4512,123456789,1510,1473,1,1509,1462,57,98765,1538,1,1,-2,3,-4,5,-6,7", buffer);
  TEST_ASSERT_EQUAL_INT(69, length);
}

void test_lost_link_is_written_as_zero() {
  char buffer[core::kLogLineMaxBytes];
  core::LogSample sample = kSample;
  sample.linkUp = false;
  const int length = core::formatLogLine(sample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_STRING(
      "4512,123456789,1510,1473,0,1509,1462,57,98765,1538,1,1,-2,3,-4,5,-6,7", buffer);
  TEST_ASSERT_EQUAL_INT(69, length);
}

void test_imu_failure_is_written_as_zero() {
  char buffer[core::kLogLineMaxBytes];
  core::LogSample sample = kSample;
  sample.imuOk = false;
  const int length = core::formatLogLine(sample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_STRING(
      "4512,123456789,1510,1473,1,1509,1462,57,98765,1538,0,1,-2,3,-4,5,-6,7", buffer);
  TEST_ASSERT_EQUAL_INT(69, length);
}

void test_line_that_does_not_fit_returns_minus_one() {
  char buffer[10];
  const int length = core::formatLogLine(kSample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_INT(-1, length);
}

void test_buffer_one_byte_short_returns_minus_one() {
  char exact[70];
  TEST_ASSERT_EQUAL_INT(69, core::formatLogLine(kSample, kBatteryMv, exact, sizeof(exact)));
  char short_[69];
  TEST_ASSERT_EQUAL_INT(-1, core::formatLogLine(kSample, kBatteryMv, short_, sizeof(short_)));
}

void test_worst_case_line_fits_in_max_bytes() {
  constexpr uint32_t kMax = UINT32_MAX;
  constexpr core::LogSample sample{
      kMax, kMax, kMax, kMax, true, kMax, kMax, kMax, kMax,
      core::ImuRaw{-32768, -32768, -32768, -32768, -32768, -32768, -32768}, true};
  char exact[core::kLogLineMaxBytes];
  TEST_ASSERT_EQUAL_INT(151, core::formatLogLine(sample, kMax, exact, sizeof(exact)));
  char short_[core::kLogLineMaxBytes - 1];
  TEST_ASSERT_EQUAL_INT(-1, core::formatLogLine(sample, kMax, short_, sizeof(short_)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_line_follows_the_header_order);
  RUN_TEST(test_lost_link_is_written_as_zero);
  RUN_TEST(test_imu_failure_is_written_as_zero);
  RUN_TEST(test_line_that_does_not_fit_returns_minus_one);
  RUN_TEST(test_buffer_one_byte_short_returns_minus_one);
  RUN_TEST(test_worst_case_line_fits_in_max_bytes);
  return UNITY_END();
}
