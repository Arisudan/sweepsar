# Design proposal: terrain-aware altitude

Status: proposal only. Nothing here is implemented; tracked in [#26](https://github.com/Arisudan/sweepsar/issues/26).

Terrain elevation can reduce height above ground, and with it image overlap, when altitude is relative
to takeoff.

- **Elevation data:** start with user-supplied SRTM `.hgt` tiles and a dependency-free reader; treat missing
  tiles and void samples as unknown.
- **Planner behaviour:** begin with warnings showing estimated height above ground and minimum overlap; defer
  automatic altitude adjustments.
- **Export:** keep constant relative-altitude `.plan` files as the default. Validate QGroundControl and
  firmware support before adding terrain-following exports.

Originally drafted with GitHub Copilot in PR #68.
