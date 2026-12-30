# DayZ Helper — offline terrain renderer (prototype)

Independent renderer intended for a **future** integration into DayZ Helper PR #4, base head `8cf877023e260a52fdb59ae5d9ffa419901f0059`. This is not a map extraction tool and does not include actual DayZ geography. The only included data is the invented fixture in the test file. Nothing is fetched from the network and nothing is published. Do not copy XAM imagery, protected game files, or other mapping service assets unless you have independently obtained permission to do so and to redistribute the rendered derivative tiles.

## Requirements

Python 3.10+ and `numpy`, `Pillow`. Install via `python -m pip install -r requirements.txt` in your own virtual environment. Tests use the Python standard library's unittest.

```sh
python -m unittest -v test_render_terrain
python render_terrain.py /your/authorized/dataset.json /your/new/static/terrain-directory --tile-size 256 --max-zoom 4
```

The output path must not already exist. The renderer writes a staged directory and then renames it; upon failure unfinished staging files are removed. Important: the tool enforces the presence of provenance, license and explicit redistribution attestation. It **does not independently verify** that an attestation is truthful or that the license permits every intended use. The operator must verify underlying rights, attribution, derivatives and any additional conditions before serving files.

## Input format: dayz-terrain-v1

Local UTF-8 JSON object, up to 100 MiB.

- `schema`: exactly `dayz-terrain-v1`.
- `metadata`: lowercase safe `terrain_id` slug, readable `title`, `source` (HTTP(S) URL or URN identifying provenance; never fetched), `license` (concrete license or documented permission reference), `revision`, `attribution`, `redistribution_allowed: true`, `width_m` and `height_m` (positive real dimensions, 100–1,000,000 meters). These are input declarations; the program cannot verify them independently.
- Supply exactly one elevation source. `elevation_m`: rectangular matrix of finite elevation samples in meters, 2–4096 rows and columns; first row north, last row south, columns west to east. Samples span the entire extent including endpoints. Range -10,000 to 100,000 m.
- For high-resolution inputs, use `elevation_npy`: a **relative** path to an uncompressed, numeric, row-major NumPy `.npy` 2-D raster inside the dataset JSON's directory (no parent traversal, absolute paths or symlinks escaping that directory). Supports 2–16,385 rows and columns; same north-first origin, meter range and endpoint extent as inline data. Supported dtypes are 16-, 32- and 64-bit numeric integers/floats. Pickle/object data, compressed NPZ, Fortran-order, nonfinite values, and out-of-range dimensions/elevations are rejected. The array is opened read-only via memory mapping and validated in chunks (~1M samples), storing min/max once. For a licensed existing NumPy array, `np.save("elevation.npy", np.ascontiguousarray(array, dtype=np.float32), allow_pickle=False)` is one way to create a compatible file; the renderer never downloads or generates terrain data. Do not copy source grids into the static output unless independently required and licensed.
- All optional vector arrays are in the same **normalized Cartesian coordinate space** (x and y each inclusive 0–1, origin southwest; x east, y north). Use source-authorized geometry.
  - `landcover`: objects with `kind` (forest, grass, sand, rock, industrial), `ring` outer polygon as array of [x,y].
  - `water`: objects with `ring`, optional `kind: "water"`.
  - `roads`: objects with `kind` (path, road, major), `line` list of [x,y]. The renderer uses generic cartographic widths; these are aesthetic, not measured source widths.
  - `footprints`: objects with `ring`, optional `kind: "building"`; shown at zoom ≥2. No height/semantic claims are inferred.
  - `places`: objects with unique `id`, `name`, `kind` and `point: [x,y]`.
- Rings are simple, nonzero-area exterior rings (closing duplicate is optional); holes, multipolygons and automatic GIS reprojection are not supported. Provide valid topology. Limit 100k entries per feature array and 2M total line/polygon vertices, subject to input file size.
- Example structure and test data are in `synthetic()` in the tests. Do not put that fixture into website public assets.

## Outputs and web integration

```
manifest.json
places.json
tiles/{z}/{x}/{y}.png
```

The manifest (`dayz-raster-tiles-v1`) records source, license/attribution, revision, dimensions, tile size, zoom range, count, sample dimensions, URL template, and coordinate scheme. `places.json` (`dayz-places-v1`) stores normalized x,y separately so text labels can be styled/decluttered by the UI. Do not render untrusted names as raw HTML. Display manifest attribution beside any tile map.

XYZ starts top-left (northwest); normalized point [x,y] maps to pixel [x * tile_size * 2^z, (1-y) * tile_size * 2^z]. Tiles cover one square normalized world at z0. For a non-square source, the normalized raster visually stretches to square; distance measurements must use width_m and height_m independently and never assume square physical metres. A Leaflet CRS.Simple adapter must match its zoom scale to `tile_size` (256 or 512) and transform label/marker positions with the same Y inversion. Use static hosting only after reviewing rights for the exact manifest revision.

## Scope / limitations

- Renders hypsometric colors and northwest hillshade from bilinear elevation samples, plus generalized land cover, bodies of water, roads and object footprints. Tile halo reduces vector clipping and shading seams. Full-resolution source is not inferred; more zoom does not create missing geographic detail.
- Independently renders each zoom level (not a downsample of higher tiles). No contours, hillshade texturing, terrain-specific textures, georeferencing, imagery or official terrain datasets. Roads/polygons use solid cartographic fills and generic styling. No geometry repair, holes, antialiasing of vector geometry, yet.
- Maximum zoom 6 (5,461 tiles, potentially sizable output). Default 3 (85 tiles). At z6, 256 px means a 16,384×16,384 raster; 512 px means 32,768×32,768. A 15–16 km square world with a genuine 1m terrain source can therefore be rasterized around 1 m/px with 256px tiles at z6 (but interpolation and higher zoom cannot invent source detail). 512px z6 increases the pixel count and output, not the underlying data resolution. Tile-by-tile processing keeps image memory bounded (NumPy file pages are managed by the OS; the 1+ GiB grid is not loaded as a full RAM array), but an in-memory uniform-grid spatial index reduces per-tile vector scans while preserving feature order. Very dense or world-spanning features can still be expensive; larger production data needs simplification, more advanced spatial partitioning, and parallel/cached rendering. Higher zoom and 512 px output are opt-in. Prefer 256 px and conservative zoom until a genuinely licensed sample is available.
- Does not deploy the site or modify the existing app; separate integration, preview and attribution review are required.
