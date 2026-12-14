#include <unity.h>

#include "log_sample.h"

namespace {
// Every field has a different value, so two swapped columns make the test fail.
constexpr core::LogSample kSample{4512, 123456789, 1510, 1473, true, 1509, 1462, 57, 98765};
constexpr uint32_t kBatteryMv = 1538;
}  // namespace

void setUp() {}
void tearDown() {}

void test_line_follows_the_header_order() {
  char buffer[128];
  const int length = core::formatLogLine(kSample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_STRING("4512,123456789,1510,1473,1,1509,1462,57,98765,1538", buffer);
  TEST_ASSERT_EQUAL_INT(50, length);
}

void test_lost_link_is_written_as_zero() {
  char buffer[128];
  core::LogSample sample = kSample;
  sample.linkUp = false;
  const int length = core::formatLogLine(sample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_STRING("4512,123456789,1510,1473,0,1509,1462,57,98765,1538", buffer);
  TEST_ASSERT_EQUAL_INT(50, length);
}

void test_line_that_does_not_fit_returns_minus_one() {
  char buffer[10];
  const int length = core::formatLogLine(kSample, kBatteryMv, buffer, sizeof(buffer));
  TEST_ASSERT_EQUAL_INT(-1, length);
}

void test_buffer_one_byte_short_returns_minus_one() {
  char exact[51];
  TEST_ASSERT_EQUAL_INT(50, core::formatLogLine(kSample, kBatteryMv, exact, sizeof(exact)));
  char short_[50];
  TEST_ASSERT_EQUAL_INT(-1, core::formatLogLine(kSample, kBatteryMv, short_, sizeof(short_)));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_line_follows_the_header_order);
  RUN_TEST(test_lost_link_is_written_as_zero);
  RUN_TEST(test_line_that_does_not_fit_returns_minus_one);
  RUN_TEST(test_buffer_one_byte_short_returns_minus_one);
  return UNITY_END();
}
