#pragma once

// Copy this file to secrets.h (ignored by git) and set your own values.
// The brownout probe creates its own WiFi access point to load the supply.

namespace secrets {
constexpr const char* kWifiSsid     = "rc-brownout-probe";
constexpr const char* kWifiPassword = "change-me-please";   // at least 8 characters
}  // namespace secrets
