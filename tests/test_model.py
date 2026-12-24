import json
from pathlib import Path

import pytest

from sweepsar.model import PlannerModel

EX = Path(__file__).parent.parent / "examples" / "flood_plain.geojson"


def loaded(**params):
    m = PlannerModel()
    m.load_area(str(EX))
    for k, v in params.items():
        setattr(m.params, k, v)
    return m


def test_summary_before_any_area():
    assert "Open or draw" in PlannerModel().summary()


def test_load_and_compute():
    m = loaded()
    assert m.compute()
    assert m.plan.line_count > 5
    assert "flight lines:" in m.summary()
    assert m.sorties is None  # no endurance given


def test_battery_creates_sorties():
    m = loaded(endurance_min=10, heading_deg=90, altitude_m=80, speed_ms=9)
    assert m.compute()
    assert len(m.sorties) == 3
    assert "sorties:      3" in m.summary()


def test_invalid_parameters_set_error_not_exception():
    m = loaded(speed_ms=0)
    assert m.compute() is False
    assert m.plan is None
    assert m.summary().startswith("error:")


def test_too_few_corners_is_an_error():
    m = PlannerModel()
    m.set_area([(13.0, 80.0), (13.1, 80.0)])
    assert m.compute() is False


def test_closed_ring_is_normalised():
    m = PlannerModel()
    m.set_area([(0.0, 0.0), (0.0, 0.01), (0.01, 0.01), (0.0, 0.0)])
    assert len(m.area) == 3


def test_exports(tmp_path):
    m = loaded()
    m.compute()
    m.export_geojson(str(tmp_path / "a.geojson"))
    m.export_svg(str(tmp_path / "a.svg"))
    written = m.export_plans(str(tmp_path / "a.plan"))
    assert written == [str(tmp_path / "a.plan")]
    assert json.loads((tmp_path / "a.geojson").read_text(encoding="utf-8"))["type"] == "FeatureCollection"
    assert (tmp_path / "a.svg").read_text(encoding="utf-8").startswith("<svg")


def test_exports_number_plans_per_sortie(tmp_path):
    m = loaded(endurance_min=10, heading_deg=90, altitude_m=80, speed_ms=9)
    m.compute()
    written = m.export_plans(str(tmp_path / "s.plan"))
    assert [Path(w).name for w in written] == ["s_1.plan", "s_2.plan", "s_3.plan"]


def test_export_without_plan_raises(tmp_path):
    with pytest.raises(ValueError, match="plan a survey first"):
        PlannerModel().export_geojson(str(tmp_path / "x.geojson"))


def test_keepouts_flow_through_the_model():
    from sweepsar.model import PlannerModel

    m = PlannerModel()
    m.load_area("examples/field_with_keepouts.geojson")
    assert len(m.holes) == 2
    m.params.endurance_min = 6
    assert m.compute() and m.plan.holes and m.sorties
    assert "keep-out" in m.summary()
    m.clear_keepouts()
    assert m.holes == [] and m.plan is None
    m.set_area(m.area)
    m.add_keepout([(13.0007, 80.0007), (13.0007, 80.0011), (13.0011, 80.0011)])
    assert len(m.holes) == 1
    with pytest.raises(ValueError):
        m.add_keepout([(13.0, 80.0), (13.1, 80.1)])
