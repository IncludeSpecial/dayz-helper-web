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
