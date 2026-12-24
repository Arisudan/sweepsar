# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.4.2] - 2026-12-24

### Fixed
- Every sortie `.plan` sets planned home to the shared launch point.
- GeoJSON with altitude values or a UTF-8 BOM now loads.
- Malformed area files give an error message instead of a traceback.
- Out-of-range coordinates and areas crossing the 180 degree meridian are rejected.
- NaN and infinite parameters are rejected.
- Plans needing more than 5000 flight lines are rejected.
- The SVG sortie legend stays on the canvas.

## [0.4.1] - 2026-12-24

### Added
- Add `sweepsar --version` to display the installed version.
- Typing: ship `sweepsar/py.typed` (PEP 561) and run `mypy sweepsar` in CI on Python 3.12 and 3.13.
- `sweepsar plan --json` for machine-readable survey summaries in SI units.
- `sweepsar square --json`, in the same format.
- Example areas: `examples/triangle.geojson`, `examples/l_shaped_field.geojson`, and `examples/field_with_keepout.kml` (`innerBoundaryIs` hole).
- Screen-reader title and survey summary description for SVG previews.
- `--csv-out FILE` exports waypoint indices, coordinates and altitude; sorties get numbered CSV files.
- Optional pre-commit hooks for Ruff and whitespace checks.

### Fixed
- The battery verdict now includes the return to launch (`plan` and `square`).
- The desktop app refuses to export when the settings changed since planning.
- Exports list the numbered files written and warn about older ones left in the same folder.
- Keep-out margins are no longer cut short at very sharp corners.
- Reject self-intersecting (bow-tie) search areas and keep-out zones before planning.
- `sweepsar plan` reports non-positive endurance as an `endurance_min` error.
- Explicitly use UTF-8 encoding for reading GeoJSON inputs and writing GeoJSON, SVG, and QGroundControl `.plan` files.

## [0.4.0] - 2026-12-17

### Added
- README platform table and Windows/macOS roadmap items.
- Published on PyPI: `pip install sweepsar` (since 0.3.1).
- `sweepsar square`: expanding-square search around a last-known point (`sweepsar/patterns.py`).
- README: a short screen recording of the desktop app (`docs/assets/demo.gif`).

## [0.3.1] - 2026-12-16

### Added
- Release workflow `publish.yml` that publishes to PyPI with trusted publishing (no stored token).

### Fixed
- README images and links are absolute, so they render on the PyPI project page.

## [0.3.0] - 2026-12-16

### Added
- Keep-out zones: holes in the area polygon (GeoJSON inner rings, KML `innerBoundaryIs`), separate
  `--keepout FILE` polygons and `--keepout-buffer` safety margin. Flight lines never enter a zone,
  and transits between lines and to and from launch route around them.
- Desktop app: **Draw keep-out**, a keep-out margin field, and zones drawn with their margin.
- `examples/field_with_keepouts.geojson`.
- Optional time allowances: `--turn-time` (per turn) and `--flight-overhead` (per flight). The battery check and sorties use them; both default to 0.
- Desktop app: light/dark theme (View menu, Ctrl+T) and a pre-flight checklist before exporting a `.plan`.

### Changed
- Desktop app: results panel moved under the map and parameters laid out in two columns, so the summary stays visible on small screens.
- With keep-out zones, flight direction alternates per scan line so the path does not hop back across the area.
- The reported area is net of keep-out zones.

## [0.2.0] - 2026-12-16

### Changed
- Renamed the project, Python package and CLI from `sar-plan` / `sarplan` to `sweepsar`.

### Added
- Linux desktop app `sweepsar-gui` (Tk, no extra dependencies): open or draw an area, plan, preview, export.
- Debian/Ubuntu `.deb` package (`packaging/linux/build-deb.sh`) with launcher entry and icon, attached to releases by CI.
- Original logo and a redesigned dark-theme SVG preview with one colour per sortie.
- Contributing guide, code of conduct, security policy, issue and PR templates.

## [0.1.0] - 2026-12-16

### Added
- Lawn-mower coverage of a GeoJSON or KML polygon at any heading, including concave areas.
- Camera swath and line-spacing maths from altitude, sensor width, focal length and side overlap.
- Path length, lower-bound flight time and a battery check with a reserve.
- Splitting long surveys into battery-sized sorties with numbered plan files.
- Export to GeoJSON, a minimal QGroundControl `.plan` (waypoints only) and an offline SVG preview.
- `docs/` with a user guide, the maths and safety notes.

[Unreleased]: https://github.com/Arisudan/sweepsar/compare/v0.4.2...HEAD
[0.4.2]: https://github.com/Arisudan/sweepsar/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/Arisudan/sweepsar/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/Arisudan/sweepsar/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/Arisudan/sweepsar/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/Arisudan/sweepsar/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Arisudan/sweepsar/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Arisudan/sweepsar/releases/tag/v0.1.0
