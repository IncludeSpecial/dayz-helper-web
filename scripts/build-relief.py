#!/usr/bin/env python3
"""Render Livonia's published Central Economy elevation and water masks.

Requires Python 3, Pillow, numpy, curl. This is relative relief, not a
calibrated DEM: contour bands are source grayscale units, NOT metres.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageFilter

REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}/CETool/Enoch/layers"

def tga_8bit(path):
    b = path.read_bytes()
    if struct.unpack("<BBBHHBHHHHBB", b[:18]) != (0,0,11,0,0,0,0,0,4096,4096,8,32):
        raise ValueError(f"Unexpected grayscale TGA header in {path}")
    out = bytearray()
    p = 18
    while len(out) < 4096**2:
        code = b[p]
        p += 1
        n = (code & 127) + 1
        if code & 128:
            out.extend([b[p]] * n)
            p += 1
        else:
            out.extend(b[p:p+n])
            p += n
    if len(out) != 4096**2 or p != len(b):
        raise ValueError(f"Invalid RLE in {path}")
    return Image.frombytes("L", (4096, 4096), bytes(out))

def render(elevation, water, destination):
    # Source elevation stores relative grayscale values only. Smooth one
    # source pixel to reduce quantization artifacts before hillshading.
    elev = np.asarray(tga_8bit(elevation).filter(ImageFilter.GaussianBlur(1)), dtype=np.float32)
    water_image = tga_8bit(water)
    if sum(water_image.histogram()[1:255]):
        raise ValueError("Expected binary water mask")
    wet = np.asarray(water_image) == 255
    low = np.array([114, 132, 101], dtype=np.float32)
    middle = np.array([174, 178, 132], dtype=np.float32)
    high = np.array([215, 200, 157], dtype=np.float32)
    level = elev / 255.0
    ramp = np.empty((*elev.shape, 3), dtype=np.float32)
    for channel in range(3):
        ramp[:,:,channel] = np.interp(level, [0.0, 0.44, 1.0], [low[channel], middle[channel], high[channel]])
    # Stylized directional illumination of relative gradient; no absolute
    # elevation or geographic features inferred from color alone.
    dy, dx = np.gradient(elev)
    grad_x = dx * 0.6
    grad_y = dy * 0.6
    light = (0.65 + 0.48 * grad_x + 0.48 * grad_y) / np.sqrt(1 + grad_x**2 + grad_y**2)
    shade = np.clip(0.82 + light * 0.32, 0.64, 1.20)
    ramp *= shade[..., None]
    # Relative contour boundaries every 16 source grayscale units;
    # explicitly not altitude contours at measured metre intervals.
    bands = (elev // 16).astype(np.uint8)
    contour = np.zeros(elev.shape, dtype=bool)
    contour[:, 1:] |= bands[:, 1:] != bands[:, :-1]
    contour[1:, :] |= bands[1:, :] != bands[:-1, :]
    ramp[contour] *= 0.77
    ramp[wet] = [66, 122, 144]
    image = Image.fromarray(np.uint8(np.clip(ramp,0,255)), "RGB")
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, quality=91, method=6)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, help="Cached elevation.tga and enoch_water.tga")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1]/"public/maps/detail/livonia-relief.webp")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        root = args.source_dir or Path(temporary)
        root.mkdir(parents=True, exist_ok=True)
        for file in ("elevation.tga", "enoch_water.tga"):
            if not (root/file).exists():
                subprocess.run(["curl","-fLSs","--retry","2","-o",str(root/file),f"{SOURCE}/{file}"], check=True)
        render(root/"elevation.tga",root/"enoch_water.tga",args.output)
        print(f"{args.output}: {args.output.stat().st_size} bytes (4096 x 4096)")
        overview_path=args.output.with_name(args.output.stem+"-overview.webp")
        with Image.open(args.output) as full:
            overview=full.convert("RGB")
            overview.thumbnail((1024,1024),Image.Resampling.LANCZOS)
            overview.save(overview_path,quality=84,method=6)
        print(f"{overview_path}: {overview_path.stat().st_size} bytes (1024 x 1024)")
