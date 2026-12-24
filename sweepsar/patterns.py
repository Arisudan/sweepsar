"""Search patterns that start at a point instead of covering a polygon (expanding square)."""

from __future__ import annotations

import math

from .geo import LatLon, LocalFrame
from .mission import MissionPlan, require_finite
from .planner import swath_width_m, track_spacing_m

MAX_LEGS = 1000


def expanding_square_xy(spacing_m: float, radius_m: float, heading_deg: float = 0.0) -> list[tuple[float, float]]:
    """Corner points (metres east/north of the datum) of a clockwise expanding square.

    Leg lengths are 1, 1, 2, 2, 3, 3, ... times `spacing_m`, turning right 90 degrees after each
    leg, so neighbouring tracks are `spacing_m` apart. The pattern grows until it covers a square
    of at least `2 * radius_m` on a side. `heading_deg` is the direction of the first leg.
    """
    if spacing_m <= 0 or radius_m <= 0:
        raise ValueError("spacing and radius must be positive")
    pts = [(0.0, 0.0)]
    bearing = math.radians(heading_deg)
    side = 2 * radius_m
    i = 0
    while True:
        length = (i // 2 + 1) * spacing_m
        x, y = pts[-1]
        pts.append((x + length * math.sin(bearing), y + length * math.cos(bearing)))
        bearing += math.pi / 2  # turn right
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if max(xs) - min(xs) >= side - 1e-9 and max(ys) - min(ys) >= side - 1e-9:
            break
        i += 1
        if i >= MAX_LEGS:
            raise ValueError(f"radius is too large for this spacing (more than {MAX_LEGS} legs)")
    return pts


def plan_expanding_square(
    center: LatLon,
    radius_m: float,
    altitude_m: float,
    speed_ms: float,
    side_overlap: float = 0.7,
    heading_deg: float = 0.0,
    sensor_width_mm: float = 13.2,
    focal_length_mm: float = 8.8,
    endurance_min: float | None = None,
    reserve_fraction: float = 0.25,
    turn_time_s: float = 0.0,
    fixed_time_s: float = 0.0,
) -> MissionPlan:
    """Expanding-square search starting at `center` (the last known point).

    Covers at least a square of side `2 * radius_m`. The first waypoint is the datum itself, so
    the aircraft has to get there first. Flight time is a lower bound, as for `plan_survey`; the
    pattern is one continuous flight and is not split into sorties.
    """
    require_finite(radius_m=radius_m, altitude_m=altitude_m, speed_ms=speed_ms,
                   side_overlap=side_overlap, heading_deg=heading_deg, sensor_width_mm=sensor_width_mm,
                   focal_length_mm=focal_length_mm, endurance_min=endurance_min,
                   reserve_fraction=reserve_fraction, turn_time_s=turn_time_s, fixed_time_s=fixed_time_s)
    if speed_ms <= 0:
        raise ValueError("speed_ms must be positive")
    if not 0 <= reserve_fraction < 1:
        raise ValueError("reserve_fraction must be in [0, 1)")
    if turn_time_s < 0 or fixed_time_s < 0:
        raise ValueError("turn_time_s and fixed_time_s must not be negative")
    if endurance_min is not None and endurance_min <= 0:
        raise ValueError("endurance_min must be positive")
    swath = swath_width_m(altitude_m, sensor_width_mm, focal_length_mm)
    spacing = track_spacing_m(swath, side_overlap)
    if spacing <= 0:
        raise ValueError("track spacing is zero: lower the side overlap")
    xy = expanding_square_xy(spacing, radius_m, heading_deg)
    frame = LocalFrame(center)
    distance = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
    legs = len(xy) - 1
    turns = legs - 1
    flight_time = distance / speed_ms + turns * turn_time_s + fixed_time_s
    xs, ys = [p[0] for p in xy], [p[1] for p in xy]
    area = (max(xs) - min(xs)) * (max(ys) - min(ys))
    usable = None if endurance_min is None else endurance_min * 60.0 * (1.0 - reserve_fraction)
    waypoints = [frame.to_latlon(*p) for p in xy]
    return MissionPlan(
        waypoints=waypoints,
        altitude_m=altitude_m,
        speed_ms=speed_ms,
        area_m2=area,
        line_count=legs,
        swath_m=swath,
        spacing_m=spacing,
        distance_m=distance,
        flight_time_s=flight_time,
        usable_endurance_s=usable,
        # Include the flight back from the last waypoint to the launch point.
        fits_battery=None if usable is None
        else flight_time + math.dist(xy[-1], xy[0]) / speed_ms <= usable,
        line_points=waypoints,
        turn_time_s=turn_time_s,
        fixed_time_s=fixed_time_s,
        turns=turns,
    )


def bounding_polygon(plan: MissionPlan) -> list[LatLon]:
    """Rectangle around the pattern, for exports and pictures that expect an area outline."""
    lats = [p[0] for p in plan.waypoints]
    lons = [p[1] for p in plan.waypoints]
    s, n, w, e = min(lats), max(lats), min(lons), max(lons)
    return [(s, w), (s, e), (n, e), (n, w)]
