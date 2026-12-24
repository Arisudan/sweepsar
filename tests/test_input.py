import json
import math
import re

import pytest

from sweepsar.cli import load_area, main
from sweepsar.mission import plan_survey
from sweepsar.patterns import plan_expanding_square
from sweepsar.render import to_svg
from sweepsar.sorties import sorties_for

SQUARE = [(13.0, 80.0), (13.0, 80.002), (13.002, 80.002), (13.002, 80.0)]
RING = [[lon, lat] for lat, lon in SQUARE + SQUARE[:1]]


def write(tmp_path, content, name="a.geojson", encoding="utf-8"):
    path = tmp_path / name
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding=encoding)
    return str(path)


def test_altitude_values_and_bom_are_accepted(tmp_path):
    ring = [[lon, lat, 5] for lon, lat in RING]
    path = write(tmp_path, {"type": "Polygon", "coordinates": [ring]}, encoding="utf-8-sig")
    assert load_area(path)[0][:4] == SQUARE


@pytest.mark.parametrize("content", [
    "[]",
    {"type": "Polygon", "coordinates": None},
    {"type": "Polygon", "coordinates": [[]]},
    {"type": "Polygon", "coordinates": [RING, RING[:2]]},
    {"type": "Polygon", "coordinates": [[[80, 113], [81, 113], [81, 114]]]},
    {"type": "Polygon", "coordinates": [[[179.999, 13], [-179.999, 13], [-179.999, 13.002]]]},
])
def test_bad_area_files_raise_value_error(tmp_path, content):
    with pytest.raises(ValueError):
        load_area(write(tmp_path, content))


@pytest.mark.parametrize("bad", [math.nan, math.inf])
@pytest.mark.parametrize("name", ["altitude_m", "speed_ms", "endurance_min", "keepout_buffer_m"])
def test_non_finite_parameters_are_rejected(name, bad):
    args = {"altitude_m": 60, "speed_ms": 10, name: bad}
    with pytest.raises(ValueError, match=name):
        plan_survey(SQUARE, **args)
    if name != "keepout_buffer_m":
        with pytest.raises(ValueError, match=name):
            plan_expanding_square((13.0, 80.0), 100, **args)


def test_too_many_flight_lines_is_rejected():
    with pytest.raises(ValueError, match="flight lines"):
        plan_survey(SQUARE, 0.001, 10)


def test_every_sortie_plan_uses_the_same_home(tmp_path):
    path = write(tmp_path, {"type": "Polygon", "coordinates": [RING]})
    assert main(["plan", path, "--altitude", "60", "--speed", "10", "--endurance-min", "3",
                 "--plan-out", str(tmp_path / "s.plan")]) == 0
    homes = [json.loads(p.read_text())["mission"]["plannedHomePosition"]
             for p in tmp_path.glob("s_*.plan")]
    assert len(homes) > 1
    assert all(h == homes[0] for h in homes)


def test_legend_stays_on_the_canvas():
    plan = plan_survey(SQUARE, 20, 8, endurance_min=2.5)
    sorties = sorties_for(plan)
    svg = to_svg(plan, SQUARE, sorties)
    assert len(sorties) > 8 and "more</text>" in svg
    assert min(float(x) for x in re.findall(r'x="(-?[\d.]+)"', svg)) >= 0
