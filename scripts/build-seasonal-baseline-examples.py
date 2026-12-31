#!/usr/bin/env python3
"""Extract standard mission CE Christmas-event examples, NOT seasonal overrides.

The two Christmas missions do not publish their own cfgeventspawns.xml.
Terrain fallback is documented, but the public standard mission file is
not verified as identical to installed terrain defaults or server state.
"""
import argparse
import hashlib
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path
import urllib.request

spec = importlib.util.spec_from_file_location("explicit", Path(__file__).with_name("build-seasonal-events.py"))
explicit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(explicit)

DEFAULT_FILES_DOC = "https://community.bistudio.com/wiki/DayZ%3ACentral_Economy_setup_for_custom_terrains#Default_files"
PROVENANCE = "standard-mission-examples-not-verified-terrain-defaults"
WORLD = {"chernarus": 15360, "livonia": 12800}
FILES = {
    "chernarus": ("dayzOffline.chernarusplus/cfgeventspawns.xml", "ChristmasOffline.ChernarusPlus/db/events.xml"),
    "livonia": ("dayzOffline.enoch/cfgeventspawns.xml", "ChristmasOffline.Enoch/db/events.xml"),
}
HASHES = {
    "dayzOffline.chernarusplus/cfgeventspawns.xml": "c90d4ff987c98094a30fc088d8050258ba3d1a82677d97b86c0b466a0af349b8",
    "ChristmasOffline.ChernarusPlus/db/events.xml": "20e32689f3755e1ca65f7573da9859d5d7512036b50fbf918d75fc2e1b5e0d64",
    "dayzOffline.enoch/cfgeventspawns.xml": "3d2ff517094ece47040b2c306594c0a42681de5d23a52e2b853138082ebabcad",
    "ChristmasOffline.Enoch/db/events.xml": "f30c81e0926526fdc914e5b63cd94f0457f57fb420b2b0b97115fba08632965d",
}
EXPECTED = {"chernarus": {"tree": (13, 13), "sleigh": (21, 21)}, "livonia": {"tree": (17, 17), "sleigh": (23, 22)}}
OUTPUT = Path(__file__).resolve().parents[1] / "public/maps/data/seasonal-christmas-2026-baseline.json"


def read_xml(relative, source_dir):
    digest = HASHES.get(relative)
    if not digest:
        raise ValueError(f"Unsupported source: {relative}")
    if source_dir is not None:
        raw = (source_dir / relative).read_bytes()
    else:
        with urllib.request.urlopen(f"{explicit.RAW}/{relative}", timeout=30) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected source SHA256: {relative}")
    return ET.fromstring(raw)


def build(source_dir=None):
    data = {
        "schema": "dayz-ce-seasonal-baseline-examples-v1",
        "edition": "christmas-2026",
        "provenance": PROVENANCE,
        "announcedStartDate": "2026-12-14",
        "announcedEndDate": "2027-01-11",
        "announcementUrl": explicit.ANNOUNCEMENT,
        "defaultFilesDocumentation": DEFAULT_FILES_DOC,
        "sourceRevision": explicit.REVISION,
        "sourceUrl": f"{explicit.REPO}/tree/{explicit.REVISION}",
        "license": "ADPL-SA",
        "licenseUrl": explicit.LICENSE_URL,
        "copyright": "Bohemia Interactive a.s.",
        "scope": "Standard mission example coordinates, not explicit seasonal position files, verified installed terrain defaults, actual seasonal server positions or live event/loot availability.",
        "regions": {},
    }
    for region, size in WORLD.items():
        spawns_path, events_path = FILES[region]
        spawns, events = read_xml(spawns_path, source_dir), read_xml(events_path, source_dir)
        region_data = {"worldSize": size, "sourceFiles": {}, "events": {}}
        for role, relative in [("standardMissionPositions", spawns_path), ("seasonalEventDefinitions", events_path)]:
            region_data["sourceFiles"][role] = {"url": f"{explicit.REPO}/blob/{explicit.REVISION}/{relative}", "sha256": HASHES[relative]}
        for kind, (event_id, mode) in explicit.EVENTS.items():
            raw_count = len(explicit.unique_event(spawns, event_id).findall("pos"))
            points = explicit.extract(spawns, events, kind, size)
            if (raw_count, len(points)) != EXPECTED[region][kind]:
                raise ValueError(f"Unexpected raw/unique {region}/{kind} counts")
            region_data["events"][kind] = {"eventId": event_id, "positionMode": mode, "rawCount": raw_count, "points": points}
        data["regions"][region] = region_data
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    output = explicit.encode(build(args.source_dir))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(output)
    print(f"{len(output)} bytes, SHA256 {hashlib.sha256(output).hexdigest()}")


if __name__ == "__main__":
    main()
