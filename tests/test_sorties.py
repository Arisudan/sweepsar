import pytest

from sweepsar.geo import LocalFrame
from sweepsar.sorties import split_sorties

F = LocalFrame((13.0, 80.0))


def pts(*xy):
    return [F.to_latlon(x, y) for x, y in xy]


# four 100 m lines, 20 m apart, boustrophedon; home = first waypoint
LINES = pts((0, 0), (100, 0), (100, 20), (0, 20), (0, 40), (100, 40), (100, 60), (0, 60))


def test_everything_fits_in_one_sortie():
    s = split_sorties(LINES, speed_ms=10, usable_s=1000)
    assert len(s) == 1
    assert len(s[0].waypoints) == 8


def test_splits_when_battery_is_short():
    s = split_sorties(LINES, speed_ms=10, usable_s=30)  # 300 m budget
    assert len(s) > 1
    assert sum(len(x.waypoints) for x in s) == 8
    assert all(x.flight_time_s <= 30 for x in s)


def test_waypoints_keep_order():
    s = split_sorties(LINES, speed_ms=10, usable_s=30)
    assert [w for x in s for w in x.waypoints] == LINES


def test_line_too_long_for_battery_raises():
    with pytest.raises(ValueError, match="single flight line"):
        split_sorties(LINES, speed_ms=10, usable_s=5)


def test_time_includes_round_trip_from_home():
    far_home = F.to_latlon(0, -500)
    one = split_sorties(LINES[:2], speed_ms=10, usable_s=1000, home=far_home)[0]
    near = split_sorties(LINES[:2], speed_ms=10, usable_s=1000)[0]
    assert one.flight_time_s > near.flight_time_s + 90  # ~2 x 50 s of transit


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        split_sorties(LINES[:3], 10, 100)
    with pytest.raises(ValueError, match="^speed_ms must be positive$"):
        split_sorties(LINES, 0, 100)
    with pytest.raises(ValueError, match="^usable_s must be positive$"):
        split_sorties(LINES, 10, 0)
