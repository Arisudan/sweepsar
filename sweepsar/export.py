"""Write a MissionPlan as GeoJSON or as a QGroundControl `.plan` file."""

from __future__ import annotations

import csv
import re
from io import StringIO
from pathlib import Path

from .geo import LatLon
from .mission import MissionPlan

MAV_CMD_NAV_WAYPOINT = 16
MAV_FRAME_GLOBAL_RELATIVE_ALT = 3


def to_csv(plan: MissionPlan) -> str:
    """Return waypoint coordinates and altitude as CSV text."""
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["index", "lat", "lon", "altitude_m"])
    for i, (lat, lon) in enumerate(plan.waypoints, start=1):
        writer.writerow([i, f"{lat:.7f}", f"{lon:.7f}", plan.altitude_m])
    return output.getvalue()


def to_geojson(plan: MissionPlan, area: list[LatLon]) -> dict:
    """FeatureCollection with the search area (Polygon, keep-out zones as inner rings) and the path."""
    def closed(points: list[LatLon]) -> list[list[float]]:
        ring = [[lon, lat] for lat, lon in points]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        return ring

    rings = [closed(area)] + [closed(h) for h in plan.holes]  # inner rings are keep-out zones
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"name": "search area", "area_m2": plan.area_m2},
             "geometry": {"type": "Polygon", "coordinates": rings}},
            {"type": "Feature",
             "properties": {
                 "name": "flight path",
                 "altitude_m": plan.altitude_m,
                 "distance_m": plan.distance_m,
                 "flight_time_s": plan.flight_time_s,
             },
             "geometry": {"type": "LineString",
                          "coordinates": [[lon, lat] for lat, lon in plan.waypoints]}},
        ],
    }


def to_qgc_plan(plan: MissionPlan, home: LatLon | None = None) -> dict:
    """A minimal QGroundControl mission containing only the survey waypoints.

    Takeoff, return-to-launch and failsafes are deliberately left to the operator to add and
    check in the ground station. The file has not been validated against every QGC version.
    """
    items = []
    for i, (lat, lon) in enumerate(plan.waypoints, start=1):
        items.append({
            "AMSLAltAboveTerrain": None,
            "Altitude": plan.altitude_m,
            "AltitudeMode": 1,
            "autoContinue": True,
            "command": MAV_CMD_NAV_WAYPOINT,
            "doJumpId": i,
            "frame": MAV_FRAME_GLOBAL_RELATIVE_ALT,
            "params": [0, 0, 0, None, lat, lon, plan.altitude_m],
            "type": "SimpleItem",
        })
    home_lat, home_lon = home or plan.waypoints[0]  # sorties share one launch point
    return {
        "fileType": "Plan",
        "geoFence": {"circles": [], "polygons": [], "version": 2},
        "groundStation": "QGroundControl",
        "mission": {
            "cruiseSpeed": plan.speed_ms,
            "firmwareType": 3,
            "hoverSpeed": plan.speed_ms,
            "items": items,
            "plannedHomePosition": [home_lat, home_lon, 0],
            "vehicleType": 2,
            "version": 2,
        },
        "rallyPoints": {"points": [], "version": 2},
        "version": 1,
    }


def stale_exports(out: Path, written: list[str]) -> list[str]:
    """Earlier exports of this name that the latest one did not overwrite."""
    if not out.parent.is_dir():
        return []
    pattern = re.compile(rf"{re.escape(out.stem)}(_\d+)?{re.escape(out.suffix)}")
    current = {Path(w).name for w in written}
    return sorted(p.name for p in out.parent.iterdir()
                  if pattern.fullmatch(p.name) and p.name not in current)
