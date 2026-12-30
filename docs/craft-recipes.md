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
