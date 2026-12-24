"""Small geodesy helpers: distances, a local metric frame and polygon area."""

from __future__ import annotations

import math

EARTH_RADIUS_M = 6371008.8

LatLon = tuple[float, float]
XY = tuple[float, float]


def haversine_m(a: LatLon, b: LatLon) -> float:
    """Great-circle distance in metres between two (lat, lon) points in degrees."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


class LocalFrame:
    """Equirectangular frame around an origin: x = metres east, y = metres north.

    Accurate to well under a metre per kilometre for survey areas of a few km,
    which is all the planner needs.
    """

    def __init__(self, origin: LatLon):
        self.lat0, self.lon0 = origin
        self._cos = math.cos(math.radians(self.lat0))

    def to_xy(self, lat: float, lon: float) -> XY:
        x = math.radians(lon - self.lon0) * EARTH_RADIUS_M * self._cos
        y = math.radians(lat - self.lat0) * EARTH_RADIUS_M
        return x, y

    def to_latlon(self, x: float, y: float) -> LatLon:
        lat = self.lat0 + math.degrees(y / EARTH_RADIUS_M)
        lon = self.lon0 + math.degrees(x / (EARTH_RADIUS_M * self._cos))
        return lat, lon


def polygon_area_m2(points: list[XY]) -> float:
    """Absolute area of a simple polygon given in metres (shoelace formula)."""
    s = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def point_in_polygon(p: XY, poly: list[XY]) -> bool:
    """Ray-casting test. Points exactly on the boundary may be reported either way."""
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def _on_boundary(p: XY, poly: list[XY], eps: float = 1e-7) -> bool:
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        den = dx * dx + dy * dy
        t = 0.0 if den == 0 else max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / den))
        if math.hypot(p[0] - (x1 + t * dx), p[1] - (y1 + t * dy)) <= eps:
            return True
    return False


def _proper_crossing(a: XY, b: XY, c: XY, d: XY) -> bool:
    dx, dy = b[0] - a[0], b[1] - a[1]
    ex, ey = d[0] - c[0], d[1] - c[1]
    den = dx * ey - dy * ex
    if abs(den) < 1e-12:
        return False
    t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / den
    u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / den
    return 1e-9 < t < 1.0 - 1e-9 and 1e-9 < u < 1.0 - 1e-9


def is_simple(points: list[XY]) -> bool:
    """True when non-adjacent polygon edges have no proper crossings.

    Touchings at a single shared vertex are allowed; only proper crossings are rejected.
    """
    pts = points[:-1] if len(points) > 1 and points[0] == points[-1] else points
    n = len(pts)
    if n < 4:
        return True
    edges = [(pts[i], pts[(i + 1) % n]) for i in range(n)]
    for i in range(n):
        a, b = edges[i]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _proper_crossing(a, b, *edges[j]):
                return False
    return True


def crosses_interior(a: XY, b: XY, poly: list[XY]) -> bool:
    """True if the segment a-b passes through the inside of `poly`.

    Touching the boundary or running along an edge does not count.
    """
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    ts = [0.0, 1.0]
    for c, d in zip(poly, poly[1:] + poly[:1]):
        ex, ey = d[0] - c[0], d[1] - c[1]
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((c[0] - ax) * ey - (c[1] - ay) * ex) / den
        u = ((c[0] - ax) * dy - (c[1] - ay) * dx) / den
        if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
            ts.append(t)
    ts.sort()
    for t0, t1 in zip(ts, ts[1:]):
        if t1 - t0 > 1e-9:
            tm = (t0 + t1) / 2
            mid = (ax + dx * tm, ay + dy * tm)
            if not _on_boundary(mid, poly) and point_in_polygon(mid, poly):
                return True
    return False
