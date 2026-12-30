#!/usr/bin/env python3
"""Derive explicitly configured Christmas 2026 event bases from pinned CE XML.

This is a noncommercial ADPL-SA derivative, not runtime event/loot telemetry.
Only Sakhal and Nasdara are included in this independently checked subset.
"""
import argparse
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

REVISION = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
REPO = "https://github.com/BohemiaInteractive/DayZ-Central-Economy"
RAW = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REVISION}"
LICENSE_URL = "https://www.bohemia.net/en/licenses/arma-and-dayz-public-license-share-alike-adpl-sa"
ANNOUNCEMENT = "https://dayz.com/article/general/christmas-event-2026"
WORLD = {"sakhal": 15360, "nasdara": 16384}
EVENTS = {"tree": ("StaticChristmasTree", "uniform"), "sleigh": ("StaticSantaCrash", "fixed")}
EXPECTED = {"sakhal": {"tree": 25, "sleigh": 38}, "nasdara": {"tree": 22, "sleigh": 86}}
FILES = {"cfgeventspawns.xml": "spawns", "db/events.xml": "events"}
HASHES = {
    "ChristmasOffline.sakhal/cfgeventspawns.xml": "9e440ef6c910e24f86a5ddb3c6dbdd7fe4b6d27331f11aace4dfcc3b6f921ffe",
    "ChristmasOffline.sakhal/db/events.xml": "8b5200a79b8470a28bff5c3f0f50e12aa25c8c2ca95c08fa805ff2a77e82cceb",
    "ChristmasOffline.nasdara/cfgeventspawns.xml": "14c6a89758cb18f9e3fdb2acf1b5c18b237302602d734db9f18a2775bcca617b",
    "ChristmasOffline.nasdara/db/events.xml": "ace34df94c05b05d7678dc0e97f505f3cb62cd16fbd0edd87160577c01780d8b",
}
OUTPUT = Path(__file__).resolve().parents[1] / "public/maps/data/seasonal-christmas-2026.json"


def read_xml(relative, source_dir):
    if relative not in HASHES:
        raise ValueError(f"Unsupported pinned source {relative}")
    if source_dir is not None:
        raw = (source_dir / relative).read_bytes()
    else:
        with urllib.request.urlopen(f"{RAW}/{relative}", timeout=30) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != HASHES[relative]:
        raise ValueError(f"Unexpected source SHA256: {relative}")
    return ET.fromstring(raw)


def unique_event(root, event_id):
    entries = root.findall(f"event[@name='{event_id}']")
    if len(entries) != 1:
        raise ValueError(f"Expected exactly one event {event_id}")
    return entries[0]


def coordinate(raw, size):
    try:
        value = Decimal(raw)
    except (InvalidOperation, TypeError):
        raise ValueError(f"Invalid coordinate {raw!r}") from None
    if not value.is_finite() or not (0 <= value <= size):
        raise ValueError(f"Coordinate outside world: {raw!r}")
    return value


def extract(spawns, events, kind, size):
    """Return unique configured X/Z; retain the XML coordinate precision."""
    event_id, position = EVENTS[kind]
    definition = unique_event(events, event_id)
    if definition.findtext("active") != "1" or definition.findtext("position") != position:
        raise ValueError(f"Inactive or unexpected positioning mode: {event_id}")
    bases = unique_event(spawns, event_id)
    points = []
    seen = set()
    for pos in bases.findall("pos"):
        pair = tuple(coordinate(pos.get(axis), size) for axis in ("x", "z"))
        if pair not in seen:
            seen.add(pair)
            points.append({"x": float(pair[0]), "z": float(pair[1])})
    return points


def build(source_dir=None):
    data = {
        "schema": "dayz-ce-seasonal-events-v1",
        "edition": "christmas-2026",
        "announcedStartDate": "2026-12-14",
        "announcedEndDate": "2027-01-11",
        "announcementUrl": ANNOUNCEMENT,
        "sourceRevision": REVISION,
        "sourceUrl": f"{REPO}/tree/{REVISION}",
        "license": "ADPL-SA",
        "licenseUrl": LICENSE_URL,
        "copyright": "Bohemia Interactive a.s.",
        "scope": "Configured candidate positions only; no live-event or loot availability guarantee; checked Sakhal and Nasdara subset.",
        "regions": {},
    }
    for region, size in WORLD.items():
        prefix = f"ChristmasOffline.{region}"
        roots = {alias: read_xml(f"{prefix}/{file}", source_dir) for file, alias in FILES.items()}
        region_data = {"worldSize": size, "sourceFiles": {}, "events": {}}
        for file in FILES:
            relative = f"{prefix}/{file}"
            region_data["sourceFiles"][file] = {"url": f"{REPO}/blob/{REVISION}/{relative}", "sha256": HASHES[relative]}
        for kind, (event_id, mode) in EVENTS.items():
            points = extract(roots["spawns"], roots["events"], kind, size)
            if len(points) != EXPECTED[region][kind]:
                raise ValueError(f"Unexpected {region}/{kind} count: {len(points)}")
            region_data["events"][kind] = {"eventId": event_id, "positionMode": mode, "points": points}
        data["regions"][region] = region_data
    return data


def encode(data):
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Root of exact pinned CE inputs, with original ChristmasOffline.* relative paths")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    data = build(args.source_dir)
    output = encode(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(output)
    for region, payload in data["regions"].items():
        print(region, {kind: len(event["points"]) for kind, event in payload["events"].items()})
    print(f"{len(output)} bytes, SHA256 {hashlib.sha256(output).hexdigest()}")


if __name__ == "__main__":
    main()
