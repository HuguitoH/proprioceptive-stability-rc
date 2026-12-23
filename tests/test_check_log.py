from pathlib import Path

import numpy as np
import pytest

from analysis.car_log import read_car_log
from analysis.check_log import find_runs, integrity_problems, main, summarise_run, wheel_speed_mps
from analysis.vehicle import METRES_PER_HALL_PULSE

HEADER = [
    "# car firmware a94d509, built Dec 18 2026 10:35:13",
    "# pwm timer 14 bit",
    "# reset reason 1",
    "# throttle us: reverse cap 1300, forward cap 1570, neutral 1462, deadband 25",
    "# control period 10 ms, battery every 100 ms, flush every 1000 ms",
    "# traction divider factor 4.161 (battery_mv is raw, at the tap)",
    "# imu: gyro 65.5 LSB per deg/s, accel 4096 LSB per g, DLPF accel 44 Hz, gyro 42 Hz",
]
COLUMNS = ("seq,t_us,steer_in_us,throttle_in_us,link,steer_cmd_us,throttle_cmd_us,"
           "hall_pulses,hall_rev_us,battery_mv,imu_ok,ax,ay,az,temp,gx,gy,gz")


def make_log(tmp_path: Path, throttle: list[int], pulse_every: int = 0,
             imu_ok: int = 1, t_step: int = 10_000, header=HEADER) -> Path:
    """A synthetic log: still at 1 g, one Hall pulse every `pulse_every` rows while driving."""
    rows, pulses, last_pulse_row, rev_us = [], 0, None, 0
    for i, cmd in enumerate(throttle):
        if cmd > 1487 and pulse_every and i % pulse_every == 0:
            pulses += 1
            if last_pulse_row is not None:
                rev_us = 2 * (i - last_pulse_row) * t_step   # two pulses per shaft turn
            last_pulse_row = i
        rows.append(f"{i},{1_000_000 + i * t_step},1509,{cmd},1,1509,{cmd},{pulses},{rev_us},"
                    f"1900,{imu_ok},0,0,4096,0,0,0,0")
    path = tmp_path / "log.csv"
    path.write_text("\n".join(header + [COLUMNS] + rows) + "\n")
    return path


def test_sound_log_has_no_problems(tmp_path):
    assert integrity_problems(read_car_log(make_log(tmp_path, [1462] * 400))) == []


def test_late_cycles_and_dead_imu_are_reported(tmp_path):
    log = read_car_log(make_log(tmp_path, [1462] * 10, imu_ok=0, t_step=11_000))
    problems = " ".join(integrity_problems(log))
    assert "9 late cycles" in problems
    assert "CHECK THE IMU WIRES" in problems


def test_old_log_without_imu_columns_is_reported_not_crashed(tmp_path):
    path = tmp_path / "old.csv"
    path.write_text("# car firmware, built Dec 14 2026 04:34:41\nseq,t_us,throttle_cmd_us\n0,0,1462\n1,10000,1462\n")
    assert integrity_problems(read_car_log(path)) == ["no IMU columns (log written before the IMU was logged)"]


def test_fixed_pulse_run_is_found_and_taps_are_ignored(tmp_path):
    throttle = [1462] * 50 + [1570] * 20 + [1462] * 50 + [1570] * 300 + [1462] * 100
    runs = find_runs(read_car_log(make_log(tmp_path, throttle)))
    assert len(runs) == 1                      # the 0.2 s tap is not a run
    assert (runs[0].pulse_us, runs[0].start, runs[0].release) == (1570, 120, 419)


def test_constant_speed_run_is_steady_with_the_right_distance_and_speed(tmp_path):
    # One pulse every 5 rows (50 ms): a shaft turn every 100 ms, so 2 pulses x METRES_PER_HALL_PULSE / 0.1 s.
    throttle = [1462] * 50 + [1580] * 300 + [1462] * 100
    log = read_car_log(make_log(tmp_path, throttle, pulse_every=5))
    speed = wheel_speed_mps(log)
    summary = summarise_run(log, find_runs(log)[0], speed)
    assert summary.release_speed_mps == pytest.approx(2 * METRES_PER_HALL_PULSE / 0.1)
    assert summary.steady
    assert summary.drive_m == pytest.approx(59 * METRES_PER_HALL_PULSE)
    assert summary.battery_range_v == pytest.approx((1900 * 4.161 / 1000,) * 2)


def test_speed_drops_to_zero_once_pulses_stop(tmp_path):
    throttle = [1580] * 100 + [1462] * 100
    log = read_car_log(make_log(tmp_path, throttle, pulse_every=5))
    speed = wheel_speed_mps(log)
    assert speed[99] > 0
    assert np.all(speed[130:] == 0.0)          # 250 ms after the last pulse


def test_main_returns_one_when_a_log_is_not_trusted(tmp_path, capsys):
    good = make_log(tmp_path, [1462] * 50)
    assert main([str(good)]) == 0
    bad = make_log(tmp_path, [1462] * 50, imu_ok=0)
    assert main([str(bad)]) == 1
    assert "CHECK THE IMU WIRES" in capsys.readouterr().out
