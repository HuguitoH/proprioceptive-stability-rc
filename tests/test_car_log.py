from pathlib import Path

import pytest

from analysis.car_log import DEFAULT_PWM_BITS, parse_header, read_car_log, real_pulse_width_us

NEW_HEADER = [
    "# car firmware a94d509-dirty, built Dec 18 2026 11:34:36",
    "# pwm timer 14 bit",
    "# reset reason 6",
    "# throttle us: reverse cap 1300, forward cap 1580, neutral 1462, deadband 25",
    "# control period 10 ms, battery every 100 ms, flush every 1000 ms",
    "# traction divider factor 4.161 (battery_mv is raw, at the tap)",
    "# imu: gyro 65.5 LSB per deg/s, accel 4096 LSB per g, DLPF accel 44 Hz, gyro 42 Hz",
]
OLD_HEADER = [
    "# car firmware, built Dec 14 2026 04:34:41",
    "# control period 10 ms, battery every 100 ms, flush every 1000 ms",
    "# traction divider factor 4.396 (battery_mv is raw, at the tap)",
]


def write_log(tmp_path: Path, comments: list[str], columns: str, rows: list[str]) -> Path:
    path = tmp_path / "log.csv"
    path.write_text("\n".join(comments + [columns] + rows) + "\n")
    return path


def test_new_header_is_read_in_full():
    h = parse_header(NEW_HEADER)
    assert h.firmware == "a94d509-dirty"
    assert h.built == "Dec 18 2026 11:34:36"
    assert h.pwm_bits == 14
    assert h.reset_reason == 6
    assert (h.reverse_cap_us, h.forward_cap_us, h.neutral_us, h.deadband_us) == (1300, 1580, 1462, 25)
    assert h.divider_factor == pytest.approx(4.161)
    assert h.gyro_lsb_per_dps == pytest.approx(65.5)
    assert h.accel_lsb_per_g == pytest.approx(4096)


def test_old_header_falls_back_to_the_values_of_its_time():
    h = parse_header(OLD_HEADER)
    assert h.firmware is None
    assert h.pwm_bits == DEFAULT_PWM_BITS == 10
    assert h.reset_reason is None
    assert h.neutral_us is None
    assert h.divider_factor == pytest.approx(4.396)


def test_columns_are_read_as_integers_and_missing_ones_are_absent(tmp_path):
    path = write_log(tmp_path, OLD_HEADER, "seq,t_us,throttle_cmd_us", ["0,1000,1462", "1,11000,1580"])
    log = read_car_log(path)
    assert len(log) == 2
    assert list(log["throttle_cmd_us"]) == [1462, 1580]
    assert not log.has("imu_ok")
    assert log.duration_s == pytest.approx(0.01)


def test_cut_and_corrupted_rows_are_dropped(tmp_path):
    rows = ["0,1000,1462", "1,11000", "2,21000,14x2", "3,31000,1462"]
    log = read_car_log(write_log(tmp_path, NEW_HEADER, "seq,t_us,throttle_cmd_us", rows))
    assert list(log["seq"]) == [0, 3]


def test_log_without_column_line_is_rejected(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("\n".join(NEW_HEADER) + "\n")
    with pytest.raises(ValueError):
        read_car_log(path)


@pytest.mark.parametrize(
    ("commanded", "bits", "real"),
    [
        (1570, 10, 1562.5),      # D28: room runs at "1570" were really 1562.5 us
        (1585, 10, 1582.03125),
        (1610, 10, 1601.5625),
        (1570, 14, 1569.82421875),  # 1286 steps of 1.2207 us
    ],
)
def test_real_pulse_width_is_rounded_down_to_a_timer_step(commanded, bits, real):
    assert real_pulse_width_us(commanded, bits) == pytest.approx(real)
