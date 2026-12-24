<div align="center">

<img src="https://raw.githubusercontent.com/Arisudan/sweepsar/main/assets/logo.png" alt="SweepSAR logo" width="120">

# SweepSAR

**Plan search-and-rescue drone surveys in seconds, offline, with no dependencies.**

Give it an area. Get a lawn-mower flight path, a battery-aware sortie plan and files for your ground station.

[![CI](https://github.com/Arisudan/sweepsar/actions/workflows/ci.yml/badge.svg)](https://github.com/Arisudan/sweepsar/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Arisudan/sweepsar)](https://github.com/Arisudan/sweepsar/releases)
[![PyPI](https://img.shields.io/pypi/v/sweepsar)](https://pypi.org/project/sweepsar/)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://github.com/Arisudan/sweepsar/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/Arisudan/sweepsar/blob/main/LICENSE)
[![Dependencies](https://img.shields.io/badge/runtime%20dependencies-0-brightgreen)](https://github.com/Arisudan/sweepsar/blob/main/pyproject.toml)

<img src="https://raw.githubusercontent.com/Arisudan/sweepsar/main/docs/assets/demo.gif" alt="Screen recording of the SweepSAR desktop app: draw a search area, add a keep-out zone, plan the survey, split it into sorties and export" width="820">

<sub>Draw an area, add a keep-out zone, plan, split into sorties, export. Recorded in the real app.</sub>

<img src="https://raw.githubusercontent.com/Arisudan/sweepsar/main/docs/assets/preview.png" alt="SweepSAR survey preview: a concave search area covered by flight lines, one colour per battery sortie, with start and end markers, scale bar and north arrow" width="820">

</div>

> **Planning only.** SweepSAR never connects to, arms or controls a vehicle. Review every plan
> yourself, respect local drone regulations, and fly only with qualified operators.
> See [safety and limits](https://github.com/Arisudan/sweepsar/blob/main/docs/safety-and-limits.md).

If SweepSAR is useful to you, a [star on GitHub](https://github.com/Arisudan/sweepsar) helps other people find it. Contributions are welcome either way: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Contents

- [Why SweepSAR](#why-sweepsar)
- [Features](#features)
- [Quick start](#quick-start)
- [Desktop app (Linux)](#desktop-app-linux)
- [Example](#example)
- [Command reference](#command-reference)
- [Output formats](#output-formats)
- [How it works](#how-it-works)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Project layout](#project-layout)
- [Contributing](#contributing)
- [Documentation](#documentation)
- [License](#license)

## Why SweepSAR

After a flood, an earthquake or a missing-person report, teams need an aerial survey of a defined
area quickly, often with poor connectivity. Working out flight-line spacing, path length and
whether one battery is enough is tedious and easy to get wrong in the field.

SweepSAR does that arithmetic from a GeoJSON or KML polygon, runs fully **offline**, and needs
nothing but Python.

## Features

- **Coverage planning**: lawn-mower (boustrophedon) lines over any polygon, at any heading,
  including concave areas.
- **Camera-aware spacing**: swath width and line spacing from altitude, sensor, lens and overlap.
- **Battery-aware**: path length, a lower-bound flight time (optionally with turn and takeoff/landing allowances) and a battery check with a reserve.
- **Keep-out zones**: lakes, buildings or no-fly areas (holes in the polygon, or separate files) are
  never entered; lines and transits route around them with a safety margin.
- **Expanding-square search**: `sweepsar square` plans the pattern around a last-known point.
- **Sorties**: long surveys are split into battery-sized flights that each return to launch.
- **Desktop app (Linux)**: open or draw an area, tune parameters, see the plan and export, all offline.
- **Inputs**: GeoJSON and KML (for example drawn in Google Earth).
- **Outputs**: GeoJSON, waypoint CSV, a minimal QGroundControl `.plan`, and an offline SVG preview.
- **Zero dependencies**, Python 3.9+, fully tested and linted in CI.

## Quick start

```bash
pip install sweepsar
sweepsar plan --help
```

`--version`, `--json` and `--csv-out` are newer than release 0.4.0; install from a clone to use them until the next release.

To try the bundled example areas, install from a clone instead:

```bash
git clone https://github.com/Arisudan/sweepsar.git
cd sweepsar
pip install .
sweepsar plan examples/field.geojson --altitude 60 --speed 10
```

## Desktop app (Linux)

SweepSAR also ships a desktop app, in the spirit of ground-control software, for Linux. It needs
only Python with Tk (on Debian/Ubuntu: `sudo apt install python3-tk`).

```bash
pip install .
sweepsar-gui
```

<img src="https://raw.githubusercontent.com/Arisudan/sweepsar/main/docs/assets/app.png" alt="The SweepSAR desktop app showing a flood-plain area covered by three colour-coded sorties, with the parameter panel and summary on the left" width="820">

- **Open area** loads GeoJSON or KML, or **Draw area** lets you click the corners on a metre grid
  (set the canvas centre latitude and longitude first).
- Change altitude, speed, overlap, heading, camera and battery, then press **Plan survey**.
- **View > Switch light / dark theme** (Ctrl+T). Exporting a `.plan` first shows a pre-flight checklist.
- **Draw keep-out** adds a zone to avoid inside the area (the dashed outline is its safety margin).
- Scroll to zoom, middle-drag to pan. **File > Export** writes GeoJSON, `.plan` and SVG.
- The app plans only. It never connects to or controls a vehicle.

### Install the Debian/Ubuntu package

Each [release](https://github.com/Arisudan/sweepsar/releases) includes a `.deb` with a launcher
entry and icon:

```bash
sudo apt install ./sweepsar_<version>_all.deb
```

Then start **SweepSAR** from your applications menu, or run `sweepsar-gui`. You can also build the
package yourself with `packaging/linux/build-deb.sh`.

### Platforms

| | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Command line | tested in CI | expected to work, **not tested** | expected to work, **not tested** |
| Desktop app | tested in CI | **not tested** | **not tested** (mouse buttons and shortcuts differ) |
| Installer | `.deb` | planned | planned |

Windows and macOS support is planned. Track it with the [Windows](https://github.com/Arisudan/sweepsar/issues?q=is%3Aissue+is%3Aopen+label%3A%22platform%3A+windows%22) and [macOS](https://github.com/Arisudan/sweepsar/issues?q=is%3Aissue+is%3Aopen+label%3A%22platform%3A+macos%22) issues, and if you have either, [try it and report](https://github.com/Arisudan/sweepsar/issues/59).

## Example

A fictional 22 ha flood-plain area, flown east-west at 80 m with a 10-minute battery:

```bash
sweepsar plan examples/flood_plain.geojson \
    --altitude 80 --speed 9 --heading 90 --endurance-min 10 \
    --svg-out survey.svg --geojson-out survey.geojson --plan-out survey.plan
```

```text
area:         22.53 ha
flight lines: 15 (spacing 36.0 m, swath 120.0 m)
path length:  8.63 km
flight time:  16.0 min (lower bound: no turns, climb or wind)
battery:      DOES NOT FIT in one flight: see sorties below (usable 7.5 min)
sorties:      3 (each returns to the first waypoint)
  1: 7.3 min, 3.93 km
  2: 7.4 min, 4.01 km
  3: 6.1 min, 3.32 km
```

Because the survey does not fit one battery, SweepSAR writes `survey_1.plan`, `survey_2.plan` and
`survey_3.plan`, one per sortie. The picture above is the generated `survey.svg`.

## Command reference

`sweepsar plan AREA [options]` where `AREA` is a GeoJSON or KML file containing a polygon.

| Option | Meaning | Default |
| --- | --- | --- |
| `--altitude` | Flight altitude in metres (required) | none |
| `--speed` | Ground speed in m/s (required) | none |
| `--side-overlap` | Overlap between adjacent lines, 0 to under 1 | `0.7` |
| `--heading` | Flight-line direction, degrees clockwise from north | `0` |
| `--sensor-width`, `--focal-length` | Camera in mm | `13.2`, `8.8` |
| `--endurance-min` | Battery endurance in minutes (enables battery check and sorties) | off |
| `--reserve` | Fraction of the battery held back | `0.25` |
| `--turn-time` | Seconds lost in each turn between lines (optional, makes the time estimate more realistic) | `0` |
| `--flight-overhead` | Seconds per flight for takeoff, climb, descent and landing | `0` |
| `--keepout FILE` | GeoJSON/KML whose polygons are keep-out zones (repeatable); holes in the area file count too | none |
| `--keepout-buffer` | Safety margin around keep-out zones, metres | `5` |
| `--geojson-out`, `--plan-out`, `--csv-out`, `--svg-out` | Output files | off |
| `--json` | Print the summary as machine-readable JSON in SI units | off |

Tip: lines along the long side of the area usually mean fewer lines and fewer turns, but on concave shapes the total path can be longer. Try two or three headings and compare.

### Expanding-square search

When the subject was last seen at a known point, fly outwards from it instead of mowing a field:

```bash
sweepsar square --center 13.0827,80.2707 --radius 100 --altitude 50 --speed 8 --endurance-min 15
```

`--radius` is half the side of the square to cover. Legs grow 1, 1, 2, 2, 3, 3... times the camera track
spacing, turning right each time, so neighbouring tracks keep the overlap you ask for. It accepts the camera,
battery, `--heading` (direction of the first leg), `--turn-time`, `--flight-overhead` and output options of
`plan`. The first waypoint is the datum itself, so get there first. The pattern is one continuous flight and is
not split into sorties.

## Output formats

| File | Contents | Use it with |
| --- | --- | --- |
| `.svg` | Area, path, start (green) and end (red) markers, scale bar | any browser, works offline |
| `.geojson` | Area polygon and flight path | QGIS, geojson.io |
| `.plan` | Survey waypoints at the chosen altitude | QGroundControl (add takeoff, return-to-launch and failsafes yourself) |
| `.csv` | Waypoint index, latitude, longitude and altitude | spreadsheets and other tools |

## How it works

1. Swath width from the pinhole camera model: `altitude x sensor_width / focal_length`.
2. Line spacing: `swath x (1 - side_overlap)`.
3. Rotate the polygon to the chosen heading, clip evenly spaced lines against its edges, and
   alternate direction on successive lines.
4. Path length and flight time from the waypoints; usable battery is `endurance x (1 - reserve)`.
5. If it does not fit, group lines greedily into sorties, counting transit from and to launch.

The full derivation is in [docs/how-it-works.md](https://github.com/Arisudan/sweepsar/blob/main/docs/how-it-works.md).

## Limitations

- Flat terrain, constant altitude and speed, no wind. Flight time is a **lower bound**.
- No terrain following. Keep-out zones are only what you draw or import: the tool has no obstacle or airspace data.
- On concave areas the path crosses outside the area between segments (visible in the picture).
- Only side overlap is modelled, not overlap along the flight direction.
- The `.plan` export is minimal and has not been validated against every QGroundControl version.

## Roadmap

- [ ] Terrain-aware altitude ([design proposal](https://github.com/Arisudan/sweepsar/blob/main/docs/design-terrain-altitude.md))
- [ ] Compact-block splitting of large areas into sorties
- [ ] Interactive web map
- [ ] Along-track overlap and camera trigger distance
- [x] Publish to PyPI
- [ ] Windows and macOS: tests in CI, desktop app fixes, installers ([#54](https://github.com/Arisudan/sweepsar/issues/54), [#55](https://github.com/Arisudan/sweepsar/issues/55), [#56](https://github.com/Arisudan/sweepsar/issues/56), [#57](https://github.com/Arisudan/sweepsar/issues/57), [#58](https://github.com/Arisudan/sweepsar/issues/58))

Ideas and bug reports are welcome in the [issues](https://github.com/Arisudan/sweepsar/issues).

## Project layout

```text
sweepsar/
  geo.py        distances, local metric frame, polygon area
  planner.py    camera swath, line spacing, sweep-line generation
  mission.py    survey summary: distance, time, battery check
  sorties.py    split a survey into battery-sized sorties
  patterns.py   expanding-square search pattern
  routing.py    routes around keep-out zones
  export.py     GeoJSON, CSV and QGroundControl plan export
  render.py     offline SVG preview
  cli.py        the `sweepsar` command
  gui.py        the `sweepsar-gui` desktop app (Tk)
  model.py      GUI-independent planner state and exports
  viewport.py   world/canvas coordinate maths
  report.py     plain-text summary shared by CLI and app
tests/          pytest suite (runs in CI on Python 3.9, 3.12 and 3.13)
examples/       sample areas in GeoJSON and KML
docs/           user guide, maths and safety notes
packaging/      Linux launcher entry, icon and .deb build script
```

## Contributing

Contributions of every size are welcome, from typo fixes to new planner features.

- **New here?** Pick a [good first issue](https://github.com/Arisudan/sweepsar/labels/good%20first%20issue). Each one lists the files to touch and the acceptance criteria.
- **Want a bigger challenge?** See [help wanted](https://github.com/Arisudan/sweepsar/labels/help%20wanted).
- **Questions or ideas?** Start a [discussion](https://github.com/Arisudan/sweepsar/discussions).

Read [CONTRIBUTING.md](https://github.com/Arisudan/sweepsar/blob/main/CONTRIBUTING.md) and the [Code of Conduct](https://github.com/Arisudan/sweepsar/blob/main/CODE_OF_CONDUCT.md) first.

```bash
pip install -e ".[dev]"
ruff check . && mypy sweepsar && xvfb-run -a pytest -q
```

If SweepSAR is useful to you, a star helps other people find it.

## Documentation

[User guide](https://github.com/Arisudan/sweepsar/blob/main/docs/user-guide.md) · [How it works](https://github.com/Arisudan/sweepsar/blob/main/docs/how-it-works.md) ·
[Safety and limits](https://github.com/Arisudan/sweepsar/blob/main/docs/safety-and-limits.md) · [Changelog](https://github.com/Arisudan/sweepsar/blob/main/CHANGELOG.md) ·
[Security policy](https://github.com/Arisudan/sweepsar/blob/main/SECURITY.md)

## License

[MIT](https://github.com/Arisudan/sweepsar/blob/main/LICENSE) © 2026 Arisudan
