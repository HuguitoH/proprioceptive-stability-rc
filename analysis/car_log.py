"""Read one log written by the car firmware.

A log is a CSV file with `#` comment lines on top. The comments describe how the
log was written: firmware version, PWM resolution, reset reason, throttle limits,
battery divider and IMU scales. The rest is one row per 10 ms control cycle.

Older logs lack some of those comment lines and some columns. The defaults below
are what the firmware used before each line was added, so every log can be read
the same way. Missing columns are simply absent: callers ask with `has()`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# Values used before the header recorded them.
DEFAULT_PWM_BITS = 10                # ESP32Servo default before D28 (16 Dec)
DEFAULT_GYRO_LSB_PER_DPS = 65.5      # +-500 deg/s, unchanged since the first log
DEFAULT_ACCEL_LSB_PER_G = 4096.0     # +-8 g, unchanged since the first log
DEFAULT_CONTROL_PERIOD_MS = 10


@dataclass(frozen=True)
class LogHeader:
    firmware: str | None          # commit, with -dirty if the tree had changes. None before 15 Dec
    built: str | None
    pwm_bits: int
    reset_reason: int | None      # 1 power-on, 4 panic, 6 task watchdog, 9 brownout
    reverse_cap_us: int | None
    forward_cap_us: int | None
    neutral_us: int | None
    deadband_us: int | None
    control_period_ms: int
    divider_factor: float | None
    gyro_lsb_per_dps: float
    accel_lsb_per_g: float


@dataclass(frozen=True)
class CarLog:
    path: Path
    header: LogHeader
    comments: list[str]
    columns: dict[str, np.ndarray] = field(repr=False)

    def has(self, column: str) -> bool:
        return column in self.columns

    def __getitem__(self, column: str) -> np.ndarray:
        return self.columns[column]

    def __len__(self) -> int:
        return len(next(iter(self.columns.values()))) if self.columns else 0

    @property
    def duration_s(self) -> float:
        if len(self) < 2:
            return 0.0
        return float(self["t_us"][-1] - self["t_us"][0]) / 1e6


def _search(pattern: str, text: str, cast):
    match = re.search(pattern, text)
    return cast(match.group(1)) if match else None


def parse_header(comments: list[str]) -> LogHeader:
    text = "\n".join(comments)
    firmware = _search(r"# car firmware ([^,\s]+),", text, str)
    gyro = _search(r"gyro ([\d.]+) LSB per deg/s", text, float)
    accel = _search(r"accel ([\d.]+) LSB per g", text, float)
    period = _search(r"control period (\d+) ms", text, int)
    pwm = _search(r"pwm timer (\d+) bit", text, int)
    return LogHeader(
        firmware=firmware,
        built=_search(r"built (.+)$", comments[0], str) if comments else None,
        pwm_bits=pwm if pwm is not None else DEFAULT_PWM_BITS,
        reset_reason=_search(r"reset reason (\d+)", text, int),
        reverse_cap_us=_search(r"reverse cap (\d+)", text, int),
        forward_cap_us=_search(r"forward cap (\d+)", text, int),
        neutral_us=_search(r"neutral (\d+)", text, int),
        deadband_us=_search(r"deadband (\d+)", text, int),
        control_period_ms=period if period is not None else DEFAULT_CONTROL_PERIOD_MS,
        divider_factor=_search(r"divider factor ([\d.]+)", text, float),
        gyro_lsb_per_dps=gyro if gyro is not None else DEFAULT_GYRO_LSB_PER_DPS,
        accel_lsb_per_g=accel if accel is not None else DEFAULT_ACCEL_LSB_PER_G,
    )


def _is_int(value: str) -> bool:
    return value.lstrip("-").isdigit()


def read_car_log(path: Path | str) -> CarLog:
    """Read a car log. Raises ValueError if it has no column line."""
    path = Path(path)
    lines = path.read_text(errors="replace").splitlines()
    comments = [line for line in lines if line.startswith("#")]
    body = [line for line in lines if line and not line.startswith("#")]
    if not body:
        raise ValueError(f"{path}: no column line")
    names = body[0].split(",")
    rows = [line.split(",") for line in body[1:]]
    # A row cut by a power-off, or corrupted, is dropped rather than guessed.
    complete = [row for row in rows if len(row) == len(names) and all(_is_int(v) for v in row)]
    values = np.array(complete, dtype=np.int64) if complete else np.empty((0, len(names)), dtype=np.int64)
    columns = {name: values[:, i] for i, name in enumerate(names)}
    return CarLog(path=path, header=parse_header(comments), comments=comments, columns=columns)


def real_pulse_width_us(commanded_us: float, pwm_bits: int, period_us: float = 20_000.0) -> float:
    """Width the PWM timer really produced: rounded down to a whole timer step (D28)."""
    step_us = period_us / (1 << pwm_bits)
    return (commanded_us // step_us) * step_us
