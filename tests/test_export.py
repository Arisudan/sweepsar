import csv
import json
from io import StringIO

from sweepsar.export import to_csv, to_geojson, to_qgc_plan
from sweepsar.geo import LocalFrame
from sweepsar.mission import plan_survey


def _plan():
    f = LocalFrame((13.0, 80.0))
    area = [f.to_latlon(x, y) for x, y in [(0, 0), (200, 0), (200, 200), (0, 200)]]
    return area, plan_survey(area, altitude_m=60, speed_ms=10)


def test_geojson_structure():
    area, plan = _plan()
    gj = to_geojson(plan, area)
    poly, path = gj["features"]
    assert poly["geometry"]["type"] == "Polygon"
    ring = poly["geometry"]["coordinates"][0]
    assert ring[0] == ring[-1]
    assert path["geometry"]["type"] == "LineString"
    assert len(path["geometry"]["coordinates"]) == len(plan.waypoints)
    lon, lat = path["geometry"]["coordinates"][0]
    assert abs(lat - 13.0) < 0.01 and abs(lon - 80.0) < 0.01  # GeoJSON is [lon, lat]
    json.dumps(gj)


def test_qgc_plan_structure():
    _, plan = _plan()
    q = to_qgc_plan(plan)
    items = q["mission"]["items"]
    assert q["fileType"] == "Plan"
    assert len(items) == len(plan.waypoints)
    assert [i["doJumpId"] for i in items] == list(range(1, len(items) + 1))
    assert all(i["command"] == 16 and i["frame"] == 3 for i in items)
    assert items[0]["params"][4:] == [*plan.waypoints[0], 60]
    assert q["mission"]["cruiseSpeed"] == 10
    json.dumps(q)


def test_qgc_plan_has_no_takeoff_or_rtl():
    _, plan = _plan()
    commands = {i["command"] for i in to_qgc_plan(plan)["mission"]["items"]}
    assert commands == {16}


def test_csv_header_and_waypoints():
    _, plan = _plan()
    rows = list(csv.reader(StringIO(to_csv(plan))))
    assert rows[0] == ["index", "lat", "lon", "altitude_m"]
    assert len(rows) == len(plan.waypoints) + 1
    assert rows[1] == [
        "1", f"{plan.waypoints[0][0]:.7f}", f"{plan.waypoints[0][1]:.7f}", "60"
    ]
