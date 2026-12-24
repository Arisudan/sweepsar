import json
from pathlib import Path

import pytest

from sweepsar import __version__
from sweepsar.cli import load_polygon, main

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "field.geojson")


def test_load_polygon_swaps_to_lat_lon():
    poly = load_polygon(EXAMPLE)
    assert poly[0] == (13.0, 80.0)
    assert len(poly) == 5


def test_plan_prints_summary_and_writes_files(tmp_path, capsys):
    gj, plan = tmp_path / "o.geojson", tmp_path / "o.plan"
    code = main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "20",
                 "--geojson-out", str(gj), "--plan-out", str(plan)])
    out = capsys.readouterr().out
    assert code == 0
    assert "flight lines: 8" in out
    assert "battery:      OK" in out
    assert json.loads(gj.read_text(encoding="utf-8"))["type"] == "FeatureCollection"
    assert json.loads(plan.read_text(encoding="utf-8"))["fileType"] == "Plan"


def test_plan_json_output_with_exports(tmp_path, capsys):
    gj, plan, svg = tmp_path / "o.geojson", tmp_path / "o.plan", tmp_path / "o.svg"
    code = main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "20",
                 "--json", "--geojson-out", str(gj), "--plan-out", str(plan), "--svg-out", str(svg)])
    captured = capsys.readouterr()

    assert code == 0
    summary = json.loads(captured.out)
    assert captured.err == ""
    assert summary["line_count"] == 8
    assert summary["fits_battery"] is True
    assert summary["sorties"][0]["flight_time_s"] > 0
    assert json.loads(gj.read_text())["type"] == "FeatureCollection"
    assert json.loads(plan.read_text())["fileType"] == "Plan"
    assert svg.read_text().startswith("<svg")


def test_battery_warning(capsys):
    main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "2"])
    assert "DOES NOT FIT" in capsys.readouterr().out


@pytest.mark.parametrize("endurance_min", ["0", "-3"])
def test_non_positive_endurance_is_reported(capsys, endurance_min):
    assert main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min",
                 endurance_min]) == 2
    assert capsys.readouterr().err.strip() == "error: endurance_min must be positive"


def test_missing_file_is_an_error(capsys):
    assert main(["plan", "nope.geojson", "--altitude", "60", "--speed", "10"]) == 2
    assert "error:" in capsys.readouterr().err


def test_no_polygon_is_an_error(tmp_path, capsys):
    f = tmp_path / "pt.geojson"
    f.write_text(json.dumps({"type": "Point", "coordinates": [80.0, 13.0]}), encoding="utf-8")
    assert main(["plan", str(f), "--altitude", "60", "--speed", "10"]) == 2
    assert "no Polygon" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"sweepsar {__version__}"


def test_subcommand_required():
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_short_battery_splits_into_numbered_plan_files(tmp_path, capsys):
    plan = tmp_path / "s.plan"
    assert main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "2",
                 "--plan-out", str(plan)]) == 0
    out = capsys.readouterr().out
    files = sorted(p.name for p in tmp_path.glob("s_*.plan"))
    assert "sorties:" in out
    assert len(files) > 1 and files[0] == "s_1.plan"
    assert not plan.exists()
    assert json.loads((tmp_path / files[0]).read_text(encoding="utf-8"))["fileType"] == "Plan"


def test_one_sortie_writes_the_plain_plan_file(tmp_path, capsys):
    plan = tmp_path / "s.plan"
    main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "20",
          "--plan-out", str(plan)])
    assert "sorties:      1" in capsys.readouterr().out
    assert plan.exists()


def test_short_battery_splits_into_numbered_csv_files(tmp_path, capsys):
    csv_out = tmp_path / "s.csv"
    assert main(["plan", EXAMPLE, "--altitude", "60", "--speed", "10", "--endurance-min", "2",
                 "--csv-out", str(csv_out)]) == 0
    files = sorted(tmp_path.glob("s_*.csv"))
    assert "sorties:" in capsys.readouterr().out
    assert len(files) > 1 and files[0].name == "s_1.csv"
    assert not csv_out.exists()
    rows = files[0].read_text().splitlines()
    assert rows[0] == "index,lat,lon,altitude_m"
    assert len(rows) > 1


def test_square_writes_csv(tmp_path):
    csv_out = tmp_path / "square.csv"
    assert main(["square", "--center", "13,80", "--radius", "100", "--altitude", "60",
                 "--speed", "10", "--csv-out", str(csv_out)]) == 0
    assert csv_out.read_text().splitlines()[0] == "index,lat,lon,altitude_m"


def test_kml_matches_geojson():
    kml = str(Path(__file__).parent.parent / "examples" / "field.kml")
    assert load_polygon(kml) == load_polygon(EXAMPLE)


def test_kml_without_polygon_is_an_error(tmp_path, capsys):
    f = tmp_path / "x.kml"
    f.write_text('<kml xmlns="http://www.opengis.net/kml/2.2"><Placemark/></kml>', encoding="utf-8")
    assert main(["plan", str(f), "--altitude", "60", "--speed", "10"]) == 2
    assert "no Polygon" in capsys.readouterr().err


def test_malformed_kml_is_an_error(tmp_path, capsys):
    f = tmp_path / "bad.kml"
    f.write_text("<kml><oops", encoding="utf-8")
    assert main(["plan", str(f), "--altitude", "60", "--speed", "10"]) == 2
    assert "error:" in capsys.readouterr().err


def test_non_ascii_geojson_and_keepout_roundtrip_under_utf8(tmp_path, capsys):
    area = tmp_path / "area.geojson"
    keepout = tmp_path / "keepout.geojson"
    area.write_text(
        json.dumps(
            {
                "type": "Feature",
                "properties": {"name": "Chennai \u2013 flood plain"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[80.0, 13.0], [80.002, 13.0], [80.002, 13.002], [80.0, 13.002], [80.0, 13.0]]],
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    keepout.write_text(
        json.dumps(
            {
                "type": "Feature",
                "properties": {"name": "P\u00f6nd \u2014 no-fly"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[80.0008, 13.0008], [80.0012, 13.0008], [80.0012, 13.0012], [80.0008, 13.0012], [80.0008, 13.0008]]],
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    gj_out, svg_out, plan_out = tmp_path / "out.geojson", tmp_path / "out.svg", tmp_path / "out.plan"
    code = main([
        "plan", str(area),
        "--keepout", str(keepout),
        "--altitude", "60", "--speed", "10",
        "--geojson-out", str(gj_out),
        "--svg-out", str(svg_out),
        "--plan-out", str(plan_out),
    ])
    assert code == 0
    assert "flight lines:" in capsys.readouterr().out
    assert json.loads(gj_out.read_text(encoding="utf-8"))["type"] == "FeatureCollection"
    assert svg_out.read_text(encoding="utf-8").startswith("<svg")
    assert json.loads(plan_out.read_text(encoding="utf-8"))["fileType"] == "Plan"
