import json

import pytest

from sweepsar.cli import load_area, load_keepouts, load_polygon, load_polygons, main
from sweepsar.export import to_geojson
from sweepsar.geo import LocalFrame, crosses_interior
from sweepsar.mission import plan_survey
from sweepsar.render import to_svg
from sweepsar.report import format_summary
from sweepsar.sorties import sorties_for, split_sorties

EXAMPLE = "examples/field_with_keepouts.geojson"


@pytest.fixture(scope="module")
def area():
    return load_area(EXAMPLE)


def _xy(points, ref):
    frame = LocalFrame((sum(p[0] for p in ref) / len(ref), sum(p[1] for p in ref) / len(ref)))
    return [frame.to_xy(*p) for p in points], frame


def test_loader_reads_inner_rings(area):
    outer, holes = area
    assert len(outer) == 5 and len(holes) == 2


def test_load_polygon_still_returns_only_the_outer_ring(area):
    assert load_polygon(EXAMPLE) == area[0]


def test_kml_inner_boundaries(tmp_path):
    ring = "80,13 80.002,13 80.002,13.002 80,13.002 80,13"
    hole = "80.0008,13.0008 80.0012,13.0008 80.0012,13.0012 80.0008,13.0012 80.0008,13.0008"
    path = tmp_path / "a.kml"
    path.write_text(
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Placemark><Polygon>'
        f"<outerBoundaryIs><LinearRing><coordinates>{ring}</coordinates></LinearRing></outerBoundaryIs>"
        f"<innerBoundaryIs><LinearRing><coordinates>{hole}</coordinates></LinearRing></innerBoundaryIs>"
        "</Polygon></Placemark></kml>",
        encoding="utf-8",
    )
    outer, holes = load_area(str(path))
    assert len(outer) == 5 and len(holes) == 1 and holes[0][0] == (13.0008, 80.0008)


def test_keepout_files_every_polygon_is_a_zone(tmp_path):
    f = tmp_path / "zones.geojson"

    def sq(x):
        return [[x, 13.0], [x + 0.0002, 13.0], [x + 0.0002, 13.0002], [x, 13.0002], [x, 13.0]]

    f.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [sq(80.0)]}},
        {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [sq(80.001)]}},
    ]}), encoding="utf-8")
    assert len(load_polygons(str(f))) == 2
    assert len(load_keepouts([str(f)])) == 2


def test_no_flown_segment_enters_a_zone_at_any_heading(area):
    outer, holes = area
    for heading in (0, 30, 45, 90, 135):
        for buffer_m in (0, 5, 15):
            plan = plan_survey(outer, 60, 10, heading_deg=heading, endurance_min=6,
                               holes=holes, keepout_buffer_m=buffer_m)
            raw, _ = _xy([p for h in holes for p in h], outer[:-1])
            paths = [plan.waypoints] + [s.waypoints for s in sorties_for(plan)]
            for path in paths:
                pts, frame = _xy(path, outer[:-1])
                for ring in holes + plan.holes_buffered:
                    r = [frame.to_xy(*p) for p in (ring[:-1] if ring[0] == ring[-1] else ring)]
                    for a, b in zip(pts, pts[1:]):
                        assert not crosses_interior(a, b, r)
            assert raw  # the zones were really there


def test_zones_reduce_area_and_report_them(area):
    outer, holes = area
    plain = plan_survey(outer, 60, 10)
    plan = plan_survey(outer, 60, 10, holes=holes)
    assert plan.area_m2 < plain.area_m2 - 2000  # pond + building are about 0.25 ha
    assert "keep-out" in format_summary(plan)
    assert "keep-out" not in format_summary(plain)


def _dist_to_ring(p, ring):
    best = float("inf")
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, ((p[0] - x1 - t * dx) ** 2 + (p[1] - y1 - t * dy) ** 2) ** 0.5)
    return best


def test_flown_points_keep_the_requested_margin(area):
    outer, holes = area
    plan = plan_survey(outer, 60, 10, heading_deg=90, holes=holes, keepout_buffer_m=25)
    pts, frame = _xy(plan.waypoints, outer[:-1])
    rings = [[frame.to_xy(*p) for p in h[:-1]] for h in holes]
    assert min(_dist_to_ring(p, r) for p in pts for r in rings) >= 24.9


def test_no_holes_is_unchanged(area):
    outer, _ = area
    a = plan_survey(outer, 60, 10, heading_deg=90)
    b = plan_survey(outer, 60, 10, heading_deg=90, holes=[])
    assert a.waypoints == b.waypoints and a.distance_m == b.distance_m
    assert a.router is None and a.holes == []


def test_bad_inputs(area):
    outer, holes = area
    with pytest.raises(ValueError, match="at least 3"):
        plan_survey(outer, 60, 10, holes=[[(13.0, 80.0), (13.1, 80.1)]])
    with pytest.raises(ValueError, match="negative"):
        plan_survey(outer, 60, 10, holes=holes, keepout_buffer_m=-1)
    cover = [(12.99, 79.99), (13.01, 79.99), (13.01, 80.01), (12.99, 80.01)]
    with pytest.raises(ValueError, match="cover the whole"):
        plan_survey(outer, 60, 10, holes=[cover])


def test_geojson_export_has_inner_rings(area):
    outer, holes = area
    gj = to_geojson(plan_survey(outer, 60, 10, holes=holes), outer)
    rings = gj["features"][0]["geometry"]["coordinates"]
    assert len(rings) == 3 and all(r[0] == r[-1] for r in rings)


def test_svg_draws_zones(area):
    outer, holes = area
    plan = plan_survey(outer, 60, 10, holes=holes)
    assert to_svg(plan, outer).count("#fb7185") >= 2 * len(holes)


def test_sorties_route_around_zones(area):
    outer, holes = area
    plan = plan_survey(outer, 60, 10, heading_deg=90, endurance_min=6, holes=holes)
    routed = sorties_for(plan)
    straight = split_sorties(plan.line_points, plan.speed_ms, plan.usable_endurance_s)
    assert len(routed) >= 1
    assert sum(s.distance_m for s in routed) >= sum(s.distance_m for s in straight) - 1e-6


def test_cli_with_keepouts_and_outputs(tmp_path, capsys):
    out = tmp_path / "p.geojson"
    rc = main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--heading", "90",
               "--endurance-min", "6", "--geojson-out", str(out)])
    text = capsys.readouterr().out
    assert rc == 0 and "keep-out:     2 zone(s)" in text
    assert len(json.loads(out.read_text(encoding="utf-8"))["features"][0]["geometry"]["coordinates"]) == 3


def test_cli_keepout_file_option(tmp_path, capsys):
    z = tmp_path / "z.geojson"
    z.write_text(
        json.dumps({"type": "Polygon", "coordinates": [[
            [80.0007, 13.0007], [80.0011, 13.0007], [80.0011, 13.0011], [80.0007, 13.0011], [80.0007, 13.0007]]]}),
        encoding="utf-8",
    )
    rc = main(["plan", "examples/field.geojson", "--altitude", "60", "--speed", "10",
               "--keepout", str(z), "--keepout-buffer", "3"])
    assert rc == 0 and "keep-out:     1 zone(s)" in capsys.readouterr().out
