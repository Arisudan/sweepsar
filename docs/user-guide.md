# User guide

## Install

```bash
pip install sweepsar
```

To use the bundled examples, install from a clone instead:

```bash
git clone https://github.com/Arisudan/sweepsar.git
cd sweepsar
pip install -e .
```

`--version`, `--json` and `--csv-out` are newer than release 0.4.0; install from a clone to use them until the next release.

Python 3.9 or newer. There are no runtime dependencies. `sweepsar --version` shows what is installed.

## 1. Describe the search area

Provide a polygon as **GeoJSON** (coordinates are `[longitude, latitude]`) or **KML**
(for example drawn in Google Earth and exported). Only the first polygon in the file is used.
Holes in that polygon (GeoJSON inner rings, KML `innerBoundaryIs`) are **keep-out zones**; see below.
See `examples/field.geojson`, `examples/field.kml`, `examples/triangle.geojson`, and `examples/l_shaped_field.geojson`.

### Keep-out zones

Mark lakes, buildings, masts or no-fly areas so the plan never enters them:

- as holes in the area polygon (`examples/field_with_keepouts.geojson` has a pond and a building, and `examples/field_with_keepout.kml` shows a KML `innerBoundaryIs` hole), or
- as separate files: `sweepsar plan area.geojson ... --keepout no-fly.geojson` (every polygon in each
  file is a zone, repeatable), or
- in the desktop app with **Draw keep-out**.

Each zone is grown by a safety margin (`--keepout-buffer`, default 5 m) before planning. Flight lines
stop at the margin, and transits between lines and to and from launch route around the zones.
The reported area is net of the zones. For very concave zones the margin is approximate, so draw
any extra clearance into the zone itself.

## 2. Plan

```bash
sweepsar plan examples/field.geojson --altitude 60 --speed 10 --endurance-min 20 \
    --geojson-out survey.geojson --plan-out survey.plan --svg-out survey.svg
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--altitude` | Flight altitude in metres (required) | none |
| `--speed` | Ground speed in m/s (required) | none |
| `--side-overlap` | Overlap between adjacent lines, 0 to under 1 | 0.7 |
| `--heading` | Direction of the flight lines, degrees clockwise from north | 0 |
| `--sensor-width`, `--focal-length` | Camera in mm | 13.2, 8.8 |
| `--endurance-min` | Battery endurance in minutes, enables the battery check and sorties | off |
| `--reserve` | Fraction of the battery held back | 0.25 |
| `--turn-time` | Seconds lost in each turn between lines | 0 |
| `--flight-overhead` | Seconds per flight for takeoff, climb, descent and landing | 0 |
| `--keepout FILE` | GeoJSON/KML whose polygons are keep-out zones (repeatable) | none |
| `--keepout-buffer` | Safety margin around keep-out zones in metres | 5 |
| `--geojson-out`, `--plan-out`, `--svg-out`, `--csv-out` | Output files | off |
| `--json` | Print the summary as machine-readable JSON in SI units | off |

Lines along the long side of the area usually mean fewer lines and fewer turns, but on concave shapes the extra transit across notches can make the total path longer. Try two or three headings and compare (on the bundled `flood_plain.geojson`, heading 0 gives 7.13 km and heading 90 gives 8.63 km).

### More realistic flight time (optional)

By default the flight time is a lower bound: path length divided by speed. Add allowances if you know them:

```bash
sweepsar plan area.geojson --altitude 60 --speed 10 --endurance-min 20 --turn-time 4 --flight-overhead 90
```

`--turn-time` is added for every turn between lines and `--flight-overhead` once per flight (takeoff, climb,
descent, landing). The battery check and the sorties use the same totals. Wind is still not modelled.

### Expanding-square search around a point

`sweepsar square --center LAT,LON --radius METRES --altitude M --speed M/S` plans an expanding square that
starts at the last known point and grows until it covers at least `2 x radius` on both axes. Camera, overlap,
battery, allowance and output options work as for `plan`; `--heading` sets the direction of the first leg.
The path is one flight starting at the datum, with no sorties, and it does not know about keep-out zones.
Use it for a small, high-probability area first, then cover the wider area with `plan`.

Add `--json` to print the same machine-readable summary as `plan --json` (`sorties` is empty).

## 3. Read the result

```text
area:         4.00 ha
flight lines: 8 (spacing 27.0 m, swath 90.0 m)
path length:  1.77 km
flight time:  3.0 min (lower bound: no turns, climb or wind)
battery:      OK (usable 15.0 min)
```

If the survey does not fit one battery, the tool prints a list of sorties. Every sortie starts and
ends at the **first waypoint** of the survey, which it treats as the launch point. With
`--plan-out survey.plan` it writes `survey_1.plan`, `survey_2.plan`, and so on.

## 4. Use the files

- **`.svg`**: open in any browser. Green dot is the start, red dot the end. Works offline.
- **`.geojson`**: contains the area and the flight path. Open in QGIS or geojson.io to check it
  against a real map.
- **`.csv`**: waypoint index, latitude, longitude and altitude, for spreadsheets and other tools.
- **`.plan`**: a minimal QGroundControl mission holding only survey waypoints at the chosen
  altitude (relative to the takeoff point). General steps in QGroundControl: open the Plan view,
  load the file, then add your own takeoff and return-to-launch items, set failsafes, and review
  every waypoint on the map. Exact menu names differ between QGroundControl versions, and the
  export has not been tested against all of them.

## Troubleshooting

- `error: no Polygon found`: the file holds points or lines, not a polygon.
- `error: a single flight line plus the return trip exceeds the battery`: even one line is too
  long for the usable battery. Use a bigger battery, a smaller area, or a different `--heading`.
- Unexpected line count: lines are spread evenly across the area, so spacing can be slightly smaller than requested but never larger.
