#include <unity.h>

#include "drive_command.h"

namespace {
// Each channel has its own limits and safe value on purpose: if the two fields
// were ever swapped, a test with equal values could not notice.
constexpr core::ChannelLimits kSteering{1000, 2000, 1500};
constexpr core::ChannelLimits kThrottle{1100, 1900, 1450};
}  // namespace

void setUp() {}
void tearDown() {}

void test_link_down_returns_safe_values() {
  const core::RcInput input{1900, 1800, false};
  const core::ActuatorCommand command = core::decideCommand(input, kSteering, kThrottle);
  TEST_ASSERT_EQUAL_UINT32(1500, command.steeringUs);
  TEST_ASSERT_EQUAL_UINT32(1450, command.throttleUs);
}

void test_in_range_passes_through() {
  const core::RcInput input{1300, 1600, true};
  const core::ActuatorCommand command = core::decideCommand(input, kSteering, kThrottle);
  TEST_ASSERT_EQUAL_UINT32(1300, command.steeringUs);
  TEST_ASSERT_EQUAL_UINT32(1600, command.throttleUs);
}

void test_limits_are_inclusive() {
  const core::RcInput input{1000, 1900, true};
  const core::ActuatorCommand command = core::decideCommand(input, kSteering, kThrottle);
  TEST_ASSERT_EQUAL_UINT32(1000, command.steeringUs);
  TEST_ASSERT_EQUAL_UINT32(1900, command.throttleUs);
}

void test_above_max_is_clamped() {
  const core::RcInput input{2500, 2000, true};
  const core::ActuatorCommand command = core::decideCommand(input, kSteering, kThrottle);
  TEST_ASSERT_EQUAL_UINT32(2000, command.steeringUs);
  TEST_ASSERT_EQUAL_UINT32(1900, command.throttleUs);
}

void test_below_min_is_clamped() {
  const core::RcInput input{500, 1000, true};
  const core::ActuatorCommand command = core::decideCommand(input, kSteering, kThrottle);
  TEST_ASSERT_EQUAL_UINT32(1000, command.steeringUs);
  TEST_ASSERT_EQUAL_UINT32(1100, command.throttleUs);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_link_down_returns_safe_values);
  RUN_TEST(test_in_range_passes_through);
  RUN_TEST(test_limits_are_inclusive);
  RUN_TEST(test_above_max_is_clamped);
  RUN_TEST(test_below_min_is_clamped);
  return UNITY_END();
}
