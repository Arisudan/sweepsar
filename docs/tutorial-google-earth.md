# Draw an area in Google Earth and plan it with SweepSAR

This walkthrough uses Google Earth Pro on desktop. You will draw one polygon, save it as a `.kml`
file, plan a survey, and open the results. Install SweepSAR first by following the
[user guide](user-guide.md#install); the commands below are run from the SweepSAR repository
folder.

## 1. Draw the search area

Open Google Earth Pro and navigate to the place you want to search. Use the search box or zoom and
pan the map. Draw only the area you intend to survey, following its boundary as closely as is
practical. Do not include lakes, buildings, restricted areas or other places the aircraft must
avoid. Save one search-area polygon; SweepSAR plans only the first polygon in a KML file.

1. Select **Add Polygon** in the toolbar.
2. In the **New Polygon** window, give the area a name such as `Search Area`. Keep that window open.
3. Click around the boundary on the map to add a point at each corner. Avoid crossing the outline.
   Click **OK** when the outline is complete.
4. Check the polygon on the map and adjust it if needed.

The figure is an illustration of the steps, not a capture of the Google Earth application; labels
and controls can differ by version.

![Illustration of drawing and naming a polygon in Google Earth Pro](assets/google-earth-draw-polygon.svg)

For official Google Earth instructions, see
[Annotating Google Earth Desktop](https://www.google.com/earth/outreach/learn/annotating-google-earth/).

## 2. Export the polygon as KML

In the **Places** panel, right-click the polygon you just created and choose **Save Place As**.
Choose a convenient folder, enter `search-area.kml` as the file name, and choose **KML** as the
file type (not KMZ). Save it. If Google Earth added a `.kmz` extension, repeat the export and
select KML: SweepSAR reads KML files.

![Illustration of saving a Google Earth Pro polygon as a KML file](assets/google-earth-export-kml.svg)

## 3. Plan the survey

Open a terminal in your SweepSAR repository folder. The following command uses the KML you just
saved in that folder. It plans at 60 m altitude and 10 m/s and writes a map preview, GeoJSON, and a
QGroundControl plan:

```bash
sweepsar plan search-area.kml --altitude 60 --speed 10 --endurance-min 20 --geojson-out search-area.geojson --plan-out search-area.plan --svg-out search-area.svg
```

For the example KML shipped with SweepSAR, this command was run and printed:

```text
area:         4.00 ha
flight lines: 8 (spacing 27.0 m, swath 90.0 m)
path length:  1.77 km
flight time:  3.0 min (lower bound: no turns, climb or wind)
battery:      OK (usable 15.0 min)
sorties:      1 (each returns to the first waypoint)
  1: 3.2 min, 1.95 km
```

Those figures are for the bundled example area, not your polygon; your results will vary. To
reproduce this example output, the bundled `examples/field.kml` was copied to the
`search-area.kml` filename used in the command. The flight-time estimate is a lower bound and does
not include turns, climb, landing or wind.

## 4. Open and inspect the results

The command writes these files beside the KML:

- Open `search-area.svg` in a web browser to see the area and proposed flight path.
- Open `search-area.geojson` in a map viewer such as QGIS to inspect the area and path.
- Open `search-area.plan` in QGroundControl's Plan view to inspect the waypoints.

The `.plan` file contains survey waypoints only. It does not include takeoff, return-to-launch,
failsafes or geofences. Before any flight, review the entire plan and follow the
[safety checklist and limits](safety-and-limits.md), including checking airspace, obstacles,
permissions and your real battery margin. SweepSAR is a planning aid, not a flight controller.
