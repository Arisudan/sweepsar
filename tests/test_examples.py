from pathlib import Path

import pytest

from sweepsar.cli import load_area, load_polygon, main
from sweepsar.mission import plan_survey

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.*"))


def test_examples_exist():
    assert len(EXAMPLES) >= 7


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_every_example_plans(path, capsys):
    outer, holes = load_area(str(path))
    assert len(outer) >= 4
    assert len(load_polygon(str(path))) == len(outer)
    plan = plan_survey(outer, altitude_m=60, speed_ms=10, holes=holes)
    assert plan.distance_m > 0
    assert main(["plan", str(path), "--altitude", "60", "--speed", "10"]) == 0
    assert "flight lines:" in capsys.readouterr().out


def test_kml_keepout_example_has_one_hole():
    kml = Path(__file__).parent.parent / "examples" / "field_with_keepout.kml"
    outer, holes = load_area(str(kml))
    assert len(outer) == 5 and len(holes) == 1
