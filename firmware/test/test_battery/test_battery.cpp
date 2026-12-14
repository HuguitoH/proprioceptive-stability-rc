#include <unity.h>

#include "battery.h"

namespace {
constexpr float kFactor = 4.161f;
}  // namespace

void setUp() {}
void tearDown() {}

void test_zero_millivolts_gives_zero_volts() {
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, core::tractionVolts(0, kFactor));
}

// End-to-end calibration, 14 Dec: ADC reading against the multimeter at the battery.
void test_discharged_point_matches_the_multimeter() {
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 6.41f, core::tractionVolts(1538, kFactor));
}

void test_charged_point_matches_the_multimeter() {
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 8.52f, core::tractionVolts(2050, kFactor));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_zero_millivolts_gives_zero_volts);
  RUN_TEST(test_discharged_point_matches_the_multimeter);
  RUN_TEST(test_charged_point_matches_the_multimeter);
  return UNITY_END();
}
