# DayZ Helper — Chernarus map quality benchmark

Reference (visual/functional only): [XAM ChernarusPlus 1.30](https://dayz.xam.nu/#13575.00;6480.00;6). DayZ Helper production comparison on 2026-12-30: [same game coordinate, schematic zoom 0](https://team.ne-nas.ru/map?region=chernarus&mode=schematic&x=13575&z=6480&zoom=0). These are independent maps, **not an authorization to reuse XAM data, tiles, or code**.

## Observed comparison

Both views were centered at the coastal Solnichniy test location X13575 / Z6480. Helper's 100 m scale occupies ~100 CSS px; XAM's 100 m grid spacing is ~106 CSS px so the game-world scale is approximately matched. This is a local visual comparison, not a coverage or geodetic survey.

| Feature | XAM, observed at this location | Current Helper / PR #7 |
| --- | --- | --- |
| Satellite | Distinguishable terrain, paved roads, rails, structures and trees | Official 2048² image, 7.5 m per source pixel, visibly blurred at this scale |
| Cartographic view | Separate light neutral background with crisp road/rail lines, visible building outlines and terrain/coast detail | Schematic layers over blurred satellite; no complete topographic source |
| Road/rail | Visible coastal paved road and railroad, junctions and local routes | Short independent CE sample axes; the paved coastal road and many other roads are not present in the available CE export |
| Buildings | Visible footprint shapes in base image | Official CE object positions; small subset of approximate historical rectangles |
| Vegetation | Tree-like symbols and forest context | Exact configured CE vegetation origins/aggregates when enabled; no crown extent or complete forest coverage |
| POI readability | Compact icons, named settlements | Large marker clusters at 1 m/CSS px can obscure structures; limited distinction between source locality and settlement center |

## Improvements using verified data

1. A separate clean, crisp cartographic presentation that does not upscale satellite pixels. Render only source-backed land/water classification, actual configured object positions, existing source extents/axes, and distinct optional evidence layers. Do not label an unsurveyed flat context as an elevation/topographic map.
2. At detailed zoom, display actual points compactly, retain popup/search accessibility, and keep source geometries visible. Avoid collapsing nearby unrelated points into one large generic marker. Keep overview aggregation and viewport bounds for performance.
3. Current source CE building-loot-centre hulls can show the spread of configured centres, not the building's exterior; historical rectangles and hulls must be visually distinct and explicitly optional. No claims of walls, shape completeness, walkability, or live loot.
4. Improve event and building names with exact validated source IDs, not inferred place centroids. Do not duplicate markers or remove raw IDs needed by loot matching.
5. Source gap remains: obtaining a current licensed higher-resolution satellite and actual road, structure, and terrain datasets is the only way to close the geometric gap. A larger WebP, interpolation, or imagined road/terrain vectors cannot substitute for them.

## Release QA

- Compare desktop and mobile at X13575/Z6480 zoom 0 against the previous production view, once with sparse layers and once with compact village/town/industrial/vegetation visibility. Explicitly verify that the standalone presentation does not download the satellite when hidden, only visible spatial shards are needed, water/land and candidate structures are distinguishable, no giant clusters obscure the detailed view, public links preserve the chosen presentation without changing recipient preferences, and existing search/popup/measure/route controls still work.
- Building test close-up X13418/Z6357 zoom 1: verify distinct current CE configured-point hulls and historical rectangles, including Land_House_1W09 (only hull) and Land_House_2W01 (both). Keep the station as a point if it lacks an admitted hull. No fabricated geometry.
- Event test nearby X13213.5/Z6894.0: the existing train-candidate pin must be searchable by vetted readable name and raw CE group ID, with no duplicate pin or live spawn claim.
- Check the actual map in a fresh mobile browser, not only generated images or unit tests. Do not ship with half-loaded layers, misleading source claims, private state leakage, illegal external tile mirroring, or fake HD.

## Expanded raster pilot (v2)

The pilot is now expanded using only the pinned original CE image (2048² / native 7.5 m). The existing eight chains remain unchanged; seven visually reviewed additional strips yield 28 more independent chains, bringing the totals to 36 chains, 1,560 native pixel centres and 12.80 km of pixel-chain length (not surveyed road length). Row or column scan follows only locally distinct grey bands; ambiguous/rejected pixels, pixels whose footprint touches classified water, and short disconnected fragments are excluded. This does **not** close the XAM geometry gap or establish road type, width, surveyed centreline, connectivity or navigability. No new imagery or increased native resolution. Representative new view positions for real browser verification: east south X13490/Z4840, southeast curve X12800/Z3800, southwest coast X2800/Z2100, south coast X5000/Z2300 and northern arterial X6500/Z12700, zoom 0. Keep road pilot opt-in; old cached clients can load the unchanged v1 file, new clients load the versioned v2 asset. The source pixel overlays were independently reviewed; integrated browser QA is required for release.

## Quick search and seasonal companion

At the benchmark X13575/Z6480, the small generated Chernarus index contains 274 existing CE-derived points/anchors, 54,654 raw JSON bytes versus 1,866,752 raw bytes of the full point file (not network transfer measurements). User-entered “Солнечный”, Solnechny and Solnichniy resolve the same spawn-area reference before possible events; “вода” and “топливо” expose categorized configured structures by distance from map center, separate non-drinking infrastructure. Explicit full object and compatibility search remain available. No additional geometry. See `docs/chernarus-quick-search.md`. Optional Christmas 2026 points in Sakhal/Nasdara are separately sourced and opt-in; see `docs/seasonal-christmas-2026.md`.

## Expanded raster pilot (v3)

Further source review of the same official 2048² / 7.5 m CE image found 14 distinct additional reviewed strips (west edge and coast, southeast harbor approach and coast, south-city bypass and bay, and clearly visible inland western, northern and central bands). The 36 previous chains / 1,560 native centres remain identical; 41 additional chains / 883 centres bring the total to 77 chains / 2,443 centres. Summed centre-to-centre pixel-chain length is approximately 20.177 km (+7.377 km), **not surveyed road length**. Most added strips use the original contrast/brightness test. Only four visually distinct dim inland strips use separately recorded lower-but-still-conservative local score ≥42, both-side contrast ≥9, mean RGB ≥63, channel spread ≤35. Their guides remain narrow (rounded centre ±1 pixel), continuity and six-pixel minimum run unchanged; all strips discard any original 7.5 m pixel touching classified water in any of four 3.75 m cells. Every accepted span was independently reviewed against its unresampled source crop. No route linking, inferred width, navigability, classification, or resolution increase. The v1/v2 assets remain byte-identical; v3 is separate. Reproduction: `scripts/build-raster-road-pilot-v3.py --source <verified map.png> --proof-dir <temporary directory>`. Suggested live checks at zoom 0: west coast X1804/Z2209, west inland X2584/Z12071, south bypass X7879/Z3184, southeast harbor approach X11839/Z3454, inland north X8741/Z12896, central X7534/Z7519. X7680/Z9000 remains uncovered in narrow mobile viewports (do not equate lack of traced pilot geometry with fetch or rendering failure).

At zoom 0, geometric clipping of v3 at approximate prior 320×434 / 390×578 map rectangles verifies 3/5 independent chains intersect the Solnichniy view (X13575/Z6480), 4/4 the earlier northern view (X6364/Z12709), and 1/1 the central view (X7680/Z7680) that was uncovered in v2. X7680/Z9000 intersects zero at both sizes. Actual viewport status uses current Leaflet bounds rather than these fixed rectangles; shown chain counts are intersection counts, not surveyed lengths. An empty loaded layer is explicitly distinguished from network failure, with no automatic camera changes or preference writes.

The compact quick search now also indexes existing CE records in Livonia (227), Sakhal (392) and Nasdara (338), with no new geographic positions. See `docs/chernarus-quick-search.md` for source provenance and limits; no named or potable pump entries are claimed for Sakhal/Nasdara.

## 2026-12-31: same-place quality trial after #12

Rechecked the unchanged pinned 2048² Chernarus CE screenshot around the original X13575/Z6480 zoom 0. Visual source crop/trace inspection and the unchanged standard/dim contrast profiles plus independent water mask did not establish a new visible qualifying road chain in this viewport. Ambiguous pier/construction and inland-spur bands were rejected; a small southwest route candidate is outside both original phone frames. Official CE and DayZ-Misc heads remain pinned; road model templates without actual released matching placements are not geography. No new road, terrain, building or higher-resolution raster claim.

Baseline production #12 and candidate in Chromium: 320×700 phone had actual map 312×378.75 CSS px, 390×844 had 382×536.875, both 1 m/CSS px, identical shared banner and panel state. Same geometry-only layers (roads:raster-pilot, ce:rail, origins:ce, natural:sea), same X13575/Z6480, map-only PNGs were byte-identical across before/after: 320 SHA-256 `fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`, 390 SHA-256 `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`. These screenshot hashes describe the checked browser and fonts, not a portable rendering contract.

A separate readability comparison added the already published service and context layers (labels:spawn, ref:reference, poi:water, poi:fuel). In the original 320 view no actual service caption fits, as expected. In the 390 view the existing pump by the left edge now has a caption. At X13418/Z6357 zoom 0, the 320 view shows the pump caption and no longer puts the reference label under the scale control; the 390 view displays the pump and fuel captions while retaining both placed context labels. At zoom 1 both sizes label the existing pump. Captions are capped at two, placed after context labels using real icon/control rectangles and actual screen bounds; no caption in dense overview and no new asset fetch. Configured service structures only, not current fuel or safe/drinkable water. `scripts/browser-map-service-captions.py` reproduces the relevant actual viewport checks. This is improved **readability only**, not a topographic or resolution gain and not XAM parity.

A separate same-profile browser reproduction showed that leaving a shared map used to replace the user's visible saved preset with fallback layers despite leaving saved bytes intact. The exit action now restores the current mode's personal preset read-only, while explicit dismissal of a personal preset remains distinct. `scripts/browser-map-personal-layers.py` and active-worker tests cover both UI controls, disabled/empty/fresh and schematic-specific states, personal marker/route/preference bytes and actual camera state.

## 2026-12-31: loading and seasonal examples after #13

No new surveyed roads, terrain, building outlines, HD raster, or vegetation coverage was established. Rechecked pinned upstream CE and DayZ-Misc heads; no change. Fixed original geometry comparison against the live #13 baseline at X13575/Z6480 zoom 0, same geometry-only layers, same panel/banner and phone viewports 320×700 (312×378.75 CSS map) and 390×844 (382×536.875 CSS map). Actual before/after screenshots again identical: 320 SHA-256 `fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`, 390 `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`. The improved initial overview loading is functional, not geometric; see [map-loading-performance.md](map-loading-performance.md). The optional Christmas standard mission examples have separate provenance and coordinates, not source-level improvement at Solnichniy; see [seasonal-christmas-2026.md](seasonal-christmas-2026.md). Keep this original matched-view link separate from any feature demo.

## 2026-12-31: search and overview round-trip

Official CE and DayZ-Misc HEADs were checked again at the existing pinned
revisions, with no new licensed geometric source. Real fresh Chromium
production #14 versus candidate: the same original X13575/Z6480 zoom 0,
geometry-only layers, panels and 320×700 / 390×844 viewport sizes once again
produce identical map-only PNGs (312×378.75 CSS px and 382×536.875 CSS px;
SHA-256 `fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`
and `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`).
No new road, building, terrain, or HD raster, no claim of XAM parity.
The search ranking, nearest services from a fixed named spawn-area anchor,
and returning from zoomed detail to the verified compact overview improve
map usage but not its geometry. See `chernarus-quick-search.md` and
`map-loading-performance.md`.

## 2027-01-01: Nasdara overview and personal marker backups

No new licensed geometric source: official CE and DayZ-Misc HEADs remain
the pinned revisions. Real #15 production versus candidate Chromium
at the original X13575/Z6480 zoom 0 geometry-only link still produces
identical map-only PNGs at both 320×700 and 390×844 (same 312×378.75 /
382×536.875 CSS px, 1 m/CSS px, SHA-256
`fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e` and
`db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`).
The Nasdara basic overview and exact fractional personal marker/backup
handling are functional improvements, not map resolution or geometry.

## 2027-01-01: remaining regional overviews and map workspace

The official Central-Economy, DayZ-Misc, DayZ-Samples and Script-Diff
heads were rechecked at the existing pinned revisions; no new licensed
Chernarus geometry or higher-resolution raster was identified. The actual
live #16 and integrated candidate original benchmark (X13575/Z6480, zoom
0, geometry-only layers) produced byte-identical map-only PNGs at both
320×700 and 390×844, respectively 312×378.75 and 382×536.875 CSS px at
1 m/CSS px. SHA-256 `fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`
and `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`.
The original road pilot is unchanged: three/four intersecting traces at
these sizes, 259.95/411.01 m of clipped source-pixel chain, not surveyed
road length. Regional overview, search/bearing, and marker draft changes
improve usability, not topology, imagery or source resolution. No XAM
asset reuse or geographic parity claim.

## 2027-01-01: personal map persistence

Official CE, DayZ-Misc, DayZ-Samples and Script-Diff heads remain at
the existing pinned commits. No new admitted licensed geometry or
higher-resolution Chernarus source was identified. The actual live
#17 and initial integrated candidate original benchmark (X13575/Z6480
zoom 0, same geometry-only layers) produced identical map-only PNGs
at 320×700 and 390×844 respectively 312×378.75 and 382×536.875 CSS px
at 1 m/CSS px. SHA-256 `fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`
and `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`.
Storage integrity is a user-workspace reliability improvement, not
cartographic geometry or resolution; no claim of XAM parity.

## 2027-01-02: deliberate scale retention for typed coordinates

Official CE, DayZ-Misc, DayZ-Samples and Script-Diff heads are still
unchanged. No admitted new geometry or higher-resolution raster was
identified. Real live #18 and integrated #19 original benchmark
(X13575/Z6480 zoom 0, same geometry-only layers) produced identical
map-only PNGs at both 320×700 and 390×844, respectively 312×378.75 and
382×536.875 CSS px, 1 m/CSS px. SHA-256
`fdc0ed8a040c41882806ba965f19817f93d35886ad94d0b6c09a06d395ee889e`
and `db1c428c4674f4a47b1d738d71f729de7f8b1f119055ae7fc38c718baabba6c0`.

An independent real mobile comparison on #18 from X13418/Z6357 zoom 1
(0.5 m/CSS px), entering X13575/Z6480 in the coordinate form, reset the
camera to zoom 0 (1 m/CSS px). It silently changed the comparison scale.
The coordinate action now retains a more detailed current vector zoom
(up to the current map maximum), while overview jumps still promote to
zoom 0. Satellite/relief behavior remains unchanged. Ten real Chromium
scenarios in `scripts/browser-map-coordinate-zoom.py` cover both mobile
sizes, schematic/cartographic, deep and overview, active service
worker, exact coordinate reading/copying, equivalent search scale,
shared public layers, and unchanged local marker/route/preference bytes.
This is navigation quality at a deliberate scale, not a new cartographic
source, higher native resolution, or XAM parity.
