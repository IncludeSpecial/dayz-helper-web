#!/usr/bin/env python3
"""Regenerate DayZ Helper's locally served, ADPL-SA map backgrounds.

Requires Python 3, Pillow with WebP support, and curl.
"""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from PIL import Image

REVISION = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REVISION}/CETool"
REGIONS = {"ChernarusPlus": "chernarus", "Enoch": "livonia", "Sakhal": "sakhal", "Nasdara": "nasdara"}
OUT = Path(__file__).resolve().parents[1] / "public" / "maps"

with TemporaryDirectory() as tmp:
    temp = Path(tmp)
    for world, region in REGIONS.items():
        source = temp / "source.png"
        run(["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
             f"{SOURCE}/{world}/map.png", "-o", str(source)], check=True)
        with Image.open(source) as raw:
            if raw.width != raw.height:
                raise ValueError(f"{world}: unexpected aspect ratio")
            image = raw.convert("RGB")
            image.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
            image.save(temp / f"{region}.webp", quality=78, method=6)
    OUT.mkdir(parents=True, exist_ok=True)
    for region in REGIONS.values():
        src = temp / f"{region}.webp"
        (OUT / src.name).write_bytes(src.read_bytes())
        print(f"{src.name}: {src.stat().st_size} bytes")
