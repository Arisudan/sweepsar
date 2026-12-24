"""Offline SVG preview of a survey: no map tiles, no network, no dependencies."""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

from .geo import LatLon, LocalFrame
from .mission import MissionPlan
from .sorties import Sortie

PALETTE = ["#fbbf24", "#38bdf8", "#a78bfa", "#fb7185", "#a3e635", "#2dd4bf"]
BG, PANEL, INK, MUTED = "#0b1220", "#111a2e", "#e2e8f0", "#94a3b8"
FONT = "Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def _nice_length(target_m: float) -> float:
    mag = 10 ** math.floor(math.log10(target_m))
    for k in (1, 2, 5, 10):
        if k * mag >= target_m * 0.6:
            return k * mag
    return 10 * mag


def _label(metres: float) -> str:
    return f"{metres:.0f} m" if metres < 1000 else f"{metres / 1000:g} km"


def to_svg(
    plan: MissionPlan,
    area: list[LatLon],
    sorties: list[Sortie] | None = None,
    width_px: int = 1000,
) -> str:
    """Standalone SVG: area, flight path (one colour per sortie), start/end, grid, scale, north."""
    pts = area[:-1] if len(area) > 1 and area[0] == area[-1] else area
    frame = LocalFrame((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    poly = [frame.to_xy(*p) for p in pts]
    groups = [s.waypoints for s in sorties] if sorties and len(sorties) > 1 else [plan.waypoints]
    paths = [[frame.to_xy(*p) for p in g] for g in groups]
    allp = poly + [p for g in paths for p in g]
    xmin, xmax = min(p[0] for p in allp), max(p[0] for p in allp)
    ymin, ymax = min(p[1] for p in allp), max(p[1] for p in allp)
    span_x, span_y = max(xmax - xmin, 1e-6), max(ymax - ymin, 1e-6)

    header, footer, pad = 76, 64, 40
    avail_w = width_px - 2 * pad
    scale = min(avail_w / span_x, 640 / span_y)
    map_w, map_h = span_x * scale, span_y * scale
    height_px = int(header + map_h + footer + 2 * pad)
    ox = (width_px - map_w) / 2
    oy = header + pad

    title = "SweepSAR survey preview"
    sortie_count = len(sorties) if sorties else 1
    desc = (
        f"Survey of {plan.area_m2 / 10_000:.2f} ha: {plan.line_count} flight lines, "
        f"{plan.distance_m / 1000:.2f} km, {plan.flight_time_s / 60:.1f} min, "
        f"{sortie_count} {'sortie' if sortie_count == 1 else 'sorties'}."
    )

    def px(p):
        return ox + (p[0] - xmin) * scale, oy + (ymax - p[1]) * scale

    def fmt(points):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in map(px, points))

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_px}" height="{height_px}" '
            f'viewBox="0 0 {width_px} {height_px}" font-family="{FONT}" role="img" '
            f'aria-labelledby="svg-title svg-desc">'
        ),
        f'<title id="svg-title">{escape(title)}</title>',
        f'<desc id="svg-desc">{escape(desc)}</desc>',
        f'<rect width="{width_px}" height="{height_px}" rx="18" fill="{BG}"/>',
        (
            f'<rect x="{pad / 2}" y="{header}" width="{width_px - pad}" '
            f'height="{map_h + 2 * pad}" rx="12" fill="{PANEL}"/>'
        ),
    ]

    # grid every `step` metres, anchored to the area's bounding box
    step = _nice_length(max(span_x, span_y) / 6)
    gx = math.ceil(xmin / step) * step
    while gx <= xmax:
        x = px((gx, ymin))[0]
        out.append(f'<line x1="{x:.1f}" y1="{oy - 14:.1f}" x2="{x:.1f}" y2="{oy + map_h + 14:.1f}" '
                   f'stroke="#1e2b47" stroke-width="1"/>')
        gx += step
    gy = math.ceil(ymin / step) * step
    while gy <= ymax:
        y = px((xmin, gy))[1]
        out.append(f'<line x1="{ox - 14:.1f}" y1="{y:.1f}" x2="{ox + map_w + 14:.1f}" y2="{y:.1f}" '
                   f'stroke="#1e2b47" stroke-width="1"/>')
        gy += step

    out.append(f'<polygon points="{fmt(poly)}" fill="#2dd4bf" fill-opacity="0.10" '
               f'stroke="#5eead4" stroke-width="2.5" stroke-linejoin="round"/>')

    for ring, grown in zip(plan.holes, plan.holes_buffered):
        out.append(f'<polygon points="{fmt([frame.to_xy(*p) for p in grown])}" fill="none" '
                   f'stroke="#fb7185" stroke-width="1.2" stroke-dasharray="4 4" opacity="0.8"/>')
        out.append(f'<polygon points="{fmt([frame.to_xy(*p) for p in ring])}" fill="#fb7185" '
                   f'fill-opacity="0.22" stroke="#fb7185" stroke-width="2" stroke-linejoin="round"/>')

    for i, path in enumerate(paths):
        colour = PALETTE[i % len(PALETTE)]
        if len(paths) > 1:  # transit from the launch point to this sortie's first line
            hop = plan.router(groups[0][0], groups[i][0]) if plan.router else [groups[0][0], groups[i][0]]
            dash = f'stroke="{colour}" stroke-width="1.5" stroke-dasharray="5 5" opacity="0.7"'
            if len(hop) == 2:
                (x1, y1), (x2, y2) = (px(frame.to_xy(*p)) for p in hop)
                out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {dash}/>')
            else:  # routed around a keep-out zone
                out.append(f'<path d="M{fmt([frame.to_xy(*p) for p in hop]).replace(" ", " L")}" '
                           f'fill="none" {dash}/>')
        out.append(f'<polyline points="{fmt(path)}" fill="none" stroke="{colour}" stroke-width="2.4" '
                   f'stroke-linecap="round" stroke-linejoin="round"/>')

    sx, sy = px(paths[0][0])
    ex, ey = px(paths[-1][-1])
    out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="7" fill="#34d399" stroke="{BG}" stroke-width="3"/>')
    out.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="7" fill="#f87171" stroke="{BG}" stroke-width="3"/>')
    out.append(f'<text x="{sx + 12:.1f}" y="{sy + 4:.1f}" fill="{INK}" font-size="12" font-weight="600">START</text>')
    out.append(f'<text x="{ex + 12:.1f}" y="{ey + 4:.1f}" fill="{INK}" font-size="12" font-weight="600">END</text>')

    # header: title left, stats right
    out.append(f'<text x="{pad}" y="46" fill="{INK}" font-size="24" font-weight="700">Sweep'
               f'<tspan fill="#fbbf24">SAR</tspan> survey</text>')
    stats = f"{plan.line_count} lines  ·  {plan.distance_m / 1000:.2f} km  ·  {plan.flight_time_s / 60:.1f} min"
    out.append(f'<text x="{width_px - pad}" y="46" text-anchor="end" fill="{MUTED}" font-size="15">'
               f'{escape(stats)}</text>')

    # north arrow
    nx, ny = ox + map_w - 6, oy - 4
    out.append(f'<path d="M {nx:.1f} {ny - 8:.1f} L {nx + 7:.1f} {ny + 14:.1f} L {nx:.1f} {ny + 9:.1f} '
               f'L {nx - 7:.1f} {ny + 14:.1f} Z" fill="{INK}"/>')
    out.append(f'<text x="{nx:.1f}" y="{ny - 12:.1f}" text-anchor="middle" fill="{INK}" font-size="12" '
               f'font-weight="600">N</text>')

    # footer: scale bar left, legend right
    fy = height_px - 34
    bar_m = _nice_length(span_x / 4)
    bar_px = bar_m * scale
    out.append(f'<line x1="{pad}" y1="{fy}" x2="{pad + bar_px:.1f}" y2="{fy}" stroke="{INK}" stroke-width="3"/>')
    out.append(f'<line x1="{pad}" y1="{fy - 5}" x2="{pad}" y2="{fy + 5}" stroke="{INK}" stroke-width="2"/>')
    out.append(f'<line x1="{pad + bar_px:.1f}" y1="{fy - 5}" x2="{pad + bar_px:.1f}" y2="{fy + 5}" '
               f'stroke="{INK}" stroke-width="2"/>')
    out.append(f'<text x="{pad + bar_px + 10:.1f}" y="{fy + 5}" fill="{MUTED}" font-size="13">'
               f'{_label(bar_m)}</text>')
    if sorties and len(sorties) > 1:
        lx = float(width_px - pad)
        left = pad + bar_px + 90  # keep clear of the scale bar and its label
        texts = [f"Sortie {i + 1}  {s.flight_time_s / 60:.1f} min" for i, s in enumerate(sorties)]
        widths = [8 * len(t) * 0.78 + 34 for t in texts]
        shown = len(sorties)
        if sum(widths) > lx - left:  # not everything fits: show the first ones and count the rest
            room = lx - left - 110
            shown = 0
            while shown < len(sorties) and sum(widths[:shown + 1]) <= room:
                shown += 1
            lx -= 110
            out.append(f'<text x="{lx + 20:.1f}" y="{fy + 5}" fill="{MUTED}" font-size="13">'
                       f'+{len(sorties) - shown} more</text>')
        for i in reversed(range(shown)):
            text = texts[i]
            lx -= widths[i]
            out.append(f'<rect x="{lx:.1f}" y="{fy - 6}" width="14" height="4" rx="2" '
                       f'fill="{PALETTE[i % len(PALETTE)]}"/>')
            out.append(f'<text x="{lx + 20:.1f}" y="{fy + 5}" fill="{MUTED}" font-size="13">{escape(text)}</text>')
    out.append("</svg>\n")
    return "\n".join(out)
