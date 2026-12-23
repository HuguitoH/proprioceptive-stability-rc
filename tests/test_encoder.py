import math
from pathlib import Path

import numpy as np
import pytest

from analysis import results

from analysis.encoder import (PushRun, calibrate, find_pauses, main, read_push_run,
                              tape_tolerance_m)

HEADER = [
    "# car firmware 9ab14f4, built Dec 15 2026 23:32:15",
    "# reset reason 1",
    "# control period 10 ms, battery every 100 ms, flush every 1000 ms",
]
COLUMNS = ("seq,t_us,steer_in_us,throttle_in_us,link,steer_cmd_us,throttle_cmd_us,"
           "hall_pulses,hall_rev_us,battery_mv,imu_ok,ax,ay,az,temp,gx,gy,gz")


def push_log(tmp_path: Path, pulses: int, every_rows: int = 15, pause_rows: int = 0,
             pause_after: int = 0, name: str = "log_0001.csv") -> Path:
    """Still for 1 s, then one pulse every `every_rows` rows of 10 ms, with an optional pause."""
    counts = [0] * 100
    for n in range(1, pulses + 1):
        counts += [n - 1] * (every_rows - 1) + [n]
        if pause_rows and n == pause_after:
            counts += [n] * pause_rows
    counts += [pulses] * 100
    lines = [f"{seq},{1_000_000 + seq * 10_000},0,0,0,1509,1462,{n},0,2016,1,0,0,4096,0,0,0,0"
             for seq, n in enumerate(counts)]
    path = tmp_path / name
    path.write_text("\n".join(HEADER + [COLUMNS] + lines) + "\n")
    return path


def test_steady_push_has_no_pauses(tmp_path):
    run = read_push_run(push_log(tmp_path, 50))
    assert run.pulses == 50 and not run.stopped
    assert run.moving_s == pytest.approx(49 * 0.15, abs=0.02)


def test_a_stop_while_pushing_is_found(tmp_path):
    run = read_push_run(push_log(tmp_path, 50, pause_rows=150, pause_after=20))
    assert run.stopped
    assert run.pauses_s[0] == pytest.approx(19 * 0.15, abs=0.02)


def test_find_pauses_ignores_the_rest_before_and_after():
    t = np.arange(0, 600) * 10_000
    pulses = np.concatenate([np.zeros(200), np.repeat(np.arange(1, 21), 10), np.full(200, 20)]).astype(int)
    assert find_pauses(t, pulses) == ()


def test_class_ii_tape_tolerance_at_ten_metres():
    assert tape_tolerance_m(10.0) == pytest.approx(0.0023)


def runs(*counts):
    return [PushRun(f"log_{i}", n, 30.0, ()) for i, n in enumerate(counts)]


def test_straight_path_gives_distance_over_mean_count():
    cal = calibrate(runs(190, 200), distance_m=10.0, max_heading_deg=0.0)
    assert cal.metres_per_pulse == pytest.approx(10.0 / 195)
    assert cal.path_correction == 0


def test_curved_path_raises_the_distance_per_pulse():
    straight = calibrate(runs(192, 195, 198, 195), max_heading_deg=0.0)
    curved = calibrate(runs(192, 195, 198, 195), max_heading_deg=5.0)
    excess = 1 / math.cos(math.radians(5.0)) - 1
    assert curved.metres_per_pulse == pytest.approx(straight.metres_per_pulse * (1 + excess / 2))


def test_four_runs_give_few_degrees_of_freedom_and_a_large_k():
    cal = calibrate(runs(192, 195, 198, 195))
    assert cal.relative.components[0].u == pytest.approx(math.sqrt(6) / 2 / 195)
    assert 3 <= cal.relative.dof_eff < 4
    assert cal.relative.k > 3


def test_main_prints_the_result_and_the_check(tmp_path, capsys):
    logs = [push_log(tmp_path, 195, name="log_0001.csv"),
            push_log(tmp_path, 193, name="log_0002.csv"),
            push_log(tmp_path, 198, pause_rows=150, pause_after=60, name="log_0003.csv")]
    assert main([str(p) for p in logs] + ["--results", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "m per pulse (95 %)" in out and "stopped at" in out and "check without" in out
    saved = results.read("encoder", tmp_path)
    assert [r["pulses"] for r in saved["runs"]] == [195, 193, 198]
    assert saved["runs"][2]["pauses_s"] and saved["check_without_stopped_runs"]["runs"] == 2
