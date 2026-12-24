"""Command line entry point: `sweepsar plan AREA.geojson --altitude 60 --speed 8`."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from . import __version__
from .export import stale_exports, to_csv, to_geojson, to_qgc_plan
from .geo import LatLon
from .mission import plan_survey
from .patterns import bounding_polygon, plan_expanding_square
from .render import to_svg
from .report import format_summary, summary_dict
from .sorties import sorties_for


def _tag(node: ET.Element) -> str:
    return node.tag.rsplit("}", 1)[-1]


def _kml_ring(node: ET.Element) -> list[LatLon]:
    pts = []
    for tok in (node.text or "").split():
        lon, lat = tok.split(",")[:2]
        pts.append((float(lat), float(lon)))
    return pts


def _kml_polygons(path: str) -> list[list[list[LatLon]]]:
    """Every Polygon in a KML file (trusted local files only): [outer, hole, hole, ...]."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"invalid KML: {exc}") from exc
    polygons = []
    for poly in root.iter():
        if _tag(poly) != "Polygon":
            continue
        outer: list[list[LatLon]] = []
        holes: list[list[LatLon]] = []
        for boundary in poly.iter():
            kind = _tag(boundary)
            if kind not in ("outerBoundaryIs", "innerBoundaryIs"):
                continue
            for node in boundary.iter():
                if _tag(node) == "coordinates" and node.text:
                    if kind == "outerBoundaryIs":
                        outer.append(_kml_ring(node))
                    else:
                        holes.append(_kml_ring(node))
        if not outer:  # no boundary wrappers: take the first coordinates element
            for node in poly.iter():
                if _tag(node) == "coordinates" and node.text:
                    outer.append(_kml_ring(node))
                    break
        if outer:
            polygons.append([outer[0]] + holes)
    return polygons


def _geojson_polygons(path: str) -> list[list[list[LatLon]]]:
    with open(path, encoding="utf-8-sig") as fh:  # many Windows tools write a BOM
        obj = json.load(fh)
    if obj.get("type") == "FeatureCollection":
        geoms = [f.get("geometry") or {} for f in obj.get("features", [])]
    elif obj.get("type") == "Feature":
        geoms = [obj.get("geometry") or {}]
    else:
        geoms = [obj]
    return [
        [[(float(c[1]), float(c[0])) for c in ring] for ring in g["coordinates"]]  # c[2]: altitude, unused
        for g in geoms
        if g.get("type") == "Polygon"
    ]


def _check_ring(ring: list[LatLon]) -> None:
    corners = ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring
    if len(corners) < 3:
        raise ValueError("every polygon ring needs at least 3 corners")
    if not all(-90 <= lat <= 90 and -180 <= lon <= 180 for lat, lon in ring):
        raise ValueError("latitude must be within -90..90 and longitude within -180..180 "
                         "(GeoJSON and KML list longitude first)")
    lons = [lon for _, lon in ring]
    if max(lons) - min(lons) > 180:
        raise ValueError("areas that cross the 180 degree meridian are not supported")


def load_polygons(path: str) -> list[tuple[list[LatLon], list[list[LatLon]]]]:
    """Every Polygon in a GeoJSON or KML file as (outer ring, [hole rings]), in (lat, lon)."""
    kind = "KML" if path.lower().endswith(".kml") else "GeoJSON"
    try:
        rings = _kml_polygons(path) if kind == "KML" else _geojson_polygons(path)
    except (AttributeError, TypeError, IndexError, KeyError) as exc:
        raise ValueError(f"malformed {kind} file: {type(exc).__name__}: {exc}") from exc
    for polygon in rings:
        for ring in polygon:
            _check_ring(ring)
    if not rings:
        raise ValueError(f"no Polygon found in the {kind} file")
    return [(r[0], r[1:]) for r in rings]


def load_area(path: str) -> tuple[list[LatLon], list[list[LatLon]]]:
    """The first Polygon of a file: its outer ring and its holes (keep-out zones)."""
    return load_polygons(path)[0]


def load_polygon(path: str) -> list[LatLon]:
    """Outer ring of the first Polygon found in a GeoJSON or KML file, as (lat, lon) vertices."""
    return load_area(path)[0]


def load_keepouts(paths: list[str]) -> list[list[LatLon]]:
    """Every Polygon in each file, taken as a keep-out zone."""
    return [outer for path in paths for outer, _ in load_polygons(path)]


def _report_written(out: Path, written: list[str]) -> None:
    """Say what was written (on stderr, so --json output stays clean) and flag older files."""
    if len(written) > 1:
        print("wrote: " + ", ".join(written), file=sys.stderr)
    stale = stale_exports(out, written)
    if stale:
        print(f"warning: older files from an earlier export are still in {out.parent}: "
              f"{', '.join(stale)}. Do not load them.", file=sys.stderr)


def cmd_plan(args: argparse.Namespace) -> int:
    area, holes = load_area(args.area)
    holes = holes + load_keepouts(args.keepout or [])
    m = plan_survey(
        area, args.altitude, args.speed, args.side_overlap, args.heading,
        args.sensor_width, args.focal_length, args.endurance_min, args.reserve,
        holes=holes, keepout_buffer_m=args.keepout_buffer,
        turn_time_s=args.turn_time, fixed_time_s=args.flight_overhead,
    )
    if args.geojson_out:
        with open(args.geojson_out, "w", encoding="utf-8") as fh:
            json.dump(to_geojson(m, area), fh, indent=2)
    sorties = None
    if m.usable_endurance_s is not None:
        sorties = sorties_for(m)
    if args.svg_out:
        Path(args.svg_out).write_text(to_svg(m, area, sorties), encoding="utf-8")
    if args.plan_out:
        out = Path(args.plan_out)
        written = []
        if sorties and len(sorties) > 1:
            for i, so in enumerate(sorties, start=1):
                part = out.with_name(f"{out.stem}_{i}{out.suffix}")
                data = to_qgc_plan(dataclasses.replace(m, waypoints=so.waypoints), home=m.waypoints[0])
                part.write_text(json.dumps(data, indent=2), encoding="utf-8")
                written.append(str(part))
        else:
            out.write_text(json.dumps(to_qgc_plan(m), indent=2), encoding="utf-8")
            written.append(str(out))
        _report_written(out, written)
    if args.csv_out:
        out = Path(args.csv_out)
        written = []
        if sorties and len(sorties) > 1:
            for i, so in enumerate(sorties, start=1):
                part = out.with_name(f"{out.stem}_{i}{out.suffix}")
                part.write_text(to_csv(dataclasses.replace(m, waypoints=so.waypoints)), encoding="utf-8")
                written.append(str(part))
        else:
            out.write_text(to_csv(m), encoding="utf-8")
            written.append(str(out))
        _report_written(out, written)
    if args.json_output:
        print(json.dumps(summary_dict(m, sorties)))
    else:
        print(format_summary(m, sorties))
    return 0


def _parse_latlon(text: str) -> LatLon:
    try:
        lat, lon = (float(v) for v in text.split(","))
    except ValueError:
        raise ValueError(f"expected LAT,LON such as 13.0827,80.2707, got {text!r}") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("latitude must be within -90..90 and longitude within -180..180")
    return lat, lon


def cmd_square(args: argparse.Namespace) -> int:
    m = plan_expanding_square(
        _parse_latlon(args.center), args.radius, args.altitude, args.speed, args.side_overlap,
        args.heading, args.sensor_width, args.focal_length, args.endurance_min, args.reserve,
        turn_time_s=args.turn_time, fixed_time_s=args.flight_overhead,
    )
    area = bounding_polygon(m)
    if args.geojson_out:
        with open(args.geojson_out, "w", encoding="utf-8") as fh:
            json.dump(to_geojson(m, area), fh, indent=2)
    if args.svg_out:
        Path(args.svg_out).write_text(to_svg(m, area), encoding="utf-8")
    if args.plan_out:
        Path(args.plan_out).write_text(json.dumps(to_qgc_plan(m), indent=2), encoding="utf-8")
    if args.csv_out:
        Path(args.csv_out).write_text(to_csv(m), encoding="utf-8")
    if args.json_output:
        print(json.dumps(summary_dict(m), indent=2, allow_nan=False))
    else:
        print(format_summary(m))
        print("pattern:      expanding square from the datum (first waypoint); get to the datum first")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sweepsar", description=__doc__)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan", help="plan a lawn-mower survey of a GeoJSON polygon")
    s.add_argument("area", help="GeoJSON or KML file containing the search-area Polygon")
    s.add_argument("--altitude", type=float, required=True, help="flight altitude in metres")
    s.add_argument("--speed", type=float, required=True, help="ground speed in m/s")
    s.add_argument("--side-overlap", type=float, default=0.7, help="side overlap 0-1 (default 0.7)")
    s.add_argument("--heading", type=float, default=0.0,
                   help="flight-line direction, degrees clockwise from north (default 0)")
    s.add_argument("--sensor-width", type=float, default=13.2, help="sensor width in mm")
    s.add_argument("--focal-length", type=float, default=8.8, help="focal length in mm")
    s.add_argument("--endurance-min", type=float, help="battery endurance in minutes")
    s.add_argument("--reserve", type=float, default=0.25, help="battery reserve fraction")
    s.add_argument("--keepout", action="append", metavar="FILE",
                   help="GeoJSON/KML whose polygons are keep-out zones (repeatable); holes in the "
                        "area file are used too")
    s.add_argument("--keepout-buffer", type=float, default=5.0,
                   help="safety margin around keep-out zones in metres (default 5)")
    s.add_argument("--turn-time", type=float, default=0.0, metavar="SEC",
                   help="seconds lost in each turn between lines (default 0, plain lower bound)")
    s.add_argument("--flight-overhead", type=float, default=0.0, metavar="SEC",
                   help="seconds per flight for takeoff, climb, descent and landing (default 0)")
    s.add_argument("--geojson-out", help="write area and path as GeoJSON")
    s.add_argument("--svg-out", help="write an offline SVG preview of the survey")
    s.add_argument("--plan-out", help="write a QGroundControl .plan file")
    s.add_argument("--json", dest="json_output", action="store_true",
                   help="print the summary as machine-readable JSON")
    s.add_argument("--csv-out", help="write waypoint coordinates and altitude as CSV")
    s.set_defaults(func=cmd_plan)
    q = sub.add_parser("square", help="expanding-square search around a last-known point")
    q.add_argument("--center", required=True, metavar="LAT,LON", help="datum: the last known point")
    q.add_argument("--radius", type=float, required=True,
                   help="half the side of the square to cover, in metres")
    q.add_argument("--altitude", type=float, required=True, help="flight altitude in metres")
    q.add_argument("--speed", type=float, required=True, help="ground speed in m/s")
    q.add_argument("--side-overlap", type=float, default=0.7, help="overlap between tracks 0-1 (default 0.7)")
    q.add_argument("--heading", type=float, default=0.0,
                   help="direction of the first leg, degrees clockwise from north (default 0)")
    q.add_argument("--sensor-width", type=float, default=13.2, help="sensor width in mm")
    q.add_argument("--focal-length", type=float, default=8.8, help="focal length in mm")
    q.add_argument("--endurance-min", type=float, help="battery endurance in minutes")
    q.add_argument("--reserve", type=float, default=0.25, help="battery reserve fraction")
    q.add_argument("--turn-time", type=float, default=0.0, metavar="SEC", help="seconds lost per turn")
    q.add_argument("--flight-overhead", type=float, default=0.0, metavar="SEC",
                   help="seconds per flight for takeoff, climb, descent and landing")
    q.add_argument("--geojson-out", help="write area and path as GeoJSON")
    q.add_argument("--svg-out", help="write an offline SVG preview")
    q.add_argument("--plan-out", help="write a QGroundControl .plan file")
    q.add_argument("--json", dest="json_output", action="store_true",
                   help="print the summary as machine-readable JSON")
    q.add_argument("--csv-out", help="write waypoint coordinates and altitude as CSV")
    q.set_defaults(func=cmd_square)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
