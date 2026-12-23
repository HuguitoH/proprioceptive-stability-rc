from pathlib import Path

import numpy as np
import pytest

from analysis import results

from analysis.car_log import read_car_log
from analysis.gyro import Turn, find_turns, fit_scale, main, yaw_angle_deg

HEADER = [
    "# car firmware a94d509, built Dec 17 2026 00:29:44",
    "# pwm timer 14 bit",
    "# reset reason 1",
    "# control period 10 ms, battery every 100 ms, flush every 1000 ms",
    "# imu: gyro 65.5 LSB per deg/s, accel 4096 LSB per g, DLPF accel 44 Hz, gyro 42 Hz",
]
COLUMNS = ("seq,t_us,steer_in_us,throttle_in_us,link,steer_cmd_us,throttle_cmd_us,"
           "hall_pulses,hall_rev_us,battery_mv,imu_ok,ax,ay,az,temp,gx,gy,gz")
BIAS_LSB = 52


def turn_log(tmp_path: Path, turns_deg: list[float], scale: float = 1.0, rate_dps: float = 45.0) -> Path:
    """Still for 3 s, then each turn at a constant rate followed by a 1 s rest on the mark."""
    rates = [0.0] * 300
    for turn in turns_deg:
        rows = int(round(abs(turn) / rate_dps * 100))
        rates += [np.sign(turn) * abs(turn) / rows * 100 * scale] * rows + [0.0] * 100
    gz = np.round(np.array(rates) * 65.5).astype(int) + BIAS_LSB
    lines = [f"{i},{1_000_000 + i * 10_000},0,0,0,1509,1462,0,0,2000,1,0,0,4096,0,0,0,{g}"
             for i, g in enumerate(gz)]
    path = tmp_path / "log_0039.csv"
    path.write_text("\n".join(HEADER + [COLUMNS] + lines) + "\n")
    return path


def test_angle_returns_to_zero_after_turning_there_and_back(tmp_path):
    t, angle = yaw_angle_deg(read_car_log(turn_log(tmp_path, [-360, 360])))
    assert angle[-1] == pytest.approx(0, abs=0.5)
    assert angle.min() == pytest.approx(-360, abs=0.5)


def test_turns_are_found_between_rests_on_the_marks(tmp_path):
    t, angle = yaw_angle_deg(read_car_log(turn_log(tmp_path, [-1080, 1080, -90, 180])))
    assert [x.nominal_deg for x in find_turns(t, angle)] == [-1080, 1080, -90, 180]


def test_a_reversal_without_a_rest_still_splits_the_turn(tmp_path):
    rates = [0.0] * 300 + [-45.0] * 800 + [45.0] * 800 + [0.0] * 100   # -360 then +360, no pause between
    gz = np.round(np.array(rates) * 65.5).astype(int)
    lines = [f"{i},{1_000_000 + i * 10_000},0,0,0,1509,1462,0,0,2000,1,0,0,4096,0,0,0,{g}"
             for i, g in enumerate(gz)]
    path = tmp_path / "log.csv"
    path.write_text("\n".join(HEADER + [COLUMNS] + lines) + "\n")
    t, angle = yaw_angle_deg(read_car_log(path))
    assert [x.nominal_deg for x in find_turns(t, angle)] == [-360, 360]


def test_fit_recovers_a_known_scale_error(tmp_path):
    t, angle = yaw_angle_deg(read_car_log(turn_log(tmp_path, [-1080, 1080, -180, 180], scale=1.004)))
    fit = fit_scale(find_turns(t, angle))
    assert fit.error == pytest.approx(0.004, abs=3e-4)


def test_scatter_of_the_turns_sets_the_uncertainty():
    turns = [Turn(0, 1080, 1082), Turn(1, -1080, -1078), Turn(2, 180, 181), Turn(3, -180, -181)]
    fit = fit_scale(turns)
    assert fit.budget.dof_eff == pytest.approx(3)
    assert fit.budget.U > 0


def test_one_turn_is_not_enough():
    with pytest.raises(ValueError):
        fit_scale([Turn(0, 1080, 1080)])


def test_main_prints_the_scale_error(tmp_path, capsys):
    assert main([str(turn_log(tmp_path, [-1080, 1080, -90, 90])), "--results", str(tmp_path)]) == 0
    assert "scale error" in capsys.readouterr().out
    saved = results.read("gyro", tmp_path)
    assert len(saved["turns"]) == 4 and saved["datasheet_tolerance"] == 0.03
