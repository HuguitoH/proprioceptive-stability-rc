import math
from pathlib import Path

import pytest

from analysis.steering_angle import angle_between_deg, parse_photo_name

VERTICAL = ((100.0, 0.0), (100.0, 500.0))


def rotated(angle_deg: float, length: float = 300.0):
    """Pointer turned anticlockwise on screen by angle_deg from the vertical."""
    a = math.radians(angle_deg)
    start = (200.0, 400.0)
    end = (start[0] - length * math.sin(a), start[1] - length * math.cos(a))
    return start, end


def test_parallel_lines_give_zero():
    assert angle_between_deg(VERTICAL, ((300.0, 50.0), (300.0, 450.0))) == pytest.approx(0.0)


@pytest.mark.parametrize("angle", [-30.0, -5.0, 0.5, 12.0, 28.0])
def test_known_rotation_is_recovered(angle):
    assert angle_between_deg(VERTICAL, rotated(angle)) == pytest.approx(angle)


def test_click_order_does_not_matter():
    start, end = rotated(12.0)
    reversed_reference = (VERTICAL[1], VERTICAL[0])
    assert angle_between_deg(reversed_reference, (end, start)) == pytest.approx(12.0)


def test_photo_name_is_parsed():
    name = parse_photo_name(Path("left_t1_1509_fromleft.jpg"))
    assert (name.wheel, name.trial, name.pulse_us, name.label) == ("left", "t1", 1509, "fromleft")


def test_bad_photo_name_is_rejected():
    with pytest.raises(ValueError):
        parse_photo_name(Path("IMG_2041.jpg"))
