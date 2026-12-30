#!/usr/bin/env python3
"""Model-origin-aware approximate historical building rectangles; no surveyed footprint.
Only use exact class names and current CE loot point validation. Licensed sources
are pinned DayZ-Samples (historical 2019 TML) and DayZ-Central-Economy (current CE).
Coordinates in local game metres [x,z], NOT longitude/latitude.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

CE_REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SAMPLES_REV = "da5e5437c9502620d9853fb6eed14701135ab2ea"
CE_URL = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{CE_REV}"
TML_URL = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Samples/{SAMPLES_REV}/Test_Terrain/source/TemplateLibs"
REGIONS = {"chernarus": ("chernarusplus",15360), "livonia": ("enoch",12800),
           "sakhal": ("sakhal",15360), "nasdara": ("nasdara",16384)}
LIBRARIES = ("residential", "industrial", "military")
# Restrict to buildings, not pumps, tiny sheds, props or arbitrary shape classes.
BUILDING_PREFIXES = ("land_house_", "land_barn_", "land_lighthouse", "land_mil_", "land_boathouse", "land_airfield_hangar_")
LICENSE = "ADPL-SA"
LIMITATION = "Historical 2019 model bounds with compatible modern CE loot points; approximate rectangles, not current surveyed footprints. Incomplete CE subset."

def fetch(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run(["curl","-fLSs","--retry","2","-o",str(path),url], check=True)
        except Exception:
            path.unlink(missing_ok=True)
            raise
    return path

def vec(text):
    p = tuple(map(float, text.split()))
    if len(p)!=3 or not all(math.isfinite(v) for v in p):
        raise ValueError(f"Invalid coordinate {text}")
    return p

def read_bounds(root):
    bounds={}
    for library in LIBRARIES:
        f=fetch(root/f"{library}.tml",f"{TML_URL}/{library}.tml")
        for t in ET.parse(f).findall("Template"):
            name="land_"+t.findtext("Name","").lower()
            model=t.findtext("File","").replace("\\","/").lower()
            # Exact model stem as well as template name; no aliases or variants.
            if not name.startswith(BUILDING_PREFIXES) or model.split("/")[-1]!=name[5:]+".p3d":
                continue
            lo,hi=(tuple(float(t.find(n).get(c)) for c in "XYZ") for n in ("BoundingMin","BoundingMax"))
            if not all(math.isfinite(v) for v in lo+hi) or not all(-500<x<y<500 for x,y in zip(lo,hi)):
                continue
            date=t.findtext("Date","")
            if "/19 " not in date:
                continue
            if name in bounds:
                raise ValueError(f"Ambiguous source class {name}")
            bounds[name]=(lo,hi,date,library)
    return bounds

def validate_bounds(lo, hi, points):
    """Check all *centres* (not ranges) of >=6 unique actual modern loot points.
    Require horizontal cloud breadth >=30% and <=100% on both local axes and
    <=25 cm external point offset. Reject severe source-origin Y discrepancy:
    <=1.25m or quarter-height outside. This is only a plausibility check.
    """
    points=set(points)
    if len(points)<6:
        return None
    dim=[hi[i]-lo[i] for i in range(3)]
    overflow=[max(max(lo[i]-p[i],p[i]-hi[i],0) for p in points) for i in range(3)]
    span=[(max(p[i] for p in points)-min(p[i] for p in points))/dim[i] for i in range(3)]
    if not all(0.30<=span[i]<=1 and overflow[i]<=0.25 for i in (0,2)):
        return None
    if overflow[1]>min(1.25,dim[1]/4):
        return None
    return {"lootPointCount":len(points),"horizontalSpan":[round(span[i],3) for i in (0,2)],
            "horizontalOverflowM":[round(overflow[i],3) for i in (0,2)],
            "verticalOverflowM":round(overflow[1],3)}

def ring_for(lo,hi,x,z,a):
    # CE 'a' = 90-rpy[2]; game local z forward, local x right.
    # Preserve the non-centred local origin and the handedness of the axes.
    c,s=math.cos(math.radians(a)), math.sin(math.radians(a))
    ring=[[round(x+lx*s+lz*c,2),round(z-lx*c+lz*s,2)]
          for lx,lz in [(lo[0],lo[2]),(hi[0],lo[2]),(hi[0],hi[2]),(lo[0],hi[2])]]
    return ring+[ring[0]]

def build(root, out):
    bounds=read_bounds(root)
    out.mkdir(parents=True,exist_ok=True)
    metadata={"license":LICENSE,"source":{"centralEconomyRevision":CE_REV,"samplesRevision":SAMPLES_REV,
              "templates":"Test_Terrain/source/TemplateLibs/{residential,industrial,military}.tml",
              "prototypes":"dayzOffline.*/mapgroupproto.xml","placements":"dayzOffline.*/mapgrouppos.xml"},
              "coordinateSystem":"DayZ game metres [x,z], z increases north (not WGS84)",
              "limitation":LIMITATION,"regions":{}}
    for region,(world,size) in REGIONS.items():
        def xml(name):
            return ET.parse(fetch(root/world/name,f"{CE_URL}/dayzOffline.{world}/{name}"))
        accepted={}
        for group in xml("mapgroupproto.xml").findall("group"):
            name=group.get("name","").lower()
            if name not in bounds:
                continue
            lo,hi,date,library=bounds[name]
            validation=validate_bounds(lo,hi,[vec(p.get("pos","")) for p in group.findall(".//point")])
            if validation is not None:
                accepted[name]={"sourceDate":date,"sourceLibrary":library,"localBoundsMin":lo,"localBoundsMax":hi,**validation}
        features=[];counts=Counter();seen=set()
        for group in xml("mapgrouppos.xml").findall("group"):
            name=group.get("name","")
            if name.lower() not in accepted:
                continue
            x,_,z=vec(group.get("pos",""))
            roll,pitch,yaw=vec(group.get("rpy",""))
            # Skip tilted placements; 2D horizontal projection would otherwise
            # require actual model geometry (which is unavailable).
            if max(abs(roll),abs(pitch))>1.0:
                continue
            a=90-yaw
            if group.get("a") is not None and abs((float(group.get("a"))-a+180)%360-180)>.01:
                raise ValueError(f"Inconsistent CE angle {group.attrib}")
            lo,hi,date,_=bounds[name.lower()]
            ring=ring_for(lo,hi,x,z,a)
            if not all(0<=px<=size and 0<=pz<=size for px,pz in ring):
                continue
            key=(name,tuple(map(tuple,ring)))
            if key in seen:
                continue
            seen.add(key)
            features.append({"type":"Feature","geometry":{"type":"Polygon","coordinates":[ring]},
                             "properties":{"className":name,"sourceDate":date,"approximate":True}})
            counts[name]+=1
        package={"type":"FeatureCollection","metadata":{k:v for k,v in metadata.items() if k!="regions"},
                 "features":features}
        path=out/f"{region}.geojson"
        path.write_text(json.dumps(package,separators=(",",":"))+"\n",encoding="utf-8")
        metadata["regions"][region]={"url":f"/maps/data/building-bounds/{path.name}",
            "count":len(features),"counts":dict(sorted(counts.items())),
            "validatedClasses":{name:accepted[name] for name in sorted(accepted)}}
        print(region,len(features),path.stat().st_size,dict(sorted(counts.items())))
    (out/"manifest.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data/building-bounds")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        build(args.source_dir or Path(tmp),args.output)
