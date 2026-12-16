#pragma once

// Output side of the car: the steering servo and the ESC, in microseconds.
// It writes what it is told. Deciding what to write lives in core::decideCommand,
// so this module stays a thin layer over the hardware.

#include "drive_command.h"

// Attaches both outputs with their measured limits and configured PWM
// resolution, holds them at centre and neutral, and waits for the ESC to arm.
// Returns false if either output did not accept the configured timer width.
bool actuationInit();

// Only the control task calls this (single writer).
void actuationWrite(const core::ActuatorCommand& command);
