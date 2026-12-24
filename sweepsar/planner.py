"""Lawn-mower (boustrophedon) coverage of a polygon given in local metres."""

from __future__ import annotations

import math

from .geo import XY

Segment = tuple[XY, XY]

MAX_LINES = 5000


def swath_width_m(altitude_m: float, sensor_width_mm: float, focal_length_mm: float) -> float:
    """Ground width imaged by one frame, from the pinhole camera model."""
    if altitude_m <= 0 or sensor_width_mm <= 0 or focal_length_mm <= 0:
        raise ValueError("altitude, sensor width and focal length must be positive")
    return altitude_m * sensor_width_mm / focal_length_mm


def track_spacing_m(swath_m: float, side_overlap: float) -> float:
    """Distance between adjacent flight lines for the requested side overlap (0 <= o < 1)."""
    if not 0 <= side_overlap < 1:
        raise ValueError("side_overlap must be in [0, 1)")
    return swath_m * (1.0 - side_overlap)


def _rotate(p: XY, c: float, s: float) -> XY:
    return p[0] * c - p[1] * s, p[0] * s + p[1] * c


def _intervals(ring: list[XY], y: float) -> list[tuple[float, float]]:
    """Inside-intervals (x ranges) of `ring` along the horizontal line at `y`."""
    xs = []
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if y1 == y2:
            continue
        if min(y1, y2) <= y < max(y1, y2):
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    return list(zip(xs[0::2], xs[1::2]))


def _subtract(spans: list[tuple[float, float]], cuts: list[tuple[float, float]]):
    """Remove the `cuts` x ranges from `spans`. Both lists hold (low, high) pairs."""
    for lo_c, hi_c in sorted(cuts):
        out = []
        for lo, hi in spans:
            if hi_c <= lo or lo_c >= hi:
                out.append((lo, hi))
                continue
            if lo_c > lo:
                out.append((lo, lo_c))
            if hi_c < hi:
                out.append((hi_c, hi))
        spans = out
    return spans


def sweep_lines(
    polygon: list[XY],
    spacing_m: float,
    heading_deg: float,
    holes: list[list[XY]] | None = None,
) -> list[Segment]:
    """Flight-line segments covering `polygon`, ordered so consecutive lines alternate direction.

    `heading_deg` is the direction of the flight lines, clockwise from north. The spacing is
    shrunk slightly so the lines divide the area evenly and never exceed `spacing_m`.
    `holes` are keep-out zones: no segment ever enters one. Concave areas can yield several
    segments per line. Without holes they are visited in scan order and direction alternates per
    segment (kept so published example numbers stay stable); with holes direction alternates per line.
    """
    if len(polygon) < 3:
        raise ValueError("polygon needs at least 3 vertices")
    if spacing_m <= 0:
        raise ValueError("spacing_m must be positive")

    theta = math.radians(90.0 - heading_deg)  # flight direction as a maths angle
    c, s = math.cos(theta), math.sin(theta)

    def rot(ring: list[XY]) -> list[XY]:
        return [_rotate(p, c, -s) for p in ring]  # rotate so flight lines run along +x

    rotated = rot(polygon)
    rotated_holes = [rot(h) for h in holes or []]

    ymin = min(p[1] for p in rotated)
    ymax = max(p[1] for p in rotated)
    height = ymax - ymin
    if height <= 0:
        raise ValueError("polygon has zero area")
    n = max(1, math.ceil(height / spacing_m))
    if n > MAX_LINES:
        raise ValueError(f"the area needs more than {MAX_LINES} flight lines: "
                         "fly higher, lower the side overlap or split the area")
    step = height / n

    segments: list[Segment] = []
    flown_lines = 0
    for k in range(n):
        y = ymin + (k + 0.5) * step
        spans = _intervals(rotated, y)
        for hole in rotated_holes:
            spans = _subtract(spans, _intervals(hole, y))
        spans = [(a, b) for a, b in spans if b - a >= 1e-6]
        if rotated_holes:
            # Keep-out zones: alternate direction per scan line, and visit its pieces in that
            # direction, so the aircraft does not hop back across the area between pieces.
            backwards = flown_lines % 2 == 1
            flown_lines += bool(spans)
            for a, b in reversed(spans) if backwards else spans:
                p, q = ((b, y), (a, y)) if backwards else ((a, y), (b, y))
                segments.append((_rotate(p, c, s), _rotate(q, c, s)))
            continue
        for a, b in spans:
            p, q = (a, y), (b, y)
            if len(segments) % 2:
                p, q = q, p  # boustrophedon: alternate direction
            segments.append((_rotate(p, c, s), _rotate(q, c, s)))
    if not segments and rotated_holes:
        raise ValueError("keep-out zones cover the whole search area")
    return segments


def covered_area_m2(polygon: list[XY], holes: list[list[XY]], lines: int = 2000) -> float:
    """Area of `polygon` minus the keep-out `holes` (clipped to it), by fine scan-line integration."""
    ys = [p[1] for p in polygon]
    lo, hi = min(ys), max(ys)
    if hi <= lo:
        return 0.0
    dy = (hi - lo) / lines
    total = 0.0
    for k in range(lines):
        y = lo + (k + 0.5) * dy
        spans = _intervals(polygon, y)
        for hole in holes:
            spans = _subtract(spans, _intervals(hole, y))
        total += sum(b - a for a, b in spans) * dy
    return total
