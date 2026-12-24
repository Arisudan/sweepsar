import pytest

from sweepsar.geo import LocalFrame, haversine_m, is_simple, polygon_area_m2


def test_haversine_one_degree_of_latitude():
    assert haversine_m((0.0, 0.0), (1.0, 0.0)) == pytest.approx(111195.08, abs=1.0)


def test_haversine_zero_distance():
    assert haversine_m((13.0, 80.2), (13.0, 80.2)) == 0.0


def test_local_frame_round_trip():
    f = LocalFrame((13.0827, 80.2707))
    x, y = f.to_xy(13.09, 80.28)
    lat, lon = f.to_latlon(x, y)
    assert lat == pytest.approx(13.09, abs=1e-9)
    assert lon == pytest.approx(80.28, abs=1e-9)


def test_local_frame_matches_haversine():
    f = LocalFrame((13.0, 80.0))
    x, y = f.to_xy(13.005, 80.005)
    assert (x * x + y * y) ** 0.5 == pytest.approx(haversine_m((13.0, 80.0), (13.005, 80.005)), rel=1e-3)


def test_polygon_area_square():
    assert polygon_area_m2([(0, 0), (100, 0), (100, 100), (0, 100)]) == pytest.approx(10000.0)


def test_polygon_area_orientation_independent():
    sq = [(0, 0), (100, 0), (100, 100), (0, 100)]
    assert polygon_area_m2(sq[::-1]) == pytest.approx(10000.0)


def test_is_simple_accepts_simple_and_concave_and_rejects_bowtie():
    assert is_simple([(0, 0), (100, 0), (100, 100), (0, 100)])
    assert is_simple([(0, 0), (100, 0), (100, 50), (50, 50), (50, 100), (0, 100)])
    assert not is_simple([(0, 0), (100, 100), (100, 0), (0, 100)])
    # Touching at a single shared vertex is allowed (only proper crossings are rejected).
    assert is_simple([(0, 0), (50, 50), (100, 0), (100, 100), (50, 50), (0, 100)])
