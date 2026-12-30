#!/usr/bin/env python3
"""Build a narrow CE configuration cross-reference; never claim live loot.

Point usage/tier flags are sampled from official areaflags.map at the
recorded X/Z coordinate. Group/container flags are direct XML transcriptions,
not inferred geometry or a simulation of the actual spawning engine.

Format cross-checked against the MIT/Apache-2.0 BrokeAsh/dayz-map-overlay
loot.rs decoder and WoozyMasta/dzce areaflags package docs; this Python
implementation verifies the bit-depth marker offsets on the official files.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from ce_area_flags import AreaFlags, TIERS

REV="7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE=f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}"
REGIONS={"chernarus":("chernarusplus","ChernarusPlus",15360),"livonia":("enoch","Enoch",12800),"sakhal":("sakhal","Sakhal",15360),"nasdara":("nasdara","Nasdara",16384)}

def fetch(root,world,filename,url):
    p=root/world/filename
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["curl","-fLSs","--retry","2","-o",str(p),url],check=True)
    return p

def values(n,tag):return list(dict.fromkeys(t.get("name") for t in n.findall(tag) if t.get("name")))

def build(root,out):
    for region,(world,ce,size) in REGIONS.items():
        proto=ET.parse(fetch(root,world,"mapgroupproto.xml",f"{SOURCE}/dayzOffline.{world}/mapgroupproto.xml"))
        flags_path=fetch(root,world,"areaflags.map",f"{SOURCE}/dayzOffline.{world}/areaflags.map")
        limits=ET.parse(fetch(root,world,"cfglimitsdefinition.xml",f"{SOURCE}/dayzOffline.{world}/cfglimitsdefinition.xml"))
        usage_keys=[u.get("name") for u in limits.findall("usageflags/usage")]
        source_tiers=[v.get("name") for v in limits.findall("valueflags/value")]
        if not usage_keys or not source_tiers or len(set(usage_keys))!=len(usage_keys) or len(set(source_tiers))!=len(source_tiers):
            raise ValueError(f"Invalid flag definitions: {world}")
        source=(out/(region+".json")).read_bytes()
        points=json.loads(source)["points"]
        used={p["label"] for p in points}
        rules={}
        for g in proto.findall("group"):
            n=g.get("name")
            if n not in used:continue
            containers=[]
            for c in g.findall("container"):
                if not c.findall("point"):continue
                containers.append({"categories":values(c,"category"),"tags":values(c,"tag"),"usages":values(c,"usage"),"values":values(c,"value"),"slots":len(c.findall("point"))})
            if containers:rules[n]={"usages":values(g,"usage"),"values":values(g,"value"),"containers":containers}
        point_tiers=[]
        point_area_usages=[]
        zones=[p for p in points if p["category"]=="contamination" and p.get("radius",0)>0]
        contaminated_bit=(1<<usage_keys.index("ContaminatedArea")) if "ContaminatedArea" in usage_keys else 0
        with AreaFlags(flags_path,size,usage_keys,source_tiers) as flags:
            for p in points:
                if p["label"] not in rules:
                    point_tiers.append(0);point_area_usages.append(0);continue
                usage,tier=flags.at(p["x"],p["z"])
                if contaminated_bit and any(math.hypot(p["x"]-a["x"],p["z"]-a["z"])<=a["radius"] for a in zones):
                    usage|=contaminated_bit
                point_tiers.append(tier)
                point_area_usages.append(usage)
        with flags_path.open("rb") as file:
            area_sha=hashlib.file_digest(file,"sha256").hexdigest()
        data={"revision":REV,"pointCount":len(points),"pointDataSha256":hashlib.sha256(source).hexdigest(),
              "areaFlagsSha256":area_sha,"tierKeys":TIERS,"pointTiers":point_tiers,
              "areaUsageKeys":usage_keys,"pointAreaUsages":point_area_usages,"classes":rules}
        dest=out/(region+"-compatibility.json")
        dest.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        print(region,len(rules),sum(bool(b) for b in point_tiers),sum(bool(b) for b in point_area_usages),dest.stat().st_size)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:build(args.source_dir or Path(tmp),args.output)
