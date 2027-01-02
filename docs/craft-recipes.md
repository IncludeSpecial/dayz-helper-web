# DayZ-only curated crafting reference

`data/craft-recipes.json` is a compact selected reference, not a complete list of DayZ recipes or a promise of availability on every server. It is suitable for a statically bundled offline page. The Russian labels and summaries are editor-authored adaptations; exact class identifiers are from the files. No images, extracted game assets, weapons, ammunition, explosives or weapon attachments are included. The medical category describes **virtual inventory items only**, not real-world medical advice.

Official source: [BohemiaInteractive/DayZ-Script-Diff stable commit 806f1085](https://github.com/BohemiaInteractive/DayZ-Script-Diff/commit/806f1085c4f350b96ea2adfb314d16738f634659), committed 2026-12-15 11:30:32 UTC, message **Build 1.30.164484, Scripts Rev. 128487**. The revision is independently confirmed by [pinned scripts.txt](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts.txt). It matches the [official Steam release notes](https://dayz.com/article/general/dayz-badlands-out-now/dayz-steam-patch-notes). The current stable source was checked on 2026-12-30. This is not experimental.

## Rights

Source material © BOHEMIA INTERACTIVE a.s., adapted under [DayZ Public License (DPL)](https://www.bohemia.net/community/licenses/dayz-public-license-dpl); [upstream license notice at this revision](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/README.md). Noncommercial, DayZ-only, attribution required, no endorsement. The script-derived JSON is separate licensed content; general project licensing cannot extend these rights. Do not monetize or reuse this material outside DayZ without independent permission. No game installation, extraction, repacking, or third-party game content was used.

## Reproduction / auditing

The generator rejects any unreviewed source bytes. Only the files explicitly listed in `HASHES` in the generator are needed; it never discovers recipes automatically, and it checks registrations after removing comments. It validates each selected ingredient group and all statically declared result classes. The registration manager may reference numerous unrelated game recipes, but none are included by this generator.

Obtain the explicitly pinned, officially published DPL source files into a local directory (outside the website tree). This example fetches only the reviewed files, including the registration and seed helper scripts:

```sh
python - <<'PY'
import pathlib, runpy, urllib.request
env = runpy.run_path('scripts/build-craft-recipes.py')
source = pathlib.Path('/tmp/dayz-craft-source')
source.mkdir(exist_ok=True)
for filename in env['HASHES']:
    url = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Script-Diff/{env['REVISION']}/{env['BASE']}/{filename}.c"
    (source / (filename + '.c')).write_bytes(urllib.request.urlopen(url, timeout=30).read())
PY
python scripts/build-craft-recipes.py --source-dir /tmp/dayz-craft-source
DAYZ_CRAFT_SOURCE_DIR=/tmp/dayz-craft-source python scripts/test-craft-recipes.py
```

Unit tests also run without source files (exact reproducibility verification then skips):

```sh
python scripts/test-craft-recipes.py
```

Notes: `InsertIngredient` may register a parent class rather than a concrete item or an exact set of descendants. Selected ingredient examples are not all possible alternatives. `Inventory_Base` is explicitly conditional: game tags, config values and `PluginRepairing` determine compatibility; no complete item applicability list is claimed. Empty results means this action replaces or modifies an existing item; open-can is a dynamic result. Drysack is a color prefix, not a concrete item. Some recipes may not run due to health, quantity, attachment or game/server-specific state. Seed output depends on the inherited script and is random, not guaranteed even when the static result quantity is set. Only fixed values directly verified in the reviewed scripts are displayed. Commented registrations (e.g. CleanRags, RepairEyePatch) are not included. Other omitted recipes are intentional. Actual server configuration and live inventory behavior were not tested.

For a new patch, review the new stable commit, source usage rights, exact bytes and registrations. Update curated rows and `HASHES` only after review; never bypass source checking or auto-import arbitrary recipes.

## Exact CE-to-recipe navigation (#19)

The map item card now links only two reviewed exact static result
classes: `CourierBag` → `craftcourierbag` and `ImprovisedBag` →
`craftimprovisedbag`. The current pinned catalogue already verifies
the former from BurlapSack and Rope and the latter from WoodenStick
and CourierBag. These are in-game recipes only. All four existing
regional CE item tables contain those exact class IDs with Nominal 0
(not proof of recipe-only acquisition or actual availability).
Related/similarly named, abstract, or otherwise unknown classes do
not receive links. A tiny static allowlist does not import the full
craft catalogue into the map or add a cold-map network request.

The explicit «Как изготовить (в новой вкладке)» link opens
`/craft?recipe=<exact catalogued ID>` without leaving the user's map
session. The destination shows/focuses only the exact validated
recipe; unknown, invalid, or repeated query values give a warning and
normal catalogue rather than guessing. The normal search/category and
favorite filters are unaffected when moving within Craft; opening a
link does not write favorites or map state. Returning to the original
tab preserves selected item, filters and local map drafts. Existing
nominal/usage warnings still apply.

`scripts/test-craft-links.mjs` verifies exact catalogue output IDs and
all four existing item tables. `scripts/browser-craft-links.py` checks
both 320×700 and 390×844 real Chromium, direct and new-tab navigation,
favorite/filter state and back/forward, invalid/duplicate queries,
no unintended links or cold item/recipe fetch, and narrow layout.
The original pinned recipe dataset and attribution are unchanged.

## Exact recipe ingredient CE navigation

Select an explicit region in Craft (no preselected region or stored preference).
Links are shown only for 18 concrete ingredient IDs with a positive nominal
target and nonempty candidate categories in **each** of the four existing
regional CE item tables. This is a conservative navigation allowlist verified
against the existing pinned catalog and published CE configuration; the
absence of a link does not imply absence from the game. Abstract/inherited
classes, unknown classes, zero nominal and missing category records are not
linked. The links do not fetch CE datasets or preload the map from Craft.

A native new-tab link opens `/map?region=<exact region>&ingredient=<exact class>`
and shows the exact CE item card, if the selected region's fetched table
still confirms the exact positive-nominal record and matches the pinned CE
revision `7d5a0298ed1382d36e1d95c86f4b88b981961a5f`. Neither the Usage filter nor
Tier display is enabled automatically. Candidate categories and configured
Nominal/Min are not observed item availability or a live server guarantee.
Unknown, repeated, incomplete and mixed camera-link parameters do not trigger
the lookup. Normal share URLs do not contain the ingredient search field.

Opening a lookup does not write the saved workspace region, marker/route
drafts or automatically restored layer preferences; explicit interaction with
the new map session remains available. The originating Craft tab retains its
search, category, favorites and chosen region. No dataset, source pin, license,
or storage schema changes. The unit test `scripts/test-craft-ingredient-links.mjs`
verifies exact classes, region-specific flags, and fail-closed lookup.

## Exact recipe-to-recipe ingredient navigation

Three reviewed ingredient classes have an exact static result in another
catalogued recipe: WoodenPlank in `craftwoodencrate` → `craftwoodenplank`,
CourierBag in `craftimprovisedbag` → `craftcourierbag`, and Rag in
`craftarmbandrag` → `craftrag`. The «Как изготовить» link opens
the exact recipe in Craft (same tab), independent of the region and search
filters. The consumer must actually list the class and the producer must
uniquely list that static result. No parent-class guessing, dynamic result,
or ambiguous producer link is inferred. The three classes have zero
Nominal in the existing CE tables, not proof of actual game availability.

The original ingredient counts, source conditions and official script links
remain visible; the new navigation neither calculates a guaranteed
production quantity nor asserts any live server availability. Returning
through browser history restores the prior recipe or filtered list, with
region selection and favorites unchanged. Recipe links do not prefetch
CE items, trigger local storage writes, or alter the 18 existing regional
CE link classes. Tests: `scripts/test-craft-recipe-chain.mjs`,
`scripts/browser-craft-recipe-chain.py`.
