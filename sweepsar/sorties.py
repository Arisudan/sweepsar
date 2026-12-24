"""Split a survey into battery-sized sorties that each start and end at a launch point."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .geo import LatLon, haversine_m

Route = Callable[[LatLon, LatLon], list[LatLon]]


@dataclass
class Sortie:
    waypoints: list[LatLon]
    distance_m: float  # including the legs from and back to the launch point
    flight_time_s: float


def _leg(a: LatLon, b: LatLon) -> float:
    return haversine_m(a, b)


def split_sorties(
    waypoints: list[LatLon],
    speed_ms: float,
    usable_s: float,
    home: LatLon | None = None,
    route: Route | None = None,
    turn_s: float = 0.0,
    fixed_s: float = 0.0,
) -> list[Sortie]:
    """Greedily group flight lines (waypoint pairs) into sorties of at most `usable_s` seconds.

    `home` is the launch/recovery point (default: the first waypoint). Each sortie's time counts
    the transit from home to its first line and back from its last line. Raises ValueError if
    even a single line plus the round trip cannot fit.

    `route(a, b)` optionally returns the points of a path from a to b that avoids keep-out
    zones (including a and b). Without it every transit is a straight line. The transits from and
    to `home` are counted in the time but, as before, are not part of the sortie's waypoints.

    `turn_s` is added for every turn between two lines of a sortie and `fixed_s` once per sortie
    (takeoff, climb, descent, landing). Both default to 0.
    """
    if speed_ms <= 0:
        raise ValueError("speed_ms must be positive")
    if usable_s <= 0:
        raise ValueError("usable_s must be positive")
    if len(waypoints) < 2 or len(waypoints) % 2:
        raise ValueError("waypoints must be a non-empty list of line start/end pairs")
    home = home or waypoints[0]
    lines = [(waypoints[i], waypoints[i + 1]) for i in range(0, len(waypoints), 2)]
    go = route or (lambda a, b: [a, b])

    def length(points: list[LatLon]) -> float:
        return sum(_leg(a, b) for a, b in zip(points, points[1:]))

    def trace(group: list[tuple[LatLon, LatLon]]) -> list[LatLon]:
        pts = list(group[0])
        for line in group[1:]:
            pts.extend(go(pts[-1], line[0])[1:-1])
            pts.extend(line)
        return pts

    def path_length(group: list[tuple[LatLon, LatLon]]) -> float:
        pts = trace(group)
        return length(go(home, pts[0])) + length(go(pts[-1], home)) + length(pts)

    def seconds(group: list[tuple[LatLon, LatLon]]) -> float:
        return path_length(group) / speed_ms + (len(group) - 1) * turn_s + fixed_s

    sorties: list[Sortie] = []
    current: list[tuple[LatLon, LatLon]] = []

    def close(group: list[tuple[LatLon, LatLon]]) -> None:
        sorties.append(Sortie(trace(group), path_length(group), seconds(group)))

    for line in lines:
        if seconds([line]) > usable_s:
            raise ValueError("a single flight line plus the return trip exceeds the battery")
        if current and seconds(current + [line]) > usable_s:
            close(current)
            current = []
        current.append(line)
    close(current)
    return sorties


def sorties_for(plan) -> list[Sortie]:
    """Split a `MissionPlan` that has an endurance into sorties, routing around its keep-out zones."""
    if plan.usable_endurance_s is None:
        raise ValueError("the plan has no battery endurance")
    return split_sorties(
        plan.line_points or plan.waypoints, plan.speed_ms, plan.usable_endurance_s,
        route=plan.router, turn_s=plan.turn_time_s, fixed_s=plan.fixed_time_s,
    )
