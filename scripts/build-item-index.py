#!/usr/bin/env python3
"""Build a searchable index of vanilla CE item configuration (not live loot).

Source: Bohemia Interactive DayZ-Central-Economy, ADPL-SA.
The candidateCategories field maps configured usage flags to existing
broad CE map filter IDs; it is NOT a building-level eligibility calculation.
"""
import argparse
import json
from pathlib import Path
import tempfile
import subprocess
import xml.etree.ElementTree as ET

REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}"
REGIONS = {"chernarus":"chernarusplus","livonia":"enoch","sakhal":"sakhal","nasdara":"nasdara"}
USAGE = {"Medic":"medic","Police":"police","Military":"military","MilitaryEast":"military","MilitaryWest":"military","Firefighter":"firefighter","Hunting":"hunting","Industrial":"industrial","Farm":"farm","Town":"town","Village":"village","Coast":"coast","Office":"office","School":"school","Prison":"prison","Historical":"historical","Underground":"underground","Lunapark":"special","Special":"special","ContaminatedArea":"special"}

def fetch(root,world,file):
    p=root/world/file
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(["curl","-fLSs","--retry","2","-o",str(p),f"{SOURCE}/dayzOffline.{world}/{file}"],check=True)
    return ET.parse(p)

def expand(t,tag,user_groups):
    vals=[]
    for f in t.findall(tag):
        if f.get("name"):
            vals.append(f.get("name"))
        elif f.get("user"):
            key=f.get("user")
            if key not in user_groups:
                raise ValueError(f"Unknown {tag} user group {key} for {t.get('name')}")
            vals.extend(user_groups[key])
    return list(dict.fromkeys(vals))

def build(root,out):
    out.mkdir(parents=True,exist_ok=True)
    for region,world in REGIONS.items():
        types=fetch(root,world,"db/types.xml")
        limits=fetch(root,world,"cfglimitsdefinitionuser.xml")
        ug={n.get("name"):[v.get("name") for v in n.findall("usage") if v.get("name")] for n in limits.findall("./usageflags/user")}
        vg={n.get("name"):[v.get("name") for v in n.findall("value") if v.get("name")] for n in limits.findall("./valueflags/user")}
        available={x["id"] for x in json.loads((out/(region+".json")).read_text())["categories"]}
        seen=set();items=[]
        for t in types.findall("type"):
            name=t.get("name")
            if not name or name in seen:
                raise ValueError(f"Missing/duplicate item class: {world} {name}")
            seen.add(name)
            nominal=int(t.findtext("nominal","0")); minimum=int(t.findtext("min","0"))
            usages=expand(t,"usage",ug)
            values=expand(t,"value",vg)
            tags=expand(t,"tag",{})
            category=next((x.get("name") for x in t.findall("category") if x.get("name")),None)
            p={"id":name,"usages":usages,"values":values,"nominal":nominal,"min":minimum,"tags":tags,
               "candidateCategories":list(dict.fromkeys(USAGE[u] for u in usages if u in USAGE and USAGE[u] in available)) if nominal>0 else []}
            if category:p["category"]=category
            items.append(p)
        dest=out/(region+"-items.json")
        dest.write_text(json.dumps({"revision":REV,"items":items},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        print(region,len(items),dest.stat().st_size)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        build(args.source_dir or Path(tmp),args.output)
