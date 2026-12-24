"""GUI-independent planner state: area, parameters, results and exports."""

from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass
from pathlib import Path

from .cli import load_area
from .export import to_geojson, to_qgc_plan
from .geo import LatLon
from .mission import MissionPlan, plan_survey
from .render import to_svg
from .report import format_summary
from .sorties import Sortie, sorties_for


@dataclass
class Params:
    altitude_m: float = 60.0
    speed_ms: float = 10.0
    side_overlap: float = 0.7
    heading_deg: float = 0.0
    sensor_width_mm: float = 13.2
    focal_length_mm: float = 8.8
    endurance_min: float | None = None
    reserve_fraction: float = 0.25
    keepout_buffer_m: float = 5.0
    turn_time_s: float = 0.0
    fixed_time_s: float = 0.0


class PlannerModel:
    def __init__(self) -> None:
        self.area: list[LatLon] = []
        self.holes: list[list[LatLon]] = []  # keep-out zones
        self.params = Params()
        self.plan: MissionPlan | None = None
        self.sorties: list[Sortie] | None = None
        self.error: str | None = None
        self._planned: Params | None = None

    @property
    def stale(self) -> bool:
        """True when the parameters no longer match the ones the plan was made with."""
        return self.plan is not None and self.params != self._planned

    def load_area(self, path: str) -> None:
        outer, holes = load_area(path)  # validates every ring, so nothing below can half-apply
        self.set_area(outer)
        for h in holes:
            self.add_keepout(h)

    def set_area(self, points: list[LatLon]) -> None:
        """Replace the search area. Keep-out zones belong to the old area, so they are dropped."""
        if len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]
        self.area = list(points)
        self.holes = []
        self.plan = self.sorties = None

    def add_keepout(self, points: list[LatLon]) -> None:
        if len(points) > 1 and points[0] == points[-1]:
            points = points[:-1]
        if len(points) < 3:
            raise ValueError("a keep-out zone needs at least 3 corners")
        self.holes.append(list(points))
        self.plan = self.sorties = None

    def clear_keepouts(self) -> None:
        self.holes = []
        self.plan = self.sorties = None

    def compute(self) -> bool:
        """Recompute the plan. Returns False and sets `error` if the inputs are invalid."""
        self.plan = self.sorties = None
        self.error = None
        p = self.params
        self._planned = dataclasses.replace(p)
        try:
            self.plan = plan_survey(
                self.area, p.altitude_m, p.speed_ms, p.side_overlap, p.heading_deg,
                p.sensor_width_mm, p.focal_length_mm, p.endurance_min, p.reserve_fraction,
                holes=self.holes, keepout_buffer_m=p.keepout_buffer_m,
                turn_time_s=p.turn_time_s, fixed_time_s=p.fixed_time_s,
            )
            if self.plan.usable_endurance_s is not None:
                self.sorties = sorties_for(self.plan)
        except ValueError as exc:
            self.plan = self.sorties = None
            self.error = str(exc)
        return self.error is None

    def summary(self) -> str:
        if self.error:
            return f"error: {self.error}"
        if self.plan is None:
            return "Open or draw a search area to plan a survey."
        return format_summary(self.plan, self.sorties)

    def _require_plan(self) -> MissionPlan:
        if self.plan is None:
            raise ValueError("nothing to export: plan a survey first")
        return self.plan

    def export_geojson(self, path: str) -> None:
        text = json.dumps(to_geojson(self._require_plan(), self.area), indent=2)
        Path(path).write_text(text, encoding="utf-8")

    def export_svg(self, path: str) -> None:
        Path(path).write_text(
            to_svg(self._require_plan(), self.area, self.sorties), encoding="utf-8"
        )

    def export_plans(self, path: str) -> list[str]:
        """Write one .plan, or numbered files (name_1.plan, ...) when several sorties are needed."""
        plan = self._require_plan()
        out = Path(path)
        if self.sorties and len(self.sorties) > 1:
            written = []
            for i, so in enumerate(self.sorties, start=1):
                part = out.with_name(f"{out.stem}_{i}{out.suffix}")
                data = to_qgc_plan(dataclasses.replace(plan, waypoints=so.waypoints), home=plan.waypoints[0])
                part.write_text(json.dumps(data, indent=2), encoding="utf-8")
                written.append(str(part))
            return written
        out.write_text(json.dumps(to_qgc_plan(plan), indent=2), encoding="utf-8")
        return [str(out)]
