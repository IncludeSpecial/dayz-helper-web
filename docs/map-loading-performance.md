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

## Nasdara compact overview pilot (2027-01-01)

The original Nasdara full point asset contains 26,717 configured CE source
records in 2,067,351 raw bytes (SHA-256
`c61e32e8633ce2f2bcacdfdfeb3500139149942fa6eda19b4b236c7bddbdc7b9`).
The separate 57,965-byte source-bound subset contains all 522 original
points in the five basic categories present in that regional file: medicine
177, police 264, fire 11, fuel 29 and landmarks 41. It retains original
source indexes/coordinates/radii and complete global category/Tier metadata;
source index categories not supplied (e.g. pumps, contamination) imply
nothing about actual objects in the game. Non-drinking water infrastructure
is not substituted. The Chernarus v1 URL and bytes remain unchanged;
Livonia and Sakhal continue their prior behavior. ADPL-SA, Bohemia
Interactive CE revision `7d5a0298ed1382d36e1d95c86f4b88b981961a5f`.
Nasdara subset SHA-256
`b66e1397e407bb2cf26df91b1a100bac521616945edb93178d5b901b8eb1d375`.
Reproduce: `node scripts/build-overview-nasdara.mjs --check`;
`node --test scripts/test-map-overview-nasdara.mjs`.

Actual #15 production fresh cache-disabled Chromium baseline, service worker
blocked, 320×700 and 390×844: direct whole-map schematic Nasdara X8192/Z8192
zoom −6 (64 m/CSS px), and first in-app switch from default cold Chernarus to
Nasdara: all four cases fetched the full file once, with ResourceTiming
231,214 encoded bytes, 231,514 transfer bytes, 2,067,351 decoded bytes. The
15/15 direct and 15/16 switch visible icons, exact composed labels/classes and
transforms, camera and viewport dimensions were captured separately. This
is the point file only, not whole-site payload or actual phone latency.
The candidate deliberately keeps the full-file/compatibility, direct detailed
link and escalation/fallback behavior, while basic overview/detailed browsing
retains an already verified subset across zoom-out, without extra full fetch.
Browser script `scripts/browser-map-overview-nasdara.py` compares exact
icon/camera composition against full-file fallback, tests repeated detail
browsing, worker profiles, delayed responses and explicit escalation.
Encoded candidate transfer must be measured separately on the actual
deployed origin.

Independent candidate real Chromium against the captured production #15
baseline (same two dimensions, direct and switch paths): all four exact
sorted DOM icon compositions (labels, text, classes and position transforms)
and camera/scale/map dimensions match; 15/15 direct and 15/16 switched
icons. Each path loaded the new overview exactly once and never the
full point file. Raw 57,965 and uncompressed local resource transfer
58,265 bytes; production compressed size will be checked separately.
The separate integrated regression also confirmed same-origin malformed
overview fallback equivalence, two successful detail round trips in ordinary
and persistent active service-worker profiles at both mobile sizes (camera
and local state retained); explicit full/nonbasic/compatibility escalation
and failed retry, saved nonbasic direct bypass, detail-first shard entry,
late overview after region switch and uncached detail shard cancellation
all passed. No source-specific full hash is assigned to the subset.

## Livonia and Sakhal basic overviews

The region-bound compact strategy in #16 also applies to the remaining two
regions. The generated files preserve all original source indexes/coordinates/
radii and global category/Tier metadata; they are not full point indexes.

| Region | Full raw bytes | Basic-point subset | Subset raw bytes |
|---|---:|---:|---:|
| Livonia | 1,122,795 | 354 of 13,250 | 41,076 |
| Sakhal | 1,184,773 | 158 of 14,588 | 19,644 |

Livonia basic counts: water 35, medicine 128, police 130, fire service 9,
contamination 8, fuel 9, landmarks 35. Sakhal: medicine 69, police 26, fire
service 30, fuel 10, landmarks 23. Sakhal does not have a water-pump or generic
contamination category in its regional source index; this does not establish
an absence in the game. Other water infrastructure is not part of this subset
and is not substituted as potable water. Source remains the ADPL-SA CE
revision `7d5a0298ed1382d36e1d95c86f4b88b981961a5f`. Full source hashes:
Livonia `e77a366a41352203ae720c5610c12882ae9874c9fba6664046a8c5b94a1685a0`,
Sakhal `f52d2214ed42704fff2f9f80a9bdcfb3d7f7f5d1d96dde0b1dcdbd1a6d654ce1`.
Subset SHA-256: Livonia `68f588b9dba4e3ca324b8424e89b555ccb8f5ddb3ecb67ea4c88697ecbe24962`;
Sakhal `6dc3d94de502c5dabbaa876da966077fb9ee839078cb4af6ae6818b574db11c9`.
Original Chernarus and Nasdara assets are byte-identical.

Live #16 measured actual fresh cache-disabled external Chromium 320×700 and
390×844, direct whole-map schematic and first switch from the default
Chernarus view. Each Livonia baseline recorded exactly one full-file request:
122,394 encoded body, 122,694 transfer, 1,122,795 decoded bytes. Each Sakhal
baseline likewise recorded one full-file request: 138,623 encoded,
138,923 transfer, 1,184,773 decoded bytes. The exact direct/switch POI
composition, coordinates, scale and dimensions were captured, not just totals.
Livonia icon counts 14/24 (320 direct/switch) and 14/28 (390); Sakhal 14/14
and 14/21 respectively. Candidate raw files are smaller than even the measured
compressed full responses, but candidate encoded savings must be measured on
production after rollout. No claim about total-page bytes or latency.

Validation: `node scripts/build-overview-livonia-sakhal.mjs --check` and
`node --test scripts/test-map-overview*.mjs`. Real Chromium regression
`scripts/browser-map-overview-livonia-sakhal.py` compares exact direct/switch
marker/camera composition with full-file fallback and optional live baselines;
captures existing entry measurements using
`DAYZ_CAPTURE_REGIONAL_BASELINE=1 DAYZ_BASE_URL=https://team.ne-nas.ru DAYZ_REGIONAL_BASELINE=/tmp/dayz17`
against the baseline deployment. The existing regional viewer behavior
remains: detail promotion, retained verified basic subset during browsing,
retirement on region/full escalation, exact full-file fallback on failure,
no subset compatibility hash, existing direct-detailed path. Tests include
ordinary and active-worker repeated browsing, nonbasic and full-search/
compatibility escalation, Tier metadata, failure retry and delayed responses.
No new geometry.
