#!/usr/bin/env python3
"""Build a narrow CE configuration cross-reference; never claim live loot.

Point tiers are sampled from official binary CETool masks at the recorded
X/Z coordinate. Group/container flags are direct XML transcriptions, not
inferred building geometry or simulations of the actual spawning engine.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from PIL import Image

REV="7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE=f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}"
REGIONS={"chernarus":("chernarusplus","ChernarusPlus",15360),"livonia":("enoch","Enoch",12800),"sakhal":("sakhal","Sakhal",15360),"nasdara":("nasdara","Nasdara",16384)}
TIERS=["Tier1","Tier2","Tier3","Tier4","Unique"]

def fetch(root,world,filename,url):
    p=root/world/filename
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["curl","-fLSs","--retry","2","-o",str(p),url],check=True)
    return p

def mask(path):
    b=path.read_bytes()
    if struct.unpack("<BBBHHBHHHHBB",b[:18])!=(0,0,11,0,0,0,0,0,4096,4096,8,32):raise ValueError(f"Unexpected TGA {path}")
    out=bytearray();p=18
    while len(out)<4096**2:
        code=b[p];p+=1;n=(code&127)+1
        if code&128:out.extend([b[p]]*n);p+=1
        else:out.extend(b[p:p+n]);p+=n
    if len(out)!=4096**2 or p!=len(b):raise ValueError(f"Bad RLE {path}")
    im=Image.frombytes("L",(4096,4096),bytes(out))
    if sum(im.histogram()[1:255]):raise ValueError(f"Nonbinary mask {path}")
    return im

def values(n,tag):return list(dict.fromkeys(t.get("name") for t in n.findall(tag) if t.get("name")))

def build(root,out):
    for region,(world,ce,size) in REGIONS.items():
        proto=ET.parse(fetch(root,world,"mapgroupproto.xml",f"{SOURCE}/dayzOffline.{world}/mapgroupproto.xml"))
        masks=[mask(fetch(root,world,t+".tga",f"{SOURCE}/CETool/{ce}/layers/valueFlg_{t}.tga")).load() for t in TIERS]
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
        for p in points:
            if p["label"] not in rules:point_tiers.append(0);continue
            x=max(0,min(4095,int(p["x"]/size*4096)))
            y=max(0,min(4095,int((1-p["z"]/size)*4096)))
            bits=sum((1<<i) for i,m in enumerate(masks) if m[x,y])
            point_tiers.append(bits)
        data={"revision":REV,"pointCount":len(points),"pointDataSha256":hashlib.sha256(source).hexdigest(),
              "tierKeys":TIERS,"pointTiers":point_tiers,"classes":rules}
        dest=out/(region+"-compatibility.json")
        dest.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        print(region,len(rules),sum(bool(b) for b in point_tiers),dest.stat().st_size)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:build(args.source_dir or Path(tmp),args.output)
