import pytest

from sweepsar.geo import LocalFrame
from sweepsar.mission import plan_survey


def square(side_m=200.0):
    f = LocalFrame((13.0, 80.0))
    pts = [(0, 0), (side_m, 0), (side_m, side_m), (0, side_m)]
    return [f.to_latlon(x, y) for x, y in pts]


def test_square_survey_numbers():
    m = plan_survey(square(), altitude_m=60, speed_ms=10)
    assert m.swath_m == pytest.approx(90.0)
    assert m.spacing_m == pytest.approx(27.0)
    assert m.line_count == 8
    assert m.area_m2 == pytest.approx(40000.0, rel=1e-3)
    assert m.distance_m == pytest.approx(8 * 200 + 7 * 25, rel=1e-2)
    assert m.flight_time_s == pytest.approx(m.distance_m / 10)
    assert len(m.waypoints) == 16


def test_closed_geojson_ring_is_accepted():
    ring = square()
    ring.append(ring[0])
    assert plan_survey(ring, 60, 10).line_count == 8


def test_battery_check():
    assert plan_survey(square(), 60, 10).fits_battery is None
    short = plan_survey(square(), 60, 10, endurance_min=3)
    assert short.fits_battery is False
    assert short.usable_endurance_s == pytest.approx(135.0)
    assert plan_survey(square(), 60, 10, endurance_min=10).fits_battery is True


@pytest.mark.parametrize("endurance_min", [0, -3])
def test_rejects_non_positive_endurance(endurance_min):
    with pytest.raises(ValueError, match="^endurance_min must be positive$"):
        plan_survey(square(), 60, 10, endurance_min=endurance_min)


def test_higher_altitude_needs_fewer_lines():
    low = plan_survey(square(), 30, 10)
    high = plan_survey(square(), 90, 10)
    assert high.line_count < low.line_count


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        plan_survey(square(), 60, 0)
    with pytest.raises(ValueError):
        plan_survey(square()[:2], 60, 10)
    with pytest.raises(ValueError):
        plan_survey(square(), 60, 10, reserve_fraction=1.0)


def test_rejects_self_intersecting_area_and_keepout():
    bowtie = [(13.0, 80.0), (13.002, 80.002), (13.0, 80.002), (13.002, 80.0)]
    with pytest.raises(ValueError, match="the search area crosses itself"):
        plan_survey(bowtie, 60, 10)
    hole = [(13.0004, 80.0004), (13.0012, 80.0012), (13.0004, 80.0012), (13.0012, 80.0004)]
    with pytest.raises(ValueError, match="a keep-out zone crosses itself"):
        plan_survey(square(), 60, 10, holes=[hole])
