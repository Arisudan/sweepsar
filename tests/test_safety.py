import dataclasses
import math

import pytest

from sweepsar.cli import main
from sweepsar.mission import plan_survey
from sweepsar.model import PlannerModel
from sweepsar.patterns import plan_expanding_square
from sweepsar.routing import offset_vertices
from sweepsar.sorties import sorties_for

SQUARE = [(13.0, 80.0), (13.0, 80.002), (13.002, 80.002), (13.002, 80.0)]


def test_changed_parameters_mark_the_plan_stale():
    model = PlannerModel()
    model.set_area(SQUARE)
    assert model.compute() and not model.stale
    model.params = dataclasses.replace(model.params, altitude_m=120.0)
    assert model.stale


def test_square_battery_verdict_counts_the_return():
    m = plan_expanding_square((13.0, 80.0), 80, 60, 8, endurance_min=3.34)
    assert m.flight_time_s <= m.usable_endurance_s
    assert m.fits_battery is False


def test_plan_verdict_agrees_with_the_sortie_split():
    for endurance in (4, 4.5, 5, 6, 8, 12):
        m = plan_survey(SQUARE, 60, 10, endurance_min=endurance)
        assert m.fits_battery == (len(sorties_for(m)) == 1), endurance


def test_older_sortie_files_are_reported(tmp_path, capsys):
    area = tmp_path / "a.geojson"
    ring = [[lon, lat] for lat, lon in SQUARE + SQUARE[:1]]
    area.write_text('{"type":"Polygon","coordinates":[%s]}' % ring)
    (tmp_path / "s_9.plan").write_text("{}")
    assert main(["plan", str(area), "--altitude", "60", "--speed", "10",
                 "--plan-out", str(tmp_path / "s.plan")]) == 0
    assert "s_9.plan" in capsys.readouterr().err


def _distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def test_sharp_corner_keeps_the_full_margin():
    spike = [(-60.0, -4.0), (80.0, 0.0), (-60.0, 4.0)]
    grown = offset_vertices(spike, 10.0)
    for a, b in zip(grown, grown[1:] + grown[:1]):
        for tip in spike:
            assert _distance(tip, a, b) >= 9.99


def test_app_refuses_to_export_after_a_setting_changed(tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    from sweepsar import gui

    try:
        app = gui.App()
    except tk.TclError:
        pytest.skip("no display")
    try:
        warnings = []
        target = tmp_path / "survey.svg"
        monkeypatch.setattr(gui.messagebox, "showwarning", lambda *a, **k: warnings.append(a))
        monkeypatch.setattr(gui.filedialog, "asksaveasfilename", lambda **k: str(target))
        app.model.set_area(SQUARE)
        app.plan()
        app.vars["altitude_m"].set("120")
        app.export("svg")
        assert warnings and not target.exists()
        app.plan()
        app.export("svg")
        assert target.exists()
    finally:
        app.destroy()
