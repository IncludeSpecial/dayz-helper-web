#!/usr/bin/env python3
"""Regenerate locally served ADPL-SA map backgrounds from verified PNG sources.

Requires Python 3, Pillow with WebP support, and curl. Higher encoding
fidelity preserves existing source pixels; it cannot add spatial detail.
"""
import argparse
import hashlib
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from PIL import Image

REVISION = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REVISION}/CETool"
REGIONS = {
    "ChernarusPlus": ("chernarus", 2048, "2baabefadd19f3604dd4a02ee219e12df913222d"),
    "Enoch": ("livonia", 4096, "af66678525a584a7a6ca306899e914deca3a6b33"),
    "Sakhal": ("sakhal", 2048, "b356dfd0b50a685605933d66045f30b22c20320c"),
    "Nasdara": ("nasdara", 2048, "306253d53c79ba122d8ef19fc2c563ffd811960d"),
}
OUT = Path(__file__).resolve().parents[1] / "public" / "maps"

def build(source_root: Path, output: Path):
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        for world, (region, pixels, expected) in REGIONS.items():
            source = source_root / f"{world}.png"
            if not source.exists():
                source.parent.mkdir(parents=True, exist_ok=True)
                run(["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
                     f"{SOURCE}/{world}/map.png", "-o", str(source)], check=True)
            data = source.read_bytes()
            blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            if blob != expected:
                raise ValueError(f"{world}: unexpected Git source blob {blob}")
            with Image.open(source) as raw:
                if raw.size != (pixels, pixels):
                    raise ValueError(f"{world}: unexpected source dimensions {raw.size}")
                image = raw.convert("RGB")
                image.save(temp / f"{region}-detail.webp", quality=97, method=6)
                image.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
                image.save(temp / f"{region}.webp", quality=78, method=6)
        output.mkdir(parents=True, exist_ok=True)
        (output / "detail").mkdir(parents=True, exist_ok=True)
        for region, _, _ in REGIONS.values():
            src = temp / f"{region}.webp"
            (output / src.name).write_bytes(src.read_bytes())
            print(f"{src.name}: {src.stat().st_size} bytes")
            detail = temp / f"{region}-detail.webp"
            (output / "detail" / src.name).write_bytes(detail.read_bytes())
            print(f"detail/{src.name}: {detail.stat().st_size} bytes")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Cache verified official world PNGs outside the public directory")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        build(args.source_dir or Path(tmp), args.output)
