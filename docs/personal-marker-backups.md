# Personal marker coordinates and v1 backups

Personal markers stay in the user's browser, with independent regional
workspaces. The X/Z numeric inputs accept fractional metres, as the
existing coordinate search and marker v1 format already do. This lets a
position such as X13481.7/Z6116.1 remain exact when saved, reloaded,
renamed, exported and imported. Required fields, finite in-world bounds,
80 UTF-16 code-unit labels and the 1,000-marker regional cap stay in place.

A valid synthetic 1,000-marker v1 export with 80-character Unicode names
can exceed the previous 256 KiB file guard even if compacted. File and
decoder now share a 1 MiB UTF-8 byte limit. Up to 80 code units per name
can use up to six bytes per unit when JSON-escaped; 1 MiB admits the
supported schema maximum including numbers, punctuation and indentation.
The v1 format is unchanged and old files remain accepted; invalid, too
large, wrong-region or over-count imports are rejected, preserving actual
existing markers. Imports add unique markers only and never delete
existing ones. No server upload, real user file access or basemap upload.
Tests: `node --test scripts/test-map-workspace.mjs` and
`python scripts/browser-map-marker-backup.py` in synthetic browser profiles.

Live #15 browser baseline on 320×700 and 390×844: the exact decimal input
failed native step validation and could not save; a valid 264,077-byte compact
1,000-marker Unicode test backup was rejected by the old byte cap.
The exact pretty export fixture is 298,097 bytes.
Candidate real Chromium at both mobile viewport sizes passed exact
save/reload/rename and export/import into fresh profiles, old v1 import,
deduplication and atomic invalid/oversize/wrong-region rejection. At
390×844 the application exported all 1,000 Unicode test markers in the
298,097-byte file and imported it into a fresh profile with exact content;
repeat import did not change it, and total-count overflow was rejected.
