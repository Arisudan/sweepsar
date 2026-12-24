"""Shortest detours around keep-out zones (visibility graph + Dijkstra, local metres)."""

from __future__ import annotations

import heapq
import math

from .geo import XY, crosses_interior, point_in_polygon, polygon_area_m2


def _signed_area(poly: list[XY]) -> float:
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1])) / 2.0


def offset_vertices(poly: list[XY], clearance_m: float) -> list[XY]:
    """Each vertex pushed outwards along its bisector by about `clearance_m`."""
    ring = poly if _signed_area(poly) > 0 else poly[::-1]  # counter-clockwise
    out = []
    n = len(ring)
    for i in range(n):
        px, py = ring[i - 1]
        cx, cy = ring[i]
        nx, ny = ring[(i + 1) % n]
        e1 = (cx - px, cy - py)
        e2 = (nx - cx, ny - cy)
        l1, l2 = math.hypot(*e1) or 1.0, math.hypot(*e2) or 1.0
        n1 = (e1[1] / l1, -e1[0] / l1)  # outward normals of a counter-clockwise ring
        n2 = (e2[1] / l2, -e2[0] / l2)
        bx, by = n1[0] + n2[0], n1[1] + n2[1]
        bl = math.hypot(bx, by)
        if bl < 1e-9:
            bx, by, bl = n1[0], n1[1], 1.0
        bx, by = bx / bl, by / bl
        cos_half = bx * n1[0] + by * n1[1]
        if cos_half < 0.3 and e1[0] * e2[1] - e1[1] * e2[0] > 0:
            # Very sharp outward corner: one mitre point would be far away or, if capped, too
            # close. Cap it with two points that are both a full clearance beyond the tip.
            out.append((cx + (n1[0] + e1[0] / l1) * clearance_m, cy + (n1[1] + e1[1] / l1) * clearance_m))
            out.append((cx + (n2[0] - e2[0] / l2) * clearance_m, cy + (n2[1] - e2[1] / l2) * clearance_m))
            continue
        cos_half = max(cos_half, 0.3)
        out.append((cx + bx * clearance_m / cos_half, cy + by * clearance_m / cos_half))
    return out


def detour(a: XY, b: XY, obstacles: list[list[XY]], clearance_m: float = 3.0) -> list[XY] | None:
    """Shortest path from a to b that never crosses an obstacle's interior.

    Returns [a, ..., b], or None if no such path exists. Without obstacles in the way it is
    just [a, b]. Waypoints keep about `clearance_m` from the obstacle corners.
    """
    if not any(crosses_interior(a, b, o) for o in obstacles):
        return [a, b]
    nodes = [a, b]
    for o in obstacles:
        for p in offset_vertices(o, clearance_m):
            if not any(point_in_polygon(p, q) for q in obstacles):
                nodes.append(p)

    def visible(p: XY, q: XY) -> bool:
        return not any(crosses_interior(p, q, o) for o in obstacles)

    dist = {0: 0.0}
    prev: dict[int, int] = {}
    heap = [(0.0, 0)]
    done = set()
    while heap:
        d, i = heapq.heappop(heap)
        if i in done:
            continue
        done.add(i)
        if i == 1:
            break
        for j in range(len(nodes)):
            if j in done or j == i or not visible(nodes[i], nodes[j]):
                continue
            nd = d + math.dist(nodes[i], nodes[j])
            if nd < dist.get(j, math.inf) - 1e-9:
                dist[j] = nd
                prev[j] = i
                heapq.heappush(heap, (nd, j))
    if 1 not in done:
        return None
    path = [1]
    while path[-1] != 0:
        path.append(prev[path[-1]])
    return [nodes[i] for i in reversed(path)]


def total_area_m2(rings: list[list[XY]]) -> float:
    return sum(polygon_area_m2(r) for r in rings)
