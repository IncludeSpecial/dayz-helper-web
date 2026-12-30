#!/usr/bin/env python3
"""Build a compact, offline source pack from explicitly licensed BI CE cluster XML + optional BI editable road samples.
Run with downloaded files from the pinned revisions; no installed-game files are read.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import xml.etree.ElementTree as ET

REVISION = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
MISC_REVISION = "d4c78e5bf80ef4236dfea3b3cb229297fbfda6f0"
SCHEMA = "dayz-ce-clusters-v1"
KINDS = ("vegetation", "fruit", "path", "rail")
REGIONS = {
    "chernarus": ("chernarusplus", "Chernarus", 15360, 4),
    "livonia": ("enoch", "Livonia", 12800, 4),
    "sakhal": ("sakhal", "Sakhal", 15360, 1),
    # Published files 03/04/05 are byte-identical to Enoch's. Exclude.
    "nasdara": ("nasdara", "Nasdara", 16384, 2),
}
CELL_SIZE, SUMMARY_SIZE, VEGETATION_SIZE = 2048, 256, 64
FRUIT_TRAJECTORIES = {"TrajectoryApple", "TrajectoryPear", "TrajectoryPlum", "TrajectoryFig"}
VEGETATION_PREFIXES = ("BetulaPendula", "FagusSylvatica", "PiceaAbies", "PinusSylvestris", "QuercusRobur", "SambucusBush", "CaninaBush")


def compact(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_verified(root: Path, rel: str, expected: dict) -> bytes:
    raw = (root / rel).read_bytes()
    if expected.get(rel) != blob_sha1(raw):
        raise ValueError(f"Git blob hash mismatch for {rel}")
    return raw


def region_xml_names(region_folder: str, last: int):
    base = f"dayzOffline.{region_folder}"
    return [f"{base}/mapclusterproto.xml", f"{base}/mapgroupcluster.xml", *[
        f"{base}/mapgroupcluster{i:02}.xml" for i in range(1, last + 1)
    ]]


def prototype(root):
    shapes = {e.attrib["name"]: e.attrib["shape"].replace("\\", "/")
              for e in root.iter("export") if "name" in e.attrib and "shape" in e.attrib}
    fruits = {e.attrib["name"] for e in root.iter("cluster") if "name" in e.attrib and any(
        de.get("name") in FRUIT_TRAJECTORIES for de in e.findall("de"))}
    return shapes, fruits


def classify(name: str, shape: str, fruit_names: set[str]) -> str | None:
    low = shape.lower()
    if name in fruit_names:
        return "fruit"
    if "/rail/" in low:
        return "rail"
    if "/roads/parts/" in low:
        return "path"
    # Some Sakhal CE records retain old Enoch or source-model identifiers.
    # Restrict aliases to documented, matching official names; not generic "road-like" guesses.
    if name.startswith("quarrysakhal_"):
        return "path"
    if re.search(r"/plants(?:_[^/]+)?/", low) or name.startswith(VEGETATION_PREFIXES):
        return "vegetation"
    return None


def straight_centerline(raw: bytes):
    """Only accept a documented editable MLOD first-resolution mesh whose projected
    cross-sections form a measured rectangle. No curve or bounding-box-only guesses.
    Source format: https://community.bistudio.com/wiki/P3D_File_Format_-_MLOD
    """
    if len(raw) < 104 or raw[:4] != b"MLOD" or raw[12:16] != b"P3DM":
        return None
    _, _, point_count, normal_count, face_count, _ = struct.unpack_from("<6I", raw, 16)
    if not (4 <= point_count <= 512 and normal_count >= 1 and 1 <= face_count <= 512):
        return None
    if len(raw) < 40 + point_count*16:
        return None
    points = [struct.unpack_from("<3fI", raw, 40 + i * 16)[:3] for i in range(point_count)]
    if not all(math.isfinite(v) for p in points for v in p):
        return None
    if max(p[1] for p in points)-min(p[1] for p in points) > .05:
        return None
    sections=collections.defaultdict(list)
    for x,y,z in points:
        sections[round(z,3)].append(x)
    zs=sorted(sections)
    if len(zs)<2 or not (4 <= zs[-1]-zs[0] <= 32):
        return None
    # Every actual z cross-section must prove matching outer width and centre.
    # Interior tessellation vertices are accepted; varying outer bounds (e.g. dirt3) are not.
    if any(len(section)<2 for section in sections.values()):
        return None
    mins=[min(sections[z]) for z in zs]; maxs=[max(sections[z]) for z in zs]
    if min(maxs[i]-mins[i] for i in range(len(zs)))<.5 or max(mins)-min(mins)>.04 or max(maxs)-min(maxs)>.04:
        return None
    return (((mins[0]+maxs[0])/2,zs[0]),((mins[-1]+maxs[-1])/2,zs[-1]))


def model_geometry(repo: Path | None, region_dir: str, shape: str, name: str, cache: dict):
    # Only three documented straight-part model names. Source paths and actual model meshes must match.
    basename = shape.rsplit("/", 1)[-1]
    if not re.search(r"_(6|12|25)\.p3d$", basename, re.IGNORECASE):
        return None
    if repo is None:
        return None
    path = f"Road Parts/{region_dir}/{basename}"
    if path in cache:
        return cache[path]
    try:
        # git show reads only the explicitly licensed source repository, not a local game installation.
        raw = subprocess.check_output(["git", "-C", str(repo), "show", f"{MISC_REVISION}:{path}"],
                                      stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        cache[path] = None
        return None
    line = straight_centerline(raw)
    result = (line, {"path": path, "sha256": hashlib.sha256(raw).hexdigest(),
                     "localEndpoints": line}) if line else None
    cache[path] = result
    return result


def transform_segment(local, x, z, angle):
    # CE a = 90 - yaw (confirmed with 11,679 rpy/a tuples from official Chernarus data).
    # Yaw zero faces north; local z forward -> (cos a, sin a), local x right -> (sin a, -cos a).
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return [[round(x + lx*s + lz*c, 2), round(z - lx*c + lz*s, 2)] for lx,lz in local]


def grid_lower(value, size, step):
    return min(math.floor(value / step), math.ceil(size / step) - 1) * step


def process_region(region, args, expected, prototypes, model_cache):
    folder, misc_dir, size, last = REGIONS[region]
    shape_map, fruit_names = prototypes[region]
    # Make exact aliases available across officially published regional prototype files, never guessed classes.
    fallback_candidates = collections.defaultdict(set)
    for shapes, _ in prototypes.values():
        for key, shape in shapes.items():
            fallback_candidates[key].add(shape.lower())
    fallback_shapes = {key: next(iter(values)) for key, values in fallback_candidates.items() if len(values) == 1}
    ambiguous = {key for key, values in fallback_candidates.items() if len(values) > 1}
    summary = collections.defaultdict(collections.Counter)
    detail_points = collections.defaultdict(list)
    detail_vegetation = collections.defaultdict(collections.Counter)
    seen, counts, excluded, model_sources = set(), collections.Counter(), collections.Counter(), {}
    raw_count = 0
    segment_count = 0
    segment_models = {}
    sources = region_xml_names(folder,last)
    for rel in sources[1:]:
        for e in ET.fromstring(read_verified(args.source_dir, rel, expected)).findall("group"):
            raw_count += 1
            name = e.get("name") or ""
            try:
                x,y,z = map(float, e.attrib["pos"].split())
                angle = float(e.attrib["a"])
            except (KeyError, ValueError):
                excluded["malformed"] += 1
                continue
            if not all(math.isfinite(v) for v in (x,y,z,angle)) or min(x,z) < 0 or max(x,z) > size:
                excluded["outOfBounds"] += 1
                continue
            unique = (name, x,y,z,angle)
            if unique in seen:
                excluded["duplicate"] += 1
                continue
            seen.add(unique)
            regional_shape = shape_map.get(name)
            if not regional_shape and name in ambiguous:
                excluded["ambiguousPrototype"] += 1
                continue
            shape = regional_shape or fallback_shapes.get(name,"")
            kind = classify(name,shape,fruit_names)
            if not kind:
                excluded["unclassified"] += 1
                continue
            counts[kind] += 1
            sx, sz = grid_lower(x,size,SUMMARY_SIZE), grid_lower(z,size,SUMMARY_SIZE)
            summary[sx,sz][kind] += 1
            cell_x, cell_z = grid_lower(x,size,CELL_SIZE)//CELL_SIZE, grid_lower(z,size,CELL_SIZE)//CELL_SIZE
            cell = (cell_x,cell_z)
            if kind == "vegetation":
                vx,vz = grid_lower(x,size,VEGETATION_SIZE), grid_lower(z,size,VEGETATION_SIZE)
                detail_vegetation[cell][vx,vz] += 1
                continue
            point = {"x": round(x,2), "z": round(z,2), "kind":kind, "name":name, "a":round(angle,3)}
            if kind == "path" and regional_shape:
                geom = model_geometry(args.misc_repo,misc_dir,regional_shape,name,model_cache)
                if geom:
                    line, model = geom
                    endpoints = transform_segment(line,x,z,angle)
                    if all(0<=coord<=size for p in endpoints for coord in p):
                        point["segment"] = endpoints
                        model_sources[model["path"]] = model
                        segment_models[name] = model['path']
                        segment_count += 1
            detail_points[cell].append(point)
    cells={}
    shards={}
    for cx,cz in sorted(set(detail_points)|set(detail_vegetation)):
        points = detail_points[cx,cz]
        vegetation = [{"x":x,"z":z,"count":n} for (x,z),n in sorted(detail_vegetation[cx,cz].items())]
        count = len(points)+sum(v["count"] for v in vegetation)
        key=f"{cx}:{cz}"
        cells[key]={"url":f"/maps/clusters/{region}/x{cx}/z{cz}.json","count":count}
        shards[key]={"revision":REVISION,"region":region,"cellX":cx,"cellZ":cz,"points":points,"vegetation":vegetation}
    summary_obj={"revision":REVISION,"region":region,"gridSize":SUMMARY_SIZE,"cells":[{"x":x,"z":z,**{kind:c[kind] for kind in KINDS}} for (x,z),c in sorted(summary.items())]}
    metadata={"worldSize":size,"cellSize":CELL_SIZE,"summaryUrl":f"/maps/clusters/{region}/summary.json","cells":cells,
              "counts":{k:counts[k] for k in KINDS},"rawCount":raw_count,"excluded":dict(excluded),"segmentCount":segment_count,
              "sourceFiles":[{"path":p,"gitBlobSha1":expected[p]} for p in sources]}
    if model_sources:
        metadata.update({"roadModelRevision":MISC_REVISION,"roadModels":[model_sources[p] for p in sorted(model_sources)],"segmentModels":segment_models})
    assert raw_count == sum(counts.values()) + sum(excluded.values())
    assert sum(c["count"] for c in cells.values()) == sum(counts.values())
    pack={"schema":SCHEMA,"revision":REVISION,"region":region,"metadata":metadata,"summary":summary_obj,"shards":shards}
    raw=compact(pack)
    out=args.output_dir/f"{region}.json.gz"
    out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    print(region, metadata["counts"], "total",sum(counts.values()),"excluded",dict(excluded),"segments",segment_count,
          "shards",len(shards),"packed bytes",out.stat().st_size)
    return hashlib.sha256(out.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir",type=Path,required=True,help="Directory containing pinned CE tree.json and official XMLs")
    parser.add_argument("--misc-repo",type=Path,help="Official ADPL-SA DayZ-Misc Git repository with pinned source revision")
    parser.add_argument("--output-dir",type=Path,default=Path("data/cluster-packs"))
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    tree=json.loads((args.source_dir/"tree.json").read_text())
    if tree.get("sha")!=REVISION:
        raise ValueError("CE tree revision mismatch")
    expected={e["path"]:e["sha"] for e in tree["tree"]}
    # Guard accidental copy of unrelated Livonia files into Nasdara (confirmed same Git blob).
    for i in (3,4,5):
        e=f"dayzOffline.enoch/mapgroupcluster{i:02}.xml"
        n=f"dayzOffline.nasdara/mapgroupcluster{i:02}.xml"
        assert expected[e]==expected[n], "Unexpected changed duplicate-source evidence"
    prototypes={}
    for region,(folder,_,_,last) in REGIONS.items():
        proto=region_xml_names(folder,last)[0]
        prototypes[region]=prototype(ET.fromstring(read_verified(args.source_dir,proto,expected)))
    if args.misc_repo:
        subprocess.run(["git","-C",str(args.misc_repo),"cat-file","-e",MISC_REVISION+"^{commit}"],check=True)
    model_cache={}
    pack_hashes={region:process_region(region,args,expected,prototypes,model_cache) for region in REGIONS}
    (args.output_dir/"index.json").write_bytes(compact({"schema":SCHEMA,"revision":REVISION,
      "license":"ADPL-SA","source":["https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/"+REVISION,
      "https://github.com/BohemiaInteractive/DayZ-Misc/tree/"+MISC_REVISION],"packSha256":pack_hashes})+b"\n")


if __name__=="__main__":
    main()
