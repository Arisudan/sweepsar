# Safety and limits

sweepsar produces a **proposal**. A qualified operator is responsible for every flight.

## What the tool never does

- Connect to, arm, configure or command any vehicle.
- Check airspace, weather, terrain, obstacles or local regulations.

## What the model assumes

- Flat ground and constant altitude above the takeoff point.
- Constant ground speed, no wind.
- A pinhole camera with the sensor and lens you give it.
- The first waypoint is a safe place to launch and recover.

## What to check before any flight

1. Open the plan in your ground station and inspect every waypoint on a real map.
2. Compare the area with obstacles, trees, masts and people on the ground.
3. Confirm legal permission and airspace for the area and altitude.
4. Add your own takeoff, return-to-launch and failsafe settings. The `.plan` file has none.
5. Add real margin to flight time. The estimate is a minimum, and the default 25 % reserve is a starting point.
6. Test the aircraft and battery on the ground, with propellers off, before arming for flight.

## Expanding-square pattern

The pattern starts at the point you give. SweepSAR does not know whether that point is safe to fly over, and the
pattern ignores keep-out zones, terrain and obstacles. Check the whole square on a map before flying it. It is a
single flight and is not split by battery: if it does not fit, reduce `--radius`.

## Time estimates

The default flight time is a lower bound. `--turn-time` and `--flight-overhead` let you add what you have measured
for your aircraft, but they are your numbers, not the tool's, and wind is never modelled. Keep your reserve.

## Known gaps

- No terrain following: over slopes the image footprint and overlap change.
- No obstacle awareness. Keep-out zones are only the ones you supply, and the tool does not know about airspace, terrain or buildings itself.
- Keep-out zones are **not** exported as a geofence. The `.plan` contains waypoints only, so the zones are not enforced in flight.
- The transit from launch to the first line of each sortie, and back, is routed around zones and counted in sortie times (with `--endurance-min`), not in the headline flight time or for `square`. It it is not part of the exported waypoints. Plan that leg yourself, clear of the zones.
- The safety margin around a zone is approximate for strongly concave zones and can fall short at sharp corners.
- Along-track overlap is not modelled.
- Sorties are strips in line order, not compact blocks, so the aircraft may transit far from home.
- The QGroundControl export has not been validated against every release.

Report problems at https://github.com/Arisudan/sweepsar/issues.
