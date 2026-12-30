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


def signed_area(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))/2


def edges_cross(a,b,c,d):
    """Treat touching or overlapping non-shared edges as invalid too."""
    def orientation(p,q,r):
        return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    def within(p,q,r):
        return all(min(p[i],q[i])-1e-8 <= r[i] <= max(p[i],q[i])+1e-8 for i in (0,1))
    v=(orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b))
    if v[0]*v[1] < -1e-16 and v[2]*v[3] < -1e-16:
        return True
    return any(abs(o)<=1e-8 and within(p,q,r) for o,p,q,r in
               [(v[0],a,b,c),(v[1],a,b,d),(v[2],c,d,a),(v[3],c,d,b)])


def curved_footprint(raw: bytes, min_vertices=6):
    """Recover exterior edges of a single, flat, editable MLOD first-resolution
    mesh. Face connectivity, simple exterior and planar topology must all agree.
    Keep actual boundary vertices; no interpolation, convex hull, or inferred joins.
    """
    if len(raw)<104 or raw[:4]!=b"MLOD" or raw[12:16]!=b"P3DM":
        return None
    _,_,point_count,normal_count,face_count,_ = struct.unpack_from("<6I",raw,16)
    if not (min_vertices<=point_count<=128 and 1<=normal_count<=1024 and 2<=face_count<=256):
        return None
    offset=40+point_count*16+normal_count*12
    if offset>len(raw):
        return None
    points=[struct.unpack_from("<3fI",raw,40+i*16)[:3] for i in range(point_count)]
    if not all(math.isfinite(v) for p in points for v in p):
        return None
    if max(p[1] for p in points)-min(p[1] for p in points)>.05:
        return None
    xy=[(x,z) for x,_,z in points]
    if len(set(xy))!=point_count or any(math.hypot(*p)>40 for p in xy):
        return None
    uses=collections.defaultdict(list)
    visited=set();areas=[]
    try:
        for i in range(face_count):
            count=struct.unpack_from("<I",raw,offset)[0]
            if count not in (3,4) or offset+72>len(raw):
                return None
            corners=[struct.unpack_from("<IIff",raw,offset+4+j*16) for j in range(count)]
            ids=[p[0] for p in corners]
            if len(set(ids))!=count or any(p[0]>=point_count or p[1]>=normal_count or
                    not all(math.isfinite(v) for v in p[2:]) for p in corners):
                return None
            offset+=72
            # P3DM texture and material are zero-terminated strings following flags.
            for _ in range(2):
                offset=raw.index(b"\0",offset,min(len(raw),offset+4096))+1
            visited.update(ids)
            area=signed_area([xy[k] for k in ids])
            if abs(area)<1e-6 or (areas and area*areas[0]<=0):
                return None
            areas.append(area)
            for u,v in zip(ids,ids[1:]+ids[:1]):
                uses[tuple(sorted((u,v)))].append((u,v))
        if raw[offset:offset+4]!=b"TAGG" or len(visited)!=point_count:
            return None
        # Confirm actual visual resolution LOD 0, not geometry/memory or
        # other specialised LOD. All accepted licensed samples have 0.0.
        offset+=4
        for _ in range(1024):
            if raw[offset] not in (0,1):
                return None
            offset+=1
            end=raw.index(b"\0",offset,min(len(raw),offset+4096))
            tag=raw[offset:end]
            length,=struct.unpack_from("<I",raw,end+1)
            offset=end+5+length
            if offset>len(raw):
                return None
            if tag==b"#EndOfFile#":
                if length!=0 or struct.unpack_from("<f",raw,offset)[0]!=0.0:
                    return None
                break
        else:
            return None
    except (ValueError,IndexError,struct.error):
        return None
    # Interior edges must occur twice, opposite direction. No edge may have
    # three incident faces; Euler characteristic 1 for a disk without holes.
    if point_count-len(uses)+face_count!=1 or any(len(v)>2 or
            (len(v)==2 and v[0]!=v[1][::-1]) for v in uses.values()):
        return None
    # No projected edges may cross or touch without sharing a real indexed vertex.
    all_edges=list(uses)
    for i,(a,b) in enumerate(all_edges):
        for c,d in all_edges[i+1:]:
            if len({a,b,c,d})==4 and edges_cross(xy[a],xy[b],xy[c],xy[d]):
                return None
    boundary=[v[0] for v in uses.values() if len(v)==1]
    successors=dict(boundary)
    if not (min_vertices<=len(boundary)<=64) or len(successors)!=len(boundary) or set(successors)!=set(successors.values()):
        return None
    start=min(successors);ring=[start]
    while successors[ring[-1]]!=start:
        nxt=successors[ring[-1]]
        if nxt in ring or len(ring)>=len(boundary):
            return None
        ring.append(nxt)
    if len(ring)!=len(boundary):
        return None
    result=[xy[i] for i in ring]
    if abs(signed_area(result)-sum(areas))>max(.0001,abs(sum(areas))*1e-6):
        return None
    return (result+[result[0]], {"vertexCount":point_count,"faceCount":face_count,
            "boundaryVertexCount":len(result),"areaM2":round(abs(sum(areas)),6),"resolution":0.0})


def straight_footprint(raw: bytes):
    """Collapse only collinear boundary midpoints of a topology-verified LOD0 rectangle.
    Every corner must be a measured exterior vertex; no bounding-box approximation.
    """
    proof=curved_footprint(raw,min_vertices=4)
    if not proof:
        return None
    ring,topology=proof
    xs=[x for x,z in ring]; zs=[z for x,z in ring]
    minx,maxx=min(xs),max(xs); minz,maxz=min(zs),max(zs)
    area=(maxx-minx)*(maxz-minz)
    if not (.5<=maxx-minx<=40 and 4<=maxz-minz<=32):
        return None
    if abs(abs(signed_area(ring[:-1]))-area)>max(.0001,area*1e-6):
        return None
    if not all(abs(x-minx)<1e-6 or abs(x-maxx)<1e-6 or abs(z-minz)<1e-6 or abs(z-maxz)<1e-6 for x,z in ring):
        return None
    corners=[(minx,minz),(maxx,minz),(maxx,maxz),(minx,maxz),(minx,minz)]
    if not all(any(math.dist(c,p)<1e-6 for p in ring) for c in corners):
        return None
    return corners, {**topology,"rectangleAreaM2":round(area,6),"widthM":round(maxx-minx,6)}


def model_geometry(repo: Path | None, region_dir: str, shape: str, name: str, cache: dict):
    # Accept only named straight samples and numbered bend models, with exact regional source path.
    basename = shape.rsplit("/", 1)[-1]
    straight = bool(re.search(r"_(6|12|25)\.p3d$", basename, re.IGNORECASE))
    curved = bool(re.search(r"_\d+ \d+\.p3d$", basename, re.IGNORECASE))
    if not (straight or curved):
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
    if straight:
        line = straight_centerline(raw)
        result = (line, {"path": path, "sha256": hashlib.sha256(raw).hexdigest(),
                         "localEndpoints": line}) if line else None
        if result:
            proof=straight_footprint(raw)
            if proof:
                ring,topology=proof
                result[1].update({"gitBlobSha1":blob_sha1(raw),"localStraightFootprint":ring,
                                  "straightTopology":topology})
    else:
        proof=curved_footprint(raw)
        result=None
        if proof:
            ring,topology=proof
            result=(ring, {"path":path,"sha256":hashlib.sha256(raw).hexdigest(),
                           "gitBlobSha1":blob_sha1(raw),"localFootprint":[ring],"topology":topology})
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
    straight_footprint_count = 0
    footprint_count = 0
    footprint_models = {}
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
                        if "localFootprint" in model:
                            # Round only final world coordinates; one closed independent ring.
                            if len(set(map(tuple,endpoints[:-1])))==len(endpoints)-1:
                                point["footprint"]=[endpoints]
                                footprint_models[name]=model["path"]
                                footprint_count+=1
                                model_sources[model["path"]]=model
                        else:
                            point["segment"] = endpoints
                            model_sources[model["path"]] = model
                            segment_models[name] = model['path']
                            segment_count += 1
                            if "localStraightFootprint" in model:
                                ring=transform_segment(model["localStraightFootprint"],x,z,angle)
                                if all(0<=coord<=size for p in ring for coord in p) and len(set(map(tuple,ring[:-1])))==4:
                                    point["straightFootprint"]=ring
                                    straight_footprint_count+=1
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
              "counts":{k:counts[k] for k in KINDS},"rawCount":raw_count,"excluded":dict(excluded),"segmentCount":segment_count,"footprintCount":footprint_count,"straightFootprintCount":straight_footprint_count,
              "sourceFiles":[{"path":p,"gitBlobSha1":expected[p]} for p in sources]}
    if model_sources:
        metadata.update({"roadModelRevision":MISC_REVISION,"roadModels":[model_sources[p] for p in sorted(model_sources)],"segmentModels":segment_models,"footprintModels":footprint_models})
    assert raw_count == sum(counts.values()) + sum(excluded.values())
    assert sum(c["count"] for c in cells.values()) == sum(counts.values())
    pack={"schema":SCHEMA,"revision":REVISION,"region":region,"metadata":metadata,"summary":summary_obj,"shards":shards}
    raw=compact(pack)
    out=args.output_dir/f"{region}.json.gz"
    out.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    print(region, metadata["counts"], "total",sum(counts.values()),"excluded",dict(excluded),"segments",segment_count,
          "footprints",footprint_count,"straightFootprints",straight_footprint_count,"shards",len(shards),"packed bytes",out.stat().st_size)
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
