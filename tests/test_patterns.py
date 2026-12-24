import json
import math

import pytest

from sweepsar.cli import main
from sweepsar.export import to_geojson, to_qgc_plan
from sweepsar.geo import haversine_m
from sweepsar.patterns import bounding_polygon, expanding_square_xy, plan_expanding_square
from sweepsar.render import to_svg
from sweepsar.report import format_summary

CENTER = (13.0827, 80.2707)


def test_legs_grow_1_1_2_2_and_turn_right():
    pts = expanding_square_xy(10, 40, heading_deg=0)
    legs = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    lengths = [round(math.hypot(*leg) / 10) for leg in legs]
    assert lengths[:8] == [1, 1, 2, 2, 3, 3, 4, 4]
    assert legs[0][1] > 0 and abs(legs[0][0]) < 1e-9  # first leg north
    assert legs[1][0] > 0  # then east (a right turn)
    assert legs[2][1] < 0 and legs[3][0] < 0  # south, then west: clockwise


@pytest.mark.parametrize("heading", [0, 30, 45, 90, 200])
def test_pattern_covers_the_requested_square(heading):
    pts = expanding_square_xy(12, 100, heading)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    assert max(xs) - min(xs) >= 200 - 1e-6 and max(ys) - min(ys) >= 200 - 1e-6
    assert max(xs) - min(xs) <= 200 + 2 * 12 + 1e-6  # does not overshoot by more than a spacing or so


def test_consecutive_legs_are_perpendicular():
    pts = expanding_square_xy(7, 60, 33)
    legs = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    for u, v in zip(legs, legs[1:]):
        assert abs(u[0] * v[0] + u[1] * v[1]) < 1e-6


def test_plan_starts_at_the_datum_and_uses_camera_spacing():
    m = plan_expanding_square(CENTER, 100, 50, 8)
    assert haversine_m(m.waypoints[0], CENTER) < 0.01
    assert m.swath_m == pytest.approx(75.0) and m.spacing_m == pytest.approx(22.5)
    assert m.distance_m == pytest.approx(sum(haversine_m(a, b) for a, b in zip(m.waypoints, m.waypoints[1:])), rel=0.01)
    assert m.flight_time_s == pytest.approx(m.distance_m / 8)
    assert m.fits_battery is None


def test_battery_and_allowances():
    m = plan_expanding_square(CENTER, 100, 50, 8, endurance_min=15, turn_time_s=3, fixed_time_s=60)
    base = plan_expanding_square(CENTER, 100, 50, 8)
    assert m.flight_time_s == pytest.approx(base.flight_time_s + m.turns * 3 + 60)
    assert m.fits_battery
    tight = plan_expanding_square(CENTER, 100, 50, 8, endurance_min=2)
    text = format_summary(tight)
    assert not tight.fits_battery and "DOES NOT FIT" in text and "see sorties" not in text


def test_exports_work_for_a_pattern():
    m = plan_expanding_square(CENTER, 80, 50, 8)
    area = bounding_polygon(m)
    assert len(to_geojson(m, area)["features"]) == 2
    assert len(to_qgc_plan(m)["mission"]["items"]) == len(m.waypoints)
    svg = to_svg(m, area)
    assert svg.startswith("<svg") and "START" in svg


@pytest.mark.parametrize("kwargs, match", [
    ({"radius_m": 0}, "positive"),
    ({"speed_ms": 0}, "speed_ms"),
    ({"endurance_min": -1}, "endurance_min"),
    ({"side_overlap": 1.0}, "side_overlap"),
    ({"radius_m": 1e6}, "too large"),
])
def test_bad_inputs(kwargs, match):
    args = {"center": CENTER, "radius_m": 100, "altitude_m": 50, "speed_ms": 8}
    args.update(kwargs)
    with pytest.raises(ValueError, match=match):
        plan_expanding_square(**args)


def test_cli_square(tmp_path, capsys):
    gj, plan = tmp_path / "s.geojson", tmp_path / "s.plan"
    rc = main(["square", "--center", "13.0827,80.2707", "--radius", "100", "--altitude", "50",
               "--speed", "8", "--endurance-min", "15", "--geojson-out", str(gj), "--plan-out", str(plan)])
    out = capsys.readouterr().out
    assert rc == 0 and "expanding square" in out and "battery:      OK" in out
    assert json.loads(plan.read_text(encoding="utf-8"))["fileType"] == "Plan" and gj.exists()


@pytest.mark.parametrize("center", ["13.08", "abc,def", "95,80", "13,200"])
def test_cli_rejects_bad_center(center, capsys):
    rc = main(["square", "--center", center, "--radius", "100", "--altitude", "50", "--speed", "8"])
    assert rc == 2 and capsys.readouterr().err.startswith("error:")
