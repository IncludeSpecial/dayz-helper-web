#!/usr/bin/env python3
"""Cell-exact Chernarus CE water mask polygons; no interpolated coastline.

Requires Python 3, numpy; curl for official pinned ADPL-SA sources.
Optional --source-dir containing water-sea.tga and water-fresh.tga.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}/CETool/ChernarusPlus/layers"
GRID=4096
WORLD=15360
CELL=WORLD/GRID
SOURCES={
    "sea":("water-sea.tga","4134e3829462e06b2e9e2bb73d428aaf02c71829",3912116),
    "fresh":("water-fresh.tga","ad0b0792ceaa82b9ed60a1e572126eb9cc6cb729",172676),
}
NOTICE="Exact boundaries of classified CE water mask cells (3.75 m), not surveyed shoreline, complete hydrology, or drinkability data."

def blob_sha1(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def decode_mask(raw, size=GRID):
    if len(raw)<18 or struct.unpack("<BBBHHBHHHHBB",raw[:18])!=(0,0,11,0,0,0,0,0,size,size,8,32):
        raise ValueError("Unexpected north-origin grayscale RLE TGA")
    out=bytearray();i=18
    while i<len(raw):
        code=raw[i]; i+=1; n=(code&127)+1
        if code&128:
            if i>=len(raw):raise ValueError("Truncated RLE")
            out.extend([raw[i]]*n); i+=1
        else:
            if i+n>len(raw):raise ValueError("Truncated literal RLE")
            out.extend(raw[i:i+n]); i+=n
        if len(out)>size*size:raise ValueError("Oversized RLE")
    if len(out)!=size*size or set(out)-{0,255}:
        raise ValueError("Expected complete binary mask")
    return np.frombuffer(bytes(out),dtype=np.uint8).reshape((size,size))==255

def directed_edges(mask):
    """Clockwise in raster XY (water on right); exterior edge if adjacent cell
    is outside or clear. Diagonal-contact cells are 4-connected components.
    """
    padded=np.pad(mask,1,constant_values=False)
    m=padded[1:-1,1:-1]
    result=defaultdict(set)
    for condition, start, end in [
        (m&~padded[:-2,1:-1],(0,0),(1,0)),  # north: east
        (m&~padded[1:-1,2:],(1,0),(1,1)),   # east: south
        (m&~padded[2:,1:-1],(1,1),(0,1)),   # south: west
        (m&~padded[1:-1,:-2],(0,1),(0,0)),  # west: north
    ]:
        ys,xs=np.where(condition)
        for y,x in zip(ys.tolist(),xs.tolist()):
            result[(x+start[0],y+start[1])].add((x+end[0],y+end[1]))
    return result

def area2(ring):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]))

def simplify_collinear(ring):
    vertices=ring[:-1]
    if len(vertices)<4:raise ValueError("Invalid raster ring")
    kept=[]
    for i,b in enumerate(vertices):
        a,c=vertices[i-1],vertices[(i+1)%len(vertices)]
        if (b[0]-a[0])*(c[1]-b[1])!=(b[1]-a[1])*(c[0]-b[0]):
            kept.append(b)
    if len(kept)<4:raise ValueError("Degenerate raster ring")
    return kept+[kept[0]]

def split_touching_ring(ring):
    """Split repeated-vertex (diagonal contact) walks into simple loops.
    Exact directed edges and signed area are preserved; no bridge is drawn.
    """
    seen={}
    for i,point in enumerate(ring[:-1]):
        if point in seen:
            j=seen[point]
            first=ring[j:i+1]
            second=ring[:j]+ring[i:]
            if len(first)<5 or len(second)<5:raise ValueError("Degenerate touching-water split")
            return split_touching_ring(first)+split_touching_ring(second)
        seen[point]=i
    return [ring]


def trace_rings(mask):
    edges=directed_edges(mask)
    count=sum(map(len,edges.values()))
    dirs={(1,0):0,(0,1):1,(-1,0):2,(0,-1):3}
    rings=[]
    # Deterministic lexicographic initial vertex; each edge consumed once.
    for start in sorted(edges):
        while edges[start]:
            current=start
            next_point=min(edges[start])
            ring=[start]
            while True:
                edges[current].remove(next_point)
                ring.append(next_point)
                if next_point==start:break
                d=dirs[(next_point[0]-current[0],next_point[1]-current[1])]
                current=next_point
                if current not in edges or not edges[current]:raise ValueError("Open water boundary")
                # Right-most turn keeps diagonal-touching water cells separate.
                choices=sorted(edges[current],key=lambda p:
                    {1:0,0:1,3:2,2:3}[(dirs[(p[0]-current[0],p[1]-current[1])]-d)%4])
                next_point=choices[0]
                if len(ring)>count+1:raise ValueError("Unclosed water boundary")
            rings.extend(simplify_collinear(loop) for loop in split_touching_ring(ring))
    if any(edges.values()) or sum(area2(r) for r in rings)!=2*int(mask.sum()):
        raise ValueError("Water boundary area mismatch")
    return rings,count

def contains(ring,point):
    x,y=point;inside=False
    for a,b in zip(ring,ring[1:]):
        if (a[1]>y)!=(b[1]>y):
            cross=a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
            if x<cross:inside=not inside
    return inside

def hole_point(ring):
    # For oriented hole ring, geometric hole is left of first directed edge.
    a,b=ring[:2];dx,dy=b[0]-a[0],b[1]-a[1]
    scale=max(abs(dx),abs(dy))*4
    return ((a[0]+b[0])/2+dy/scale,(a[1]+b[1])/2-dx/scale)

def group_polygons(rings):
    polygons=[];holes=[]
    for r in rings:
        area=area2(r)
        if area>0:polygons.append([r])
        elif area<0:holes.append(r)
        else:raise ValueError("Zero-area water ring")
    extents=[(min(p[0] for p in r[0]),min(p[1] for p in r[0]),max(p[0] for p in r[0]),max(p[1] for p in r[0]),abs(area2(r[0]))) for r in polygons]
    for hole in holes:
        pt=hole_point(hole)
        owners=[i for i,(l,t,r,b,_) in enumerate(extents) if l<pt[0]<r and t<pt[1]<b and contains(polygons[i][0],pt)]
        if not owners:raise ValueError("Unowned water-mask hole")
        owner=min(owners,key=lambda i:extents[i][4])
        polygons[owner].append(hole)
    return polygons

def rasterize_polygons(polygons,size):
    """Exact cell-center rasterization. Independent signed scanline fill per
    polygon; no PIL inclusive-edge ambiguity. Verifies holes and union.
    """
    out=np.zeros((size,size),dtype=np.uint8)
    for poly in polygons:
        crossings=defaultdict(list)
        for ring in poly:
            for a,b in zip(ring,ring[1:]):
                if a[0]==b[0]:
                    lo,hi=sorted([a[1],b[1]])
                    for row in range(lo,hi):crossings[row].append(a[0])
                elif a[1]!=b[1]:raise ValueError("Non-grid water boundary")
        for row,xs in crossings.items():
            xs.sort()
            if len(xs)%2:raise ValueError("Odd mask scanline")
            for lo,hi in zip(xs[::2],xs[1::2]):
                if not 0<=lo<=hi<=size or np.any(out[row,lo:hi]):raise ValueError("Overlapping/outside mask polygons")
                out[row,lo:hi]=1
    return out.astype(bool)

def world_polygons(polys,cell=CELL,size=GRID):
    # Pixel Y down => game Z north up; reverse to conventional GeoJSON
    # exterior CCW / holes CW in world X/Z. Same exact cell boundaries.
    return [[[[x*cell,(size-y)*cell] for x,y in reversed(ring)] for ring in poly] for poly in polys]

def load_source(folder,filename,expected):
    p=folder/filename
    if not p.exists():
        subprocess.run(["curl","-fLSs","--retry","2","-o",str(p),f"{SOURCE}/{filename}"],check=True)
    raw=p.read_bytes()
    if blob_sha1(raw)!=expected:raise ValueError(f"Unverified source {filename}")
    return raw

def build(source_dir,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    features=[];meta={}
    for kind,(filename,sha,cells) in SOURCES.items():
        raw=load_source(source_dir,filename,sha)
        mask=decode_mask(raw)
        if int(mask.sum())!=cells:raise ValueError("Unexpected mask cell count")
        rings,edge_count=trace_rings(mask)
        polygons=group_polygons(rings)
        reconstructed=rasterize_polygons(polygons,GRID)
        if not np.array_equal(reconstructed,mask):raise ValueError("Water polygons do not reconstruct original cells")
        features.append({"type":"Feature","properties":{"kind":kind,"resolutionM":CELL,"cellCount":cells},
                         "geometry":{"type":"MultiPolygon","coordinates":world_polygons(polygons)}})
        meta[kind]={"sourcePath":f"CETool/ChernarusPlus/layers/{filename}","gitBlobSha1":sha,
                    "sourceSha256":hashlib.sha256(raw).hexdigest(),"maskCells":cells,
                    "polygons":len(polygons),"holes":sum(len(p)-1 for p in polygons),
                    "boundaryEdges":edge_count,"vertices":sum(len(r)-1 for p in polygons for r in p),
                    "reconstructedMaskSha256":hashlib.sha256(np.where(reconstructed,255,0).astype(np.uint8).tobytes()).hexdigest()}
    data={"type":"FeatureCollection","metadata":{"schema":"dayz-ce-water-cells-v1","region":"chernarus","revision":REV,
            "license":"ADPL-SA","gridSize":GRID,"worldSize":WORLD,"cellSizeM":CELL,"notice":NOTICE,"layers":meta},
          "features":features}
    out.write_text(json.dumps(data,separators=(",",":"),allow_nan=False)+"\n")
    print(meta,"bytes",out.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data/natural/chernarus-water-cells.geojson")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        build(args.source_dir or Path(tmp),args.output)
