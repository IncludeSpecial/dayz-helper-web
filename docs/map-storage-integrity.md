# Personal map storage integrity

## Reproduced before #18

The deployed #17 map loaded and replaced an entire regional snapshot.
In isolated Chromium tabs sharing one origin/context, open two maps
before either writes. A creates a marker and saves a two-point route.
B adds a different marker, replacing A's saved marker; merely typing
B's route name erases A's saved route, before B saves its own. Both
tabs report success. A third fresh page sees only B, while A still
displays its stale records. The ordered scenario was reproduced at
320×700 and 390×844 on production and at 390×844 with an active
service worker on an exact local #17 build.

An independently injected `QuotaExceededError` on the two Chernarus
map storage keys reproduced three false successes on production at
both mobile sizes: route save, marker import and route import. The
raw saved bytes remained identical, the displayed saved list grew;
route import also dismissed its preview. Using only a route-name and
one point, the previous dirty indicator did not distinguish a failed
autosave from a successful one. These are synthetic browser fixtures,
not evidence of an actual visitor's loss or exhausted quota.

## Protection and limits

Both existing localStorage keys remain unchanged:
`dayz-native-map-v2:<region>` and `dayz-map-routes-v1:<region>`.
A writer compares the **exact originally read raw snapshot** with the
current stored bytes immediately before writing. Unknown/read-failed
base is not treated as an empty map. Where available, the current app
uses a same-origin Web Lock keyed by the exact storage key; cooperating
current tabs serialize read/compare/write. Browsers without Web Locks
use a best-effort synchronous compare and write, not a fully atomic
cross-tab transaction. An already opened older client that does not
use this lock may still write outside it. Storage events improve stale
view feedback but are not the correctness guard. This is not a
cross-device or server backup.

Marker and saved-route list mutations are staged and adopted only on
successful write. Conflict or quota failure does not display a durable
success or replace the saved list with unsaved additions. Pending
drafts/imports stay available in the tab for explicit retry; refreshing
the saved list preserves local work. An edited ID changed or removed
by another tab cannot be silently overwritten or recreated. Region
switches cancel late queued writes; blocked/interrupted work can be
recovered in the same open tab when returning to the region. Plain
viewing and route-name hydration do not write an entire stale snapshot.
The route editor tracks the current exact draft's write outcome; an
unsaved name/point must not be presented as automatically saved. The
route recovery choice explicitly resolves different drafts, not an
automatic union of stale route lists.

Existing v1 marker/route backup contracts, local region scopes and
camera/public-share formats are unchanged. Route v1 still contains
only named saved routes of 2–200 points, not a partial draft. An
unwritten draft remains in the tab until retry, not in that backup.
No new account, server storage, upload or geography is introduced.

## Verification

Run the focused shared writer tests:
`node --test scripts/test-map-storage-guard.mjs`.
The actual browser integration checks also hold a real Web Lock in a
third isolated tab, enqueue two cooperating writers from the same
base, and release it; the second writer cannot overwrite the first.
Marker refresh/retry then preserves both exact records in a fresh
reader. Test in fresh and persistent active-worker profiles, and
exercise injected quota/retry, stale edit/delete/import and existing
marking/backup behaviors.

The final integrated V4 build passed 136 JavaScript tests and 50
Python source/data tests (with pinned official input fixtures).
Chromium verification used isolated synthetic profiles only:

- `browser-map-storage-race.py`: both 320×700 and 390×844, fresh
  and active-worker, real held Web Locks for both keys. A separate
  390×844 ordered-write fallback disables Web Locks and suppresses
  storage events; the immediate exact-base check still rejects stale
  saves. This does not claim atomicity for simultaneous fallback writers.
- `browser-map-marker-storage.py`: both mobile widths, marker
  addition/edit/delete/import, conflict recovery including removed ID,
  exact fallback guard without a storage event, source-independent
  region, quota rejection/retry, pending draft coordinates, A→B→A
  cancellation, unreadable top-level snapshot, post-write verification
  failures, fresh backup/reopen and active worker.
- `browser-map-route-integrity.py`: seven ordinary scenarios per mobile
  width plus 390×844 with active worker, exact saved list and draft
  on conflict, explicit recovery including already-autosaved drafts,
  changed/deleted ID, import/delete, one-point autosave status on quota
  rejection, rapid edits and generation cancellation, unreadable
  top-level state and post-write verification error/mismatch, backup
  correctness/retry. Marker and route statuses were checked on actual
  narrow 320px layouts.
- Existing exact-coordinate and 1000 Unicode-marker backup round-trip
  checks passed, as did old active-worker and shared/personal layer
  checks. The original Chernarus geometry benchmark is byte-identical.

## Current-tab text preview

The route editor's «Текст текущего черновика» is a read-only, human-readable
view of the current tab's point list: region, name, exact X/Z coordinates
in order, direct distances and bearings from the preceding point relative
to map north (not a game compass or a road route). It excludes route IDs,
personal markers and other saved routes. It is not a JSON backup, route
save or confirmation that the current draft was persisted. In particular,
a draft kept only in the current tab after a storage rejection may still
be copied before leaving that tab. Clipboard copying requires the user's
explicit action; a failure leaves the same selectable text for manual
copy. Neither viewing nor copying initiates a storage write, changes the
public camera link, or uploads or sends the text.

## Receiving a pasted waypoint

Select the region shown in a shared route's heading, then paste one point
into the coordinate jump field: either the ordinary two-number X/Z pair,
a literal labelled segment such as `X 13391.9 · Z 6276.5`, or a single
point line emitted by the text preview. The receiver does not import the
route or infer a region, bearing, other coordinates, or a route from prose.
The exact labelled format uses a decimal point; the old bare comma separator
is unchanged. Invalid, out-of-bounds, oversized or multiline input is
rejected before moving the map; multiline clipboard input is intercepted
before native single-line input normalization. The application does not
read the clipboard automatically, save points or alter personal storage.
The existing deliberate vector zoom, native raster cap and protected
marker-draft behavior remain unchanged.

## Selected point to route form

In the route add form, the explicit «Взять координаты выбранной точки»
button copies the coordinates shown on the button into the two input
fields. It uses the current region's valid selected point, not the camera
center, and leaves manually entered fields alone until pressed. It is not
available when editing an existing route point or without a selection.
Changing region or fitting the whole map clears the selection as before.
The button alone does not append a point, change the active tool or map
view, change the public link, or write private storage. The existing
«Добавить точку» action retains responsibility for validating and appending
the point, including existing draft persistence and conflict handling.
