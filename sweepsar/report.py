"""Plain-text summary of a survey, shared by the CLI and the desktop app."""

from __future__ import annotations

from .mission import MissionPlan
from .sorties import Sortie


def summary_dict(m: MissionPlan, sorties: list[Sortie] | None = None) -> dict[str, object]:
    return {
        "area_m2": m.area_m2,
        "line_count": m.line_count,
        "spacing_m": m.spacing_m,
        "swath_m": m.swath_m,
        "distance_m": m.distance_m,
        "flight_time_s": m.flight_time_s,
        "fits_battery": m.fits_battery,
        "keepout_zone_count": len(m.holes),
        "sorties": [
            {"flight_time_s": so.flight_time_s, "distance_m": so.distance_m}
            for so in sorties or []
        ],
    }


def _basis(m: MissionPlan) -> str:
    if m.turn_time_s or m.fixed_time_s:
        return f"includes {m.turns} turn(s) at {m.turn_time_s:g} s and {m.fixed_time_s:g} s per flight; no wind"
    return "lower bound: no turns, climb or wind"


def format_summary(m: MissionPlan, sorties: list[Sortie] | None = None) -> str:
    lines = [
        f"area:         {m.area_m2 / 1e4:.2f} ha",
        f"flight lines: {m.line_count} (spacing {m.spacing_m:.1f} m, swath {m.swath_m:.1f} m)",
        f"path length:  {m.distance_m / 1000:.2f} km",
        f"flight time:  {m.flight_time_s / 60:.1f} min ({_basis(m)})",
    ]
    if m.holes:
        lines.insert(1, f"keep-out:     {len(m.holes)} zone(s), flown around (area is net of them)")
    if m.fits_battery is not None and m.usable_endurance_s is not None:
        short = " with the return to launch" if m.flight_time_s <= m.usable_endurance_s else ""
        verdict = "OK" if m.fits_battery else (
            f"DOES NOT FIT in one flight{short}" + (": see sorties below" if sorties else ""))
        lines.append(f"battery:      {verdict} (usable {m.usable_endurance_s / 60:.1f} min)")
    if sorties:
        lines.append(f"sorties:      {len(sorties)} (each returns to the first waypoint)")
        for i, so in enumerate(sorties, start=1):
            lines.append(f"  {i}: {so.flight_time_s / 60:.1f} min, {so.distance_m / 1000:.2f} km")
    return "\n".join(lines)
