#include <unity.h>

#include "battery.h"

namespace {
constexpr float kFactor = 4.396f;
}  // namespace

void setUp() {}
void tearDown() {}

void test_zero_millivolts_gives_zero_volts() {
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, core::tractionVolts(0, kFactor));
}

// Calibration point: the tap measured 1878 mV and the battery measured 8.24 V
// with a multimeter. This checks the divider factor, not the ESP32 ADC reading.
void test_calibration_point_matches_the_multimeter() {
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 8.24f, core::tractionVolts(1878, kFactor));
}

// Second calibration point: 1424 mV at the tap, 6.27 V on the multimeter.
void test_second_calibration_point_matches_the_multimeter() {
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 6.27f, core::tractionVolts(1424, kFactor));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_zero_millivolts_gives_zero_volts);
  RUN_TEST(test_calibration_point_matches_the_multimeter);
  RUN_TEST(test_second_calibration_point_matches_the_multimeter);
  return UNITY_END();
}
