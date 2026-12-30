#!/usr/bin/env python3
"""Build a licensed subset of developer references and externally labelled trigger centers."""
import argparse, hashlib, json, math, re, urllib.request
from pathlib import Path

SCRIPT_REV = "806f1085c4f350b96ea2adfb314d16738f634659"
CE_REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SCRIPT = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Script-Diff/{SCRIPT_REV}/scripts/profile_fixed.cfg"
CE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{CE_REV}"
REGIONS = {"chernarus": ("chernarusplus",15360), "livonia": ("enoch",12800), "sakhal":("sakhal",15360), "nasdara":("nasdara",16384)}
HASHES = {
"profile_fixed.cfg":"74588ce6f95c2573d49ddeb504bcf29875ece4f4a0ff5576554272a64d96ab84",
"chernarusplus.json":"a19f03ff58577894b5c5947825a8fa74239a94fb87a6d9f7e4eacbe4906c8ea6",
"enoch.json":"29fa6fd2d084aabddee92707825a008123705836166cdc7047823e85472c973f",
"nasdara.json":"67ebe7033e389fb048f0138f030bf04ecf702946e1158338e8751cf77e2f0da9",
"sakhal.json":"442d95f5a7bdebe0c5cceaa992bb60555a90171d01eacbbe1fe7e06344695280"}
EXCLUDED = {"enoch":{"Village1","Village2","SummerCamp1","SummerCamp2","SummerCamp3"}, "sakhal":{"Testing Island","Cute-Island"}}
def read_source(name,url,directory):
    raw = (directory/name).read_bytes() if directory else urllib.request.urlopen(url,timeout=30).read()
    if hashlib.sha256(raw).hexdigest()!=HASHES[name]:
        raise ValueError(f"Unexpected source SHA256: {name}")
    return raw.decode("utf-8-sig")

def point(label,coordinates,size,ident):
    if len(coordinates)!=3 or any(type(n) not in (int,float) or not math.isfinite(n) for n in coordinates):
        raise ValueError(f"Invalid coordinate triple: {ident}")
    x,y,z=coordinates
    if not (0<=x<=size and 0<=z<=size):
        raise ValueError(f"Outside world: {ident}")
    return dict(id=ident,label=label,x=x,y=y,z=z)

def references(raw,world,size):
    line=re.search(r"^console_positions_"+re.escape(world)+r"=(.*)$",raw,re.M)
    if not line: return []
    entries=re.findall(r'\{name="([^"]+)",pos="([^"]+)"\}',line.group(1))
    if line.group(1).count('name="')!=len(entries):
        raise ValueError(f"Unexpected reference syntax: {world}")
    result=[]
    for i,(name,coords) in enumerate(entries):
        if name in EXCLUDED.get(world,set()): continue
        result.append(point(name,[float(x) for x in coords.split()],size,f"reference-{i+1}"))
    return result

def selected_trigger(world,label):
    if world=="sakhal":
        return bool(re.fullmatch(r"warheadstorage-(?:big-entrance[12]-out|facility-entrance-outside)",label))
    if world=="nasdara":
        return bool(re.fullmatch(r"(?:HWTunnel_(?:East|West|NorthWest|SouthWest)Entrance_(?:Tunnel_)?Outter(?:_?\d+)?|bunker_(?:basement|shelter)_outter_\d{4})",label))
    return False

def underground(raw,world,size):
    result=[]
    seen=set()
    for i,trigger in enumerate(json.loads(raw)["Triggers"]):
        label=trigger.get("Comment","")
        if not isinstance(label,str) or not selected_trigger(world,label): continue
        p=point(label,trigger["Position"],size,f"underground-{i+1}")
        key=(p["x"],p["y"],p["z"])
        if key in seen: continue
        seen.add(key); result.append(p)
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-dir",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/references")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    raw=read_source("profile_fixed.cfg",SCRIPT,args.source_dir)
    manifest={"schema":1,"regions":{},"sources":{
        "reference":{"revision":SCRIPT_REV,"license":"DPL","url":f"https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/{SCRIPT_REV}/scripts/profile_fixed.cfg","licenseUrl":"https://www.bohemia.net/community/licenses/dayz-public-license-dpl","description":"Developer console reference positions; not city centres or complete names."},
        "underground":{"revision":CE_REV,"license":"ADPL-SA","url":f"https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/{CE_REV}","licenseUrl":"https://www.bohemia.net/community/licenses/arma-and-dayz-public-license-share-alike-adpl-sa","description":"Selected externally labelled underground trigger centers; not actual entrances, routes, or access guarantees."}}}
    def write(name,data):
        (args.output/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    for region,(world,size) in REGIONS.items():
        data=read_source(world+".json",f"{CE}/dayzOffline.{world}/cfgundergroundtriggers.json",args.source_dir)
        manifest["regions"][region]={}
        for kind,points in [("reference",references(raw,world,size)),("underground",underground(data,world,size))]:
            filename=f"{region}-{kind}.json"
            write(filename,{"schema":1,"region":region,"kind":kind,"points":points})
            manifest["regions"][region][kind]=f"/maps/references/{filename}"
            print(region,kind,len(points))
    write("manifest.json",manifest)
if __name__=="__main__": main()
