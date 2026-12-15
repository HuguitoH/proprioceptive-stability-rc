#include <unity.h>

#include "throttle_interlock.h"

namespace {
constexpr uint32_t kNeutralUs = 1462;
}  // namespace

void setUp() {}
void tearDown() {}

void test_active_throttle_stays_neutral_at_startup() {
  core::ThrottleInterlock interlock{kNeutralUs};
  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(true, 1800));
  TEST_ASSERT_FALSE(interlock.armed());
}

void test_neutral_release_arms_then_allows_throttle() {
  core::ThrottleInterlock interlock{kNeutralUs};
  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(true, kNeutralUs));
  TEST_ASSERT_TRUE(interlock.armed());
  TEST_ASSERT_EQUAL_UINT32(1800, interlock.apply(true, 1800));
}

void test_interlock_stays_armed_when_throttle_leaves_neutral() {
  core::ThrottleInterlock interlock{kNeutralUs};
  interlock.apply(true, kNeutralUs);
  TEST_ASSERT_EQUAL_UINT32(1800, interlock.apply(true, 1800));
  TEST_ASSERT_TRUE(interlock.armed());
}

void test_reverse_throttle_stays_neutral_while_disarmed() {
  core::ThrottleInterlock interlock{kNeutralUs};
  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(true, 1100));
  TEST_ASSERT_FALSE(interlock.armed());
}

void test_lost_link_disarms_until_neutral_release() {
  core::ThrottleInterlock interlock{kNeutralUs};
  interlock.apply(true, kNeutralUs);
  TEST_ASSERT_TRUE(interlock.armed());

  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(false, kNeutralUs));
  TEST_ASSERT_FALSE(interlock.armed());
  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(true, 1800));
  TEST_ASSERT_FALSE(interlock.armed());
  TEST_ASSERT_EQUAL_UINT32(kNeutralUs, interlock.apply(true, kNeutralUs));
  TEST_ASSERT_TRUE(interlock.armed());
  TEST_ASSERT_EQUAL_UINT32(1800, interlock.apply(true, 1800));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_active_throttle_stays_neutral_at_startup);
  RUN_TEST(test_neutral_release_arms_then_allows_throttle);
  RUN_TEST(test_interlock_stays_armed_when_throttle_leaves_neutral);
  RUN_TEST(test_reverse_throttle_stays_neutral_while_disarmed);
  RUN_TEST(test_lost_link_disarms_until_neutral_release);
  return UNITY_END();
}
