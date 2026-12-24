import xml.etree.ElementTree as ET
from pathlib import Path

from sweepsar.cli import main
from sweepsar.geo import LocalFrame
from sweepsar.mission import plan_survey
from sweepsar.render import to_svg


def _plan():
    f = LocalFrame((13.0, 80.0))
    area = [f.to_latlon(x, y) for x, y in [(0, 0), (200, 0), (200, 200), (0, 200)]]
    return area, plan_survey(area, altitude_m=60, speed_ms=10)


def test_svg_is_valid_xml_with_expected_shapes():
    area, plan = _plan()
    root = ET.fromstring(to_svg(plan, area))
    ns = "{http://www.w3.org/2000/svg}"
    assert root.tag == ns + "svg"
    assert root.get("role") == "img"
    assert root.get("aria-labelledby") == "svg-title svg-desc"
    assert root.find(ns + "title").get("id") == "svg-title"
    assert root.find(ns + "title").text == "SweepSAR survey preview"
    desc = root.find(ns + "desc")
    assert desc.get("id") == "svg-desc"
    assert desc.text == (
        f"Survey of {plan.area_m2 / 10_000:.2f} ha: {plan.line_count} flight lines, "
        f"{plan.distance_m / 1000:.2f} km, {plan.flight_time_s / 60:.1f} min, 1 sortie."
    )
    assert len(root.findall(ns + "polygon")) == 1
    assert len(root.findall(ns + "polyline")) == 1
    assert len(root.findall(ns + "circle")) == 2


def test_polyline_has_one_point_per_waypoint():
    area, plan = _plan()
    root = ET.fromstring(to_svg(plan, area))
    pts = root.find("{http://www.w3.org/2000/svg}polyline").get("points").split()
    assert len(pts) == len(plan.waypoints)


def test_svg_mentions_summary_and_scale():
    area, plan = _plan()
    svg = to_svg(plan, area)
    assert "8 lines" in svg
    assert " m</text>" in svg


def test_cli_writes_svg(tmp_path):
    out = tmp_path / "s.svg"
    ex = str(Path(__file__).parent.parent / "examples" / "field.geojson")
    assert main(["plan", ex, "--altitude", "60", "--speed", "10", "--svg-out", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("<svg")


def test_sorties_get_one_polyline_each_and_a_legend():
    from sweepsar.sorties import split_sorties

    area, plan = _plan()
    sorties = split_sorties(plan.waypoints, plan.speed_ms, usable_s=120)
    assert len(sorties) > 1
    svg = to_svg(plan, area, sorties)
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    assert len(root.findall(ns + "polyline")) == len(sorties)
    assert "Sortie 1" in svg


def test_single_sortie_is_drawn_as_one_path():
    from sweepsar.sorties import split_sorties

    area, plan = _plan()
    one = split_sorties(plan.waypoints, plan.speed_ms, usable_s=10_000)
    root = ET.fromstring(to_svg(plan, area, one))
    assert len(root.findall("{http://www.w3.org/2000/svg}polyline")) == 1
