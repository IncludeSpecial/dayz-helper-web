# Map loading performance

## Hidden schematic raster

Baseline production #13: Chromium 390×844, fresh profile, service worker blocked, cache disabled through routing. Open Livonia schematic, hide the raster from the data/legend panel, switch to never-opened Chernarus and then Nasdara without showing the raster. Network recorded `/maps/chernarus.webp` and `/maps/nasdara.webp` respectively; no destination satellite tiles. These invisible requested overview assets are 326,846 and 602,684 bytes respectively (asset size, not measured transfer timing).

The new code leaves already loaded same-region imagery reusable, but does not instantiate a new hidden schematic overview/detail image. Showing the raster after a hidden region/mode switch lazily creates the correct overview and restarts the normal native tile path. Default-visible fallback is retained; when tiles fail, the fallback overlay remains visible and the retry message occupies its own row on narrow screens. Geometry and coordinates are unchanged. `scripts/browser-map-hidden-basemap.py` checks both phone sizes using cache-disabled real Chromium and blocked satellite tiles, actual loaded fallback, unchanged camera and local marker/route/preset bytes during hide/show, and mode/region switches.

## Chernarus overview point dataset

Ordinary cold `/map` defaults to the full-island Chernarus Cartography view. #13 fetched and parsed all 22,535 exact original objects even when only basic layers were selected. The new revision- and full-source-SHA-bound subset contains all 282 original points in seven basic categories (water 79, medicine 38, police 56, fire service 21, contamination 9, fuel 19, landmark 60) with their original source indexes/coordinates/radii and unchanged global category and Tier metadata. Default Cartography uses 158 of them. The 37,060-byte raw overview asset (SHA-256 `3f8f869747b7d78d4171794bd6e74bd6f27f70eb3fc32d7b1d8d37ef14cddfa5`) replaces the 1,866,752-byte raw full file only while basic overview suffices. Source file SHA-256 `a82692b410a7373bf93a88aeb9ee39a1c37b388a7f5bb59e6eb5115bda5d37a3` and CE revision `7d5a0298ed1382d36e1d95c86f4b88b981961a5f` remain unchanged. Deterministic generator and checks: `node scripts/build-overview.mjs --check`; `node --test scripts/test-map-overview.mjs`.

The subset is never marked as full data or used as a compatibility hash. Non-covered preferences, selecting additional categories, full object search or precise compatibility load original full bytes; zoom to detail promotes to existing verified viewport shards while retaining usable basic points until replacement arrives. Direct detailed links keep the old shard path; errors fall back or report partial data/retry. All map data remains independent, local-only user preferences, no new geography or resolution claim. `scripts/browser-map-overview.py` checks the entry path, exact displayed marker baseline, escalation, failure, stale response, preferences and active worker.

Baseline HTTP network measurement through cloud proxy on production #13: Chromium fresh cache-disabled 320×700 and 390×844, first visible island POI counts 33/51, point file resource timing encoded body 220,264 bytes + 300 header estimate, decoded 1,866,752; CDP throttle 200,000 B/s down,100,000 B/s up,80 ms latency gave point-fetch elapsed 1,789/1,804 ms and first POI insertion from navigation 11,167/12,762 ms. Unthrottled external navigation varied widely due to proxy; no guarantee of timing on actual phones. Controlled localhost (no content encoding) baseline first visible POI elapsed under that throttle 16,725/16,631 ms. Compare with fresh candidate in the same environment and report actual encoded/decoded transfer separately from latency, not total website payload or user network speed. Measurement script: `DAYZ_BASE_URL=http://127.0.0.1:3100 python scripts/browser-map-overview-measure.py`.

Candidate controlled localhost (same port, fresh 320/390 contexts, same CDP settings, no content encoding): 37,060 encoded/decoded body bytes and 37,360 transfer bytes vs 1,866,752/1,867,052 baseline; unchanged 33/51 POI DOM icons and same 64/45.25 m per CSS pixel. Under throttle first POI insertion 5,085/5,215 ms vs 16,725/16,631 ms (single runs, ~69% lower in this uncompressed local simulation, not production or actual phone timing). Point request elapsed 831/840 ms vs 12,281/12,278 ms. Unthrottled local 290/218 ms vs 552/280 ms; not a performance guarantee. Production compresses JSON, so actual transfer savings must be checked separately after rollout.

## Keep the basic overview after detail browsing

Production #14 regression reproduced with real external Chromium in fresh cache-disabled 320×700 and 390×844 contexts: cold Chernarus overview → quick-search «Солнечный» → successful detail vector shards (no full file) → zoom below −3 (11.31 m/CSS px). The old implementation discarded its verified basic subset when the detail response arrived. Both viewport sizes then unnecessarily requested the full point file once: resource timing transfer 220,564 bytes, encoded body 220,264 bytes, decoded 1,866,752 bytes. The overview asset had been requested exactly once.

The revised viewer retains the already-validated overview for the current Chernarus session and atomically restores its points and metadata when returning to basic overview zoom, invalidating pending detail requests. It retires this retained subset on region reload or escalation to full data, including error fallback. Explicit full search, compatibility, non-basic selections, and detail-first links with no retained subset keep their existing full-data behavior. No additional overview fetch, new geography or resolution claim. `scripts/browser-map-overview-roundtrip.py` exercises the round trips, equivalent camera-only fresh view, delayed detail response, preserved local data and active-worker profile.

Integrated real Chromium 320×700 and 390×844: two complete overview/detail
round trips each, with exact basic marker composition matched to an
equivalent freshly opened camera-only view; one overview request and no
full-file request before explicit nonbasic escalation (exactly one full
request then). Delayed uncached shard response could not replace the
restored overview. Persistent profiles with an active service worker passed
two round trips at both dimensions, retaining camera and stored personal
marker/route/preference bytes. This avoids the measured full-file transfer
for the tested path, not every map interaction.
