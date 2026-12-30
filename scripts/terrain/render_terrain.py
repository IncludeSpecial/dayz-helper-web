#!/usr/bin/env python3
"""Offline, license-gated XYZ tile renderer for simple game-world data."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np
from PIL import Image, ImageDraw

SCHEMA = "dayz-terrain-v1"
MAX_INPUT_BYTES = 100 * 1024 * 1024
MAX_FEATURES = 100_000
MAX_POINTS = 2_000_000
MAX_INLINE_GRID = 4096
MAX_NPY_GRID = 16385
VALIDATION_CHUNK_SAMPLES = 1_000_000
MAX_ZOOM = 6
HALO = 40
TERRAIN_STOPS = np.array([0.0, .28, .53, .78, 1.0])
TERRAIN_PALETTE = np.array([[54, 68, 46], [95, 106, 68], [157, 145, 98], [166, 153, 125], [215, 205, 182]], dtype=float)
FILL = {"forest": "#43573b", "grass": "#798656", "sand": "#b7a16b", "rock": "#99927f",
        "industrial": "#857f72", "water": "#456e80", "building": "#d2c2a2"}
ROAD = {"path": ("#b1aa8a", 3.0), "road": ("#ded0a6", 7.0), "major": ("#e3cf90", 12.0)}


class InvalidDataset(ValueError):
    pass


def fail(message: str) -> None:
    raise InvalidDataset(message)


def string(obj: Any, key: str, maxlen: int = 500) -> str:
    val = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(val, str) or not val.strip() or len(val) > maxlen:
        fail(f"{key} must be a non-empty string of at most {maxlen} characters")
    return val.strip()


def number(value: Any, lo: float, hi: float, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        fail(f"{label} must be finite and between {lo} and {hi}")
    return float(value)


def point(value: Any) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        fail("coordinate must be [x, y]")
    return number(value[0], 0, 1, "x"), number(value[1], 0, 1, "y")


def points(value: Any, minimum: int) -> list[tuple[float, float]]:
    if not isinstance(value, list) or not minimum <= len(value) <= 100_000:
        fail(f"feature must contain {minimum} to 100000 coordinates")
    result = [point(p) for p in value]
    if len(set(result)) < minimum:
        fail("feature has too few distinct coordinates")
    return result


def feature_list(obj: dict, key: str) -> list:
    val = obj.get(key, [])
    if not isinstance(val, list) or len(val) > MAX_FEATURES:
        fail(f"{key} must be an array of at most {MAX_FEATURES} entries")
    if any(not isinstance(f, dict) for f in val):
        fail(f"{key} entries must be objects")
    return val


def bounds(coords: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    return min(p[0] for p in coords), min(p[1] for p in coords), max(p[0] for p in coords), max(p[1] for p in coords)


def elevation_grid(raw: dict, input_dir: Path | None) -> tuple[np.ndarray, float, float]:
    has_inline = "elevation_m" in raw
    has_npy = "elevation_npy" in raw
    if has_inline == has_npy:
        fail("provide exactly one of elevation_m or elevation_npy")
    if has_inline:
        grid = raw["elevation_m"]
        if not isinstance(grid, list) or not 2 <= len(grid) <= MAX_INLINE_GRID or not isinstance(grid[0], list) or not 2 <= len(grid[0]) <= MAX_INLINE_GRID:
            fail("elevation_m must have 2–4096 rows and columns")
        cols = len(grid[0])
        if any(not isinstance(row, list) or len(row) != cols for row in grid):
            fail("elevation_m must be rectangular")
        # Populate once, one row at a time: do not create an extra matrix of floats.
        arr = np.empty((len(grid), cols), dtype=np.float64)
        for i, row in enumerate(grid):
            arr[i, :] = [number(v, -10000, 100000, "elevation sample") for v in row]
    else:
        if input_dir is None:
            fail("elevation_npy requires a dataset input directory")
        name = string(raw, "elevation_npy")
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() != ".npy":
            fail("elevation_npy must be a relative .npy path without parent traversal")
        root = input_dir.resolve()
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            fail("elevation_npy must point to a file within the input directory")
        try:
            arr = np.load(path, mmap_mode="r", allow_pickle=False, max_header_size=10000)
        except (ValueError, OSError) as exc:
            fail(f"invalid elevation_npy: {exc}")
        if not isinstance(arr, np.memmap):
            if hasattr(arr, "close"):
                arr.close()
            fail("elevation_npy must be an uncompressed NumPy .npy array")
        if arr.dtype.kind not in "iuf" or arr.dtype.itemsize not in {2,4,8}:
            fail("elevation_npy dtype must be 16-, 32- or 64-bit integer or float")
        if not arr.flags.c_contiguous:
            fail("elevation_npy must be row-major (C-contiguous)")
        if arr.ndim != 2 or any(not 2 <= dim <= MAX_NPY_GRID for dim in arr.shape):
            fail("elevation_npy must have 2–16385 rows and columns")

    # Read bounded chunks to detect nonfinite/out-of-bounds values and compute
    # the global hypsometric range exactly once, not on every tile. A 16k map
    # can be 1+ GiB on disk but each validation chunk is ~8 MiB maximum.
    step = max(1, VALIDATION_CHUNK_SAMPLES // arr.shape[1])
    lo, hi = math.inf, -math.inf
    for start in range(0, arr.shape[0], step):
        chunk = arr[start:start + step]
        if not np.isfinite(chunk).all():
            fail("elevation samples must be finite")
        chunk_lo, chunk_hi = float(chunk.min()), float(chunk.max())
        lo, hi = min(lo, chunk_lo), max(hi, chunk_hi)
        if lo < -10000 or hi > 100000:
            fail("elevation sample out of range -10000 to 100000 m")
    return arr, lo, hi


def validate(raw: Any, input_dir: Path | None = None) -> dict:
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA:
        fail(f"schema must be {SCHEMA}")
    meta = raw.get("metadata")
    if not isinstance(meta, dict):
        fail("metadata object is required")
    terrain_id = string(meta, "terrain_id", 64)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", terrain_id):
        fail("terrain_id must be a safe lowercase slug")
    source = string(meta, "source")
    parsed_source = urlparse(source)
    if parsed_source.scheme not in {"https", "http", "urn"} or (parsed_source.scheme != "urn" and not parsed_source.netloc):
        fail("source must be an HTTP(S) or URN provenance identifier")
    if meta.get("redistribution_allowed") is not True:
        fail("redistribution_allowed must be explicitly true; verify rights before rendering")
    label = string(meta, "title", 120)
    license_name = string(meta, "license")
    if license_name.lower() in {"unknown", "none", "tbd", "unlicensed"}:
        fail("a concrete license or permission reference is required")
    attribution = string(meta, "attribution")
    revision = string(meta, "revision", 120)
    width = number(meta.get("width_m"), 100, 1_000_000, "width_m")
    height = number(meta.get("height_m"), 100, 1_000_000, "height_m")
    arr, elevation_min, elevation_max = elevation_grid(raw, input_dir)
    point_count = 0
    polygons = []
    for key, allowed in [("landcover", {"forest", "grass", "sand", "rock", "industrial"}),
                         ("water", {"water"}), ("footprints", {"building"})]:
        for f in feature_list(raw, key):
            kind = f.get("kind", "water" if key == "water" else "building" if key == "footprints" else None)
            if not isinstance(kind, str) or kind not in allowed:
                fail(f"invalid {key} kind")
            coords = points(f.get("ring"), 3)
            point_count += len(coords)
            # Simple outer rings only: reject zero-area geometry.
            if abs(sum(coords[i - 1][0]*p[1] - p[0]*coords[i - 1][1] for i, p in enumerate(coords))) < 1e-12:
                fail(f"zero-area {key} polygon")
            polygons.append((kind, coords, bounds(coords)))
    roads = []
    for f in feature_list(raw, "roads"):
        kind = f.get("kind")
        if not isinstance(kind, str) or kind not in ROAD:
            fail("invalid roads kind")
        coords = points(f.get("line"), 2)
        point_count += len(coords)
        roads.append((kind, coords, bounds(coords)))
    if point_count > MAX_POINTS:
        fail(f"more than {MAX_POINTS} feature vertices")
    places = []
    ids = set()
    for f in feature_list(raw, "places"):
        pid = string(f, "id", 100)
        if pid in ids:
            fail(f"duplicate place id {pid}")
        ids.add(pid)
        x, y = point(f.get("point"))
        places.append({"id": pid, "name": string(f, "name", 150), "kind": string(f, "kind", 40), "x": x, "y": y})
    return {"metadata": {"terrain_id": terrain_id, "title": label, "license": license_name, "source": source,
                         "attribution": attribution, "revision": revision, "width_m": width, "height_m": height,
                         "redistribution_allowed": True},
            "elevation": arr, "elevation_min": elevation_min, "elevation_max": elevation_max,
            "polygons": polygons, "roads": roads, "places": places}


def load(path: Path) -> dict:
    if path.stat().st_size > MAX_INPUT_BYTES:
        fail(f"input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        # Prevent JSON's nonstandard NaN and Infinity tokens.
        raw = json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda v: fail(f"invalid constant {v}"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid JSON input: {exc}")
    return validate(raw, path.parent)


def sample(elevation: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Bilinear height lookup; y is normalized south-to-north."""
    xx = np.clip(x, 0, 1) * (elevation.shape[1] - 1)
    yy = (1 - np.clip(y, 0, 1)) * (elevation.shape[0] - 1)
    x0 = np.floor(xx).astype(np.int32)
    y0 = np.floor(yy).astype(np.int32)
    x1 = np.minimum(x0 + 1, elevation.shape[1] - 1)
    y1 = np.minimum(y0 + 1, elevation.shape[0] - 1)
    fx, fy = xx - x0, yy - y0
    return ((1 - fy) * ((1 - fx) * elevation[y0, x0] + fx * elevation[y0, x1])
            + fy * ((1 - fx) * elevation[y1, x0] + fx * elevation[y1, x1]))


def relief(data: dict, z: int, tx: int, ty: int, size: int) -> Image.Image:
    world = size * (1 << z)
    px = (np.arange(-HALO, size + HALO) + tx * size + 0.5) / world
    py = 1 - (np.arange(-HALO, size + HALO) + ty * size + 0.5) / world
    x, y = np.meshgrid(px, py)
    elev = data["elevation"]
    h = sample(elev, x, y)
    lo, hi = data["elevation_min"], data["elevation_max"]
    fraction = (h - lo) / (hi - lo) if hi > lo else np.full(h.shape, .45)
    rgb = np.stack([np.interp(fraction, TERRAIN_STOPS, TERRAIN_PALETTE[:, c]) for c in range(3)], axis=-1)
    # Fixed physical sampling distance independent of zoom, avoiding hillshade seams.
    dx = 1 / max(1, elev.shape[1] - 1)
    dy = 1 / max(1, elev.shape[0] - 1)
    gx = (sample(elev, x + dx, y) - sample(elev, x - dx, y)) / (2 * dx * data["metadata"]["width_m"])
    gy = (sample(elev, x, y + dy) - sample(elev, x, y - dy)) / (2 * dy * data["metadata"]["height_m"])
    # Northwest light in world coordinates, nonnegative diffuse shade.
    shade = np.clip((.65 * gx - .65 * gy + .4) / np.sqrt(1 + gx*gx + gy*gy), -.5, .8)
    rgb *= (0.82 + .35 * shade[..., None])
    return Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), "RGB")


def intersects(a, b) -> bool:
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


class FeatureIndex:
    """Uniform-grid bounding-box index, with a fallback for very broad features."""
    CELLS = 32
    MAX_BUCKETS_PER_FEATURE = 64

    def __init__(self, features):
        self.features = features
        self.buckets = {}
        self.global_ids = []
        for i, feature in enumerate(features):
            x0, y0, x1, y1 = self.cell_bounds(feature[2])
            if (x1-x0+1)*(y1-y0+1) > self.MAX_BUCKETS_PER_FEATURE:
                self.global_ids.append(i)
                continue
            for x in range(x0, x1+1):
                for y in range(y0, y1+1):
                    self.buckets.setdefault((x,y), []).append(i)

    @classmethod
    def cell_bounds(cls, box):
        return tuple(max(0, min(cls.CELLS-1, math.floor(v*cls.CELLS))) for v in box)

    def query(self, box):
        x0, y0, x1, y1 = self.cell_bounds(box)
        candidates = set(self.global_ids)
        for x in range(x0, x1+1):
            for y in range(y0, y1+1):
                candidates.update(self.buckets.get((x,y), ()))
        # Retain source order so overlapping features render deterministically.
        return [self.features[i] for i in sorted(candidates) if intersects(self.features[i][2], box)]


def draw_tile(data: dict, z: int, tx: int, ty: int, size: int, polygon_index=None, road_index=None) -> Image.Image:
    img = relief(data, z, tx, ty, size)
    draw = ImageDraw.Draw(img, "RGB")
    n = 1 << z
    world = size * n
    tile_bounds = ((tx * size - HALO)/world, 1 - ((ty+1)*size + HALO)/world,
                   ((tx+1)*size + HALO)/world, 1 - (ty*size-HALO)/world)
    def local(coords):
        return [(round(x*world - tx*size + HALO), round((1-y)*world - ty*size + HALO)) for x, y in coords]
    # Landcover over the shaded palette, then water, major paths, and footprints.
    # Footprints are last, only at closer scales.
    polygons = (polygon_index or FeatureIndex(data["polygons"])).query(tile_bounds)
    roads = (road_index or FeatureIndex(data["roads"])).query(tile_bounds)
    for kind, coords, box in polygons:
        if kind == "building":
            continue
        draw.polygon(local(coords), fill=FILL[kind])
    pixels_per_m = world / math.sqrt(data["metadata"]["width_m"] * data["metadata"]["height_m"])
    for kind, coords, box in roads:
        color, metres = ROAD[kind]
        stroke = max(1, min(32, round(pixels_per_m * metres)))
        draw.line(local(coords), fill="#4a493b", width=min(34, stroke+2), joint="curve")
        draw.line(local(coords), fill=color, width=stroke, joint="curve")
    if z >= 2:
        for kind, coords, box in polygons:
            if kind == "building":
                draw.polygon(local(coords), fill=FILL[kind], outline="#635c4b")
    return img.crop((HALO, HALO, HALO + size, HALO + size))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def render(data: dict, output: Path, tile_size: int, max_zoom: int, quiet: bool = False) -> dict:
    if tile_size not in (256, 512):
        fail("tile_size must be 256 or 512")
    if isinstance(max_zoom, bool) or not isinstance(max_zoom, int) or not 0 <= max_zoom <= MAX_ZOOM:
        fail(f"max_zoom must be an integer from 0 to {MAX_ZOOM}")
    output = output.absolute()
    if output.exists():
        fail(f"output already exists: {output} (choose a new path)")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".terrain-stage-", dir=output.parent))
    count = 0
    polygon_index = FeatureIndex(data["polygons"])
    road_index = FeatureIndex(data["roads"])
    try:
        for z in range(max_zoom+1):
            if not quiet:
                print(f"Rendering zoom {z}: {(1 << z)**2} tiles", flush=True)
            for x in range(1 << z):
                folder = stage / "tiles" / str(z) / str(x)
                folder.mkdir(parents=True)
                for y in range(1 << z):
                    draw_tile(data, z, x, y, tile_size, polygon_index, road_index).save(folder / f"{y}.png", optimize=False)
                    count += 1
        write_json(stage / "places.json", {"schema": "dayz-places-v1", "coordinate_space": "normalized-southwest", "places": data["places"]})
        manifest = {"schema": "dayz-raster-tiles-v1", **data["metadata"], "tile_size": tile_size,
                    "min_zoom": 0, "max_zoom": max_zoom, "tile_count": count,
                    "tile_url": "tiles/{z}/{x}/{y}.png", "labels_url": "places.json",
                    "scheme": "xyz", "coordinate_space": "normalized-southwest",
                    "projection": "game-local-equirectangular", "image_origin": "northwest",
                    "elevation_samples": {"rows": int(data["elevation"].shape[0]), "columns": int(data["elevation"].shape[1]),
                                          "min_m": data["elevation_min"], "max_m": data["elevation_max"]}}
        write_json(stage / "manifest.json", manifest)
        if output.exists():
            fail("output appeared while rendering; refusing to overwrite")
        stage.rename(output)
        return manifest
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="local JSON file with verified redistribution rights")
    parser.add_argument("output", type=Path, help="new output directory (must not exist)")
    parser.add_argument("--tile-size", type=int, choices=[256, 512], default=256)
    parser.add_argument("--max-zoom", type=int, choices=range(MAX_ZOOM+1), default=3)
    args = parser.parse_args()
    try:
        result = render(load(args.dataset), args.output, args.tile_size, args.max_zoom)
    except (InvalidDataset, OSError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    print(f"Rendered {result['tile_count']} tiles; manifest: {args.output / 'manifest.json'}")


if __name__ == "__main__":
    main()
