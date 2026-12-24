"""Turn a search area into a survey mission with distance, time and battery estimates."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from .geo import LatLon, LocalFrame, is_simple, polygon_area_m2
from .planner import covered_area_m2, swath_width_m, sweep_lines, track_spacing_m
from .routing import detour, offset_vertices
from .sorties import split_sorties


@dataclass
class MissionPlan:
    waypoints: list[LatLon]
    altitude_m: float
    speed_ms: float
    area_m2: float
    line_count: int
    swath_m: float
    spacing_m: float
    distance_m: float
    flight_time_s: float
    usable_endurance_s: float | None  # None when no endurance was given
    fits_battery: bool | None
    # Keep-out zones. `holes` are as given; `holes_buffered` include the safety margin that the
    # flight lines and detours actually respect. `line_points` are the flight lines only (start,
    # end pairs), `waypoints` also hold the detour points that route around the zones.
    holes: list[list[LatLon]] = field(default_factory=list)
    holes_buffered: list[list[LatLon]] = field(default_factory=list)
    line_points: list[LatLon] = field(default_factory=list)
    router: Callable[[LatLon, LatLon], list[LatLon]] | None = field(
        default=None, repr=False, compare=False)
    # Optional time allowances (0 = the plain lower bound): per turn between flight lines and per
    # flight for takeoff, climb, descent and landing.
    turn_time_s: float = 0.0
    fixed_time_s: float = 0.0
    turns: int = 0


def require_finite(**values: float | None) -> None:
    for name, value in values.items():
        if value is not None and not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")


def plan_survey(
    polygon: list[LatLon],
    altitude_m: float,
    speed_ms: float,
    side_overlap: float = 0.7,
    heading_deg: float = 0.0,
    sensor_width_mm: float = 13.2,
    focal_length_mm: float = 8.8,
    endurance_min: float | None = None,
    reserve_fraction: float = 0.25,
    holes: list[list[LatLon]] | None = None,
    keepout_buffer_m: float = 5.0,
    turn_time_s: float = 0.0,
    fixed_time_s: float = 0.0,
) -> MissionPlan:
    """Plan a lawn-mower survey of `polygon` (lat, lon vertices).

    Flight time is path length / speed: it ignores climb, turns, wind and acceleration, so
    treat it as a lower bound. For a more realistic estimate add `turn_time_s` (seconds lost in
    each turn between lines) and `fixed_time_s` (seconds per flight for takeoff, climb, descent and
    landing). Both default to 0 and wind is never modelled. If `endurance_min` is given, `reserve_fraction` of it is held back.

    `holes` are keep-out zones (lat, lon rings): no flight line or detour enters one, and each is
    grown by `keepout_buffer_m` first. Zones are expected to be simple (non-self-intersecting)
    rings. Very concave zones grow imprecisely, so draw any margin you need into the ring itself.
    """
    require_finite(altitude_m=altitude_m, speed_ms=speed_ms, side_overlap=side_overlap,
                   heading_deg=heading_deg, sensor_width_mm=sensor_width_mm,
                   focal_length_mm=focal_length_mm, endurance_min=endurance_min,
                   reserve_fraction=reserve_fraction, keepout_buffer_m=keepout_buffer_m,
                   turn_time_s=turn_time_s, fixed_time_s=fixed_time_s)
    if speed_ms <= 0:
        raise ValueError("speed_ms must be positive")
    if endurance_min is not None and endurance_min <= 0:
        raise ValueError("endurance_min must be positive")
    if turn_time_s < 0 or fixed_time_s < 0:
        raise ValueError("turn_time_s and fixed_time_s must not be negative")
    if keepout_buffer_m < 0:
        raise ValueError("keepout_buffer_m must not be negative")
    if not 0 <= reserve_fraction < 1:
        raise ValueError("reserve_fraction must be in [0, 1)")
    if len(polygon) > 1 and polygon[0] == polygon[-1]:
        polygon = polygon[:-1]  # GeoJSON rings repeat the first vertex
    if len(polygon) < 3:
        raise ValueError("polygon needs at least 3 vertices")

    frame = LocalFrame((sum(p[0] for p in polygon) / len(polygon),
                        sum(p[1] for p in polygon) / len(polygon)))
    xy = [frame.to_xy(*p) for p in polygon]
    if not is_simple(xy):
        raise ValueError("the search area crosses itself")

    swath = swath_width_m(altitude_m, sensor_width_mm, focal_length_mm)
    spacing = track_spacing_m(swath, side_overlap)

    rings: list[list[LatLon]] = []
    for h in holes or []:
        h = h[:-1] if len(h) > 1 and h[0] == h[-1] else h
        if len(h) < 3:
            raise ValueError("a keep-out zone needs at least 3 vertices")
        rings.append(list(h))
    hole_xy = [[frame.to_xy(*p) for p in h] for h in rings]
    for hxy in hole_xy:
        if not is_simple(hxy):
            raise ValueError("a keep-out zone crosses itself")
    grown = [offset_vertices(h, keepout_buffer_m) if keepout_buffer_m else h for h in hole_xy]
    segments = sweep_lines(xy, spacing, heading_deg, holes=grown)

    if not segments:
        raise ValueError("no flight lines fit inside the search area")
    line_points = [pt for seg in segments for pt in seg]
    path = list(segments[0])
    for prev, seg in zip(segments, segments[1:]):
        hop = detour(prev[1], seg[0], grown, clearance_m=1.0) if grown else [prev[1], seg[0]]
        if hop is None:
            raise ValueError("no route around the keep-out zones between two flight lines")
        path.extend(hop[1:-1])
        path.extend(seg)
    distance = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    turns = len(segments) - 1
    flight_time = distance / speed_ms + turns * turn_time_s + fixed_time_s

    router = None
    if grown:
        def router(a: LatLon, b: LatLon) -> list[LatLon]:
            route = detour(frame.to_xy(*a), frame.to_xy(*b), grown, clearance_m=1.0)
            if route is None:
                raise ValueError("no route around the keep-out zones")
            return [a] + [frame.to_latlon(*q) for q in route[1:-1]] + [b]

    usable = None if endurance_min is None else endurance_min * 60.0 * (1.0 - reserve_fraction)
    # "Fits" must include flying back to launch. Ask the sortie splitter, so the two always agree.
    fits = None
    if usable is not None:
        try:
            fits = usable > 0 and len(split_sorties(
                [frame.to_latlon(*pt) for pt in line_points], speed_ms, usable,
                route=router, turn_s=turn_time_s, fixed_s=fixed_time_s)) == 1
        except ValueError:
            fits = False
    return MissionPlan(
        waypoints=[frame.to_latlon(*pt) for pt in path],
        altitude_m=altitude_m,
        speed_ms=speed_ms,
        area_m2=covered_area_m2(xy, hole_xy) if hole_xy else polygon_area_m2(xy),
        line_count=len(segments),
        swath_m=swath,
        spacing_m=spacing,
        distance_m=distance,
        flight_time_s=flight_time,
        usable_endurance_s=usable,
        fits_battery=fits,
        holes=[list(h) for h in rings],
        holes_buffered=[[frame.to_latlon(*p) for p in g] for g in grown],
        line_points=[frame.to_latlon(*pt) for pt in line_points],
        router=router,
        turn_time_s=turn_time_s,
        fixed_time_s=fixed_time_s,
        turns=turns,
    )
