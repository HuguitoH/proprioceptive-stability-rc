import math

import numpy as np
import pytest

from analysis.steering import (Reading, history, lock_radius, photo_repeatability, read_sweep, straight_ahead_us,
                               wheel_map)

HEADER = "photo,wheel,trial,pulse_us,label,ref_x1,ref_y1,ref_x2,ref_y2,ptr_x1,ptr_y1,ptr_x2,ptr_y2,angle_deg\n"


def row(photo, wheel, pulse, label, angle, clicked=True):
    pts = "0,0,0,10,0,0,5,5" if clicked else "1,1,1,1,1,1,1,1"
    return f"{photo},{wheel},t1,{pulse},{label},{pts},{angle}\n"


def sweep(gain=-0.047, zero=1450.0, play=8.0):
    """Both wheels, both branches: the rising branch sits play/2 above the centre line, the falling one below."""
    out = []
    for wheel in ("right", "left"):
        for p in (999, 1100, 1300, 1509, 1700, 1800, 1950):
            centre = gain * (p - zero)
            out.append(Reading(wheel, "t1", p, "fromleft", centre + play / 2))
            out.append(Reading(wheel, "t1", p, "fromright", centre - play / 2))
    return out


def test_unclicked_rows_are_dropped_and_a_remeasured_photo_keeps_its_last_value(tmp_path):
    path = tmp_path / "angles.csv"
    path.write_text(HEADER + row("a.jpeg", "right", 1100, "fromleft", 0.0, clicked=False)
                    + row("a.jpeg", "right", 1100, "fromleft", 16.6)
                    + row("b.jpeg", "right", 1200, "fromleft", 13.0) + row("b.jpeg", "right", 1200, "fromleft", 13.6))
    readings = read_sweep(path)
    assert sorted(r.angle_deg for r in readings) == [13.6, 16.6]


def test_wheel_map_recovers_gain_zero_and_play():
    m = wheel_map(sweep(), "right")
    assert m.gain_deg_per_us == pytest.approx(-0.047)
    assert m.zero_us == pytest.approx(1450.0)
    assert m.at(1509)[1] == pytest.approx(8.0)


def test_straight_ahead_is_where_the_mean_of_both_wheels_crosses_zero():
    maps = {w: wheel_map(sweep(zero=z), w) for w, z in (("right", 1420.0), ("left", 1460.0))}
    assert straight_ahead_us(maps) == pytest.approx(1440.0, abs=0.5)


def test_lock_radius_follows_the_bicycle_model():
    maps = {w: wheel_map(sweep(play=0.0), w) for w in ("right", "left")}
    lock = lock_radius(maps, 1950, "right", u_photo=0.4, dof_photo=8)
    delta = abs(-0.047 * (1950 - 1450.0))
    assert lock.delta_deg == pytest.approx(delta)
    assert lock.radius_m == pytest.approx(0.30 / math.tan(math.radians(delta)))
    assert lock.radius_U > 0


def test_repeatability_pools_repeated_photos_of_one_state():
    readings = [Reading("right", t, 1509, "up", a) for t, a in (("n1", 0.0), ("n3", 0.2))]
    readings += [Reading("right", t, 1509, "down", a) for t, a in (("n2", -8.0), ("n4", -8.4))]
    s, dof = photo_repeatability(readings)
    assert dof == 2
    assert s == pytest.approx(math.sqrt((2 * 0.1 ** 2 + 2 * 0.2 ** 2) / 2))


def test_history_reports_the_centre_hysteresis_of_each_state():
    readings = [Reading("right", "c1", 1509, "up", 9.0), Reading("right", "c2", 1509, "down", -9.0),
                Reading("right", "n1", 1509, "up", 0.0), Reading("right", "n2", 1509, "down", -8.0)]
    h = {x["state"]: x["hysteresis_deg"] for x in history(readings)}
    assert h["stock servo, rusty bellcrank"] == pytest.approx(18.0)
    assert h["new servo"] == pytest.approx(8.0)
