#pragma once

#include "log_sample.h"

// SD card logger (task 2.6). The control task hands each sample to a queue and
// never waits. A task on core 0 writes the samples as CSV and reads the battery.

// Starts the logger task. Returns false if the card or the file failed: the car
// still drives and the battery is still read, but nothing is recorded.
bool loggerBegin();

// Control task only. Never blocks: a full queue drops the sample and counts it.
void loggerPush(const core::LogSample& sample);

uint32_t loggerDroppedSamples();
uint32_t loggerBatteryMv();     // latest reading, for the monitor
const char* loggerFileName();   // empty if nothing is being recorded
