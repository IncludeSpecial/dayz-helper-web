# Estimated object-origin relief — DayZ Helper

This is an experimental, optional overlay, **off by default**, not a ground-truth DEM, contour map, water/land classification, or replacement for the existing satellite/official terrain layer. Do not use the approximation to label true ground altitude or guarantee navigability. The separate official Livonia relative relief layer remains unchanged.

## Provenance and license

Bohemia Interactive a.s., official DayZ Central Economy public repository, pinned revision `7d5a0298ed1382d36e1d95c86f4b88b981961a5f`:
https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/7d5a0298ed1382d36e1d95c86f4b88b981961a5f

Source files are `dayzOffline.{chernarusplus,enoch,sakhal,nasdara}/mapgroupcluster*.xml`. Each generated report records exact paths and verified Git blob SHA-1 fingerprints. Nasdara files 03,04,05 are excluded because they share identical source blobs with Livonia. Livonia validation uses `CETool/Enoch/layers/elevation.tga`, verified blob `30becc213a598c85f4bfd823b0ecf84ee12ac498`. No protected game-file extraction, third-party map scraping, or externally supplied unlabeled datasets.

The source and derivative relief imagery/data retain ADPL-SA: attribution, noncommercial use, Arma and DayZ only, share alike. See https://www.bohemia.net/en/licenses/arma-and-dayz-public-license-share-alike-adpl-sa . The independent generator/test code does not change those data terms. Keep the existing in-app attribution/disclaimer and map NOTICE.

## Method and limitations

Only explicit ordinary path/road/rail and selected stump/fallen tree classes are accepted by default. Buildings, subterranean/bridge classes, standing trees and unknown model origins are excluded. Object positions contain X,Y,Z in world meters, but Y is the model origin, not necessarily ground height. In Livonia, the published relative raster correlates strongly with path origins (Pearson 0.999647, direct relative fit median absolute residual 0.60 m / p95 2.03 m). Mature tree origins can be systematically 6–10 m above comparable ground-like samples. This result is an empirical reference fit, not independent validation of exact absolute altitude.

Chernarus and Sakhal shipped overlays use the conservative default classes. Nasdara uses the validated class-offset option: match standing trees to retained nearby ground-like observations within 7.5 m, fit offsets on complete 1km spatial folds 0–2, select using separate fold 3 and fail closed on fold 4. Only FigTree1 and FigTree3 passed support/offset tests. Their corrections are about 2.187m and 3.468m respectively. FigTree2 remains excluded for inadequate test support. The surface check uses held-out original ground-like object Y in fold4, not true measured terrain. It shares fold4 with the fail-closed class check and is therefore a regression check, not an unbiased accuracy guarantee for all terrain. Corrected standing origins do not become measured ground heights.

Spatial duplicates are reduced using 5m median bins and atypical origins rejected using nearby support. Inverse-distance interpolation uses no more than eight neighbours, requires ≥3 within 150m, nearest ≤100m, and the query must lie within their local convex hull. The alpha mask is ordinal sample support (0 unavailable, 100 weak, 180 moderate, 255 strong); no probability/accuracy interpretation. No one-sided extrapolation. Display smoothing is weighted 1.5px Gaussian only within the original support mask, never fills gaps; no contour lines or absolute altitude labels. The raw local estimate remains unchanged. This is not a coastline mask; narrow water gaps between observations can still interpolate. Leave the base map visible below and allow toggling off.

Shipped 1024² maps (meters per pixel: Chernarus/Sakhal 15, Nasdara 16):

| Region | Raster area supported | Strong support | Ground-like holdout p95 |
|---|---:|---:|---:|
| Chernarus | 28.88% | 24.06% | 14.069m |
| Sakhal | 6.31% | 4.59% | 11.463m |
| Nasdara (calibrated) | 17.70% | 14.73% | 3.051m |

Holdout p95 refers only to the supported subset of held-out objects, not true terrain or uncovered cells. Chernarus/Sakhal use deterministic 100m block holdout; Nasdara uses the 1km fold check above, so p95 numbers across methods are not direct comparisons. See `holdout.coverage` and sample counts in each JSON. Sakhal standing-tree calibration was not shipped because held-out regional surface p95 worsened; its conservative mask remains. Nasdara conservative support was only 2.79%; the calibrated candidate materially improves coverage without using its erroneous cluster files.

## Reproduction (offline with licensed source files already present)

Python 3.10+ and numpy, scipy, Pillow. Verify the source directory contains the pinned public recursive Git tree metadata as `tree.json`, matching cluster XML files at their original relative paths, and `elevation.tga` if reproducing the optional Livonia reference validation. The script refuses SHA mismatches.

```sh
python -m pip install numpy scipy Pillow
python -m unittest discover -s scripts -p 'test_estimated_relief.py' -v
python scripts/build-estimated-relief.py --source-dir /path/to/authorized-ce --output /tmp/relief-default --regions chernarus sakhal --pixels 1024
python scripts/build-estimated-relief.py --source-dir /path/to/authorized-ce --output /tmp/relief-calibrated --regions nasdara --calibrated-standing --pixels 1024
```

Only copy `{region}-estimated-relief.webp` and `{region}-estimated-relief.json` as `public/maps/estimated-relief/{region}.{webp,json}`. Local .npy and separate -support.webp artifacts are not needed by the site and must not be added to public assets; the rendered WebP includes the exact support mask as alpha. The generator and tests stay outside public map data.
