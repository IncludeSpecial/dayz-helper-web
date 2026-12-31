#!/usr/bin/env python3
"""Build a lossless, independent mask for each nonzero official CE Usage bit.

Sources: official ADPL-SA CE mission areaflags.map and cfglimitsdefinition.xml.
No inferred zones, terrain models or spawn locations. North is image row 0.
"""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from ce_area_flags import AreaFlags

REVISION = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
FLAGS_SHA = "08ecb38450eedaca16e9f531d75920b0a8410fa937f4239a33e66868b2e06d67"
LIMITS_SHA = "07f4dedfb53e97b6150eb2374c539604b5800b8ec4c4ae243e26419aa77d4d26"
COLOR = (139, 67, 185)
EXPECTED_COUNTS = {
    "Military": 78275, "Police": 3607, "Medic": 4022, "Firefighter": 1766,
    "Industrial": 120226, "Farm": 17803, "Coast": 776214, "Town": 0,
    "Village": 156, "Hunting": 67752, "Office": 0, "School": 0, "Prison": 0,
    "Lunapark": 1432, "SeasonalEvent": 0, "ContaminatedArea": 6701, "Historical": 31508,
}


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def read_source(source):
    flags_path, limits_path = source / "areaflags.map", source / "cfglimitsdefinition.xml"
    if sha(flags_path) != FLAGS_SHA or sha(limits_path) != LIMITS_SHA:
        raise ValueError("Source checksums do not match the pinned official CE revision")
    definitions = ET.parse(limits_path)
    usages = [entry.get("name") for entry in definitions.findall("usageflags/usage")]
    tiers = [entry.get("name") for entry in definitions.findall("valueflags/value")]
    if usages != list(EXPECTED_COUNTS):
        raise ValueError("Unexpected CE Usage definitions")
    with AreaFlags(flags_path, 15360, usages, tiers) as flags:
        if (flags.w, flags.h) != (4096, 4096):
            raise ValueError("Unexpected cell grid")
        # Copy to detach the array from mmap. Flips rows precisely once, from
        # south-to-north CE binary order to north-to-south rendered image order.
        words = np.frombuffer(flags.data, dtype="<u4", offset=flags.usage_offset, count=flags.n).copy()
    words = words.reshape(4096, 4096)[::-1]
    if np.any(words >> len(usages)):
        raise ValueError("Undeclared bit encountered")
    return usages, words


def write_mask(mask, path):
    image = Image.fromarray(mask.astype(np.uint8)).convert("P")
    image.putpalette([0, 0, 0, *COLOR])
    # Palette index zero is transparent, index one is the sole category color.
    image.save(path, format="PNG", bits=1, transparency=0, optimize=True)


def build(source, dest):
    usages, words = read_source(source)
    dest.mkdir(parents=True, exist_ok=True)
    metadata = {
        "schema": "dayz-ce-usage-masks-v1", "revision": REVISION, "region": "chernarus",
        "worldSize": 15360, "gridSize": 4096, "cellSize": 3.75, "rowOrder": "north-to-south",
        "sources": {"areaflags.map": FLAGS_SHA, "cfglimitsdefinition.xml": LIMITS_SHA},
        "license": "ADPL-SA", "color": "#8b43b9", "classes": [], "zeroUsageFlags": [],
    }
    # Keep one independent image per bit; multi-bit cells are retained in each
    # corresponding independent mask, never painted over by another category.
    for bit, name in enumerate(usages):
        mask = (words & (1 << bit)) != 0
        count = int(mask.sum())
        if count != EXPECTED_COUNTS[name]:
            raise ValueError(f"{name}: unexpected count {count}")
        if not count:
            metadata["zeroUsageFlags"].append(name)
            continue
        path = dest / f"{name.lower()}.png"
        write_mask(mask, path)
        metadata["classes"].append({"id": name, "bit": bit, "cells": count,
                                    "file": path.name, "sha256": sha(path)})
    (dest / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"{len(metadata['classes'])} independent masks, "
          f"{sum((dest / mask['file']).stat().st_size for mask in metadata['classes']):,} PNG bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "public/maps/data/usage-v1")
    args = parser.parse_args()
    build(args.source_dir, args.output)
