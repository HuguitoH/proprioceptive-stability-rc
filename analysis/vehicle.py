"""Measured parameters of the test car, each with how and when it was measured.

Values the firmware decides (sensor scales, the battery divider, the PWM
resolution) are not here: the firmware writes them in every log header and
`analysis.car_log` reads them from there.
"""

# Distance per Hall pulse: car pushed by hand over 10.10 m, nose to nose, 192 to
# 198 pulses in four runs (room session, 16 Dec, data/raw/2026-12-16_room/encoder/).
# 0.05189 ± 0.00102 m (95 %, k = 3.06) from `uv run encoder-calibration`, which
# holds the uncertainty budget. Provisional until more runs after the return.
METRES_PER_HALL_PULSE = 0.0519

# Two magnets on the driveshaft, and the driveshaft turns three times per wheel turn.
HALL_PULSES_PER_SHAFT_TURN = 2
HALL_PULSES_PER_WHEEL_TURN = 6

# Tape and ruler, 17 and 18 Dec, wheel centre to wheel centre.
WHEELBASE_M = 0.30
TRACK_FRONT_M = 0.235
TRACK_REAR_M = 0.25
