#!/usr/bin/env python3
"""Generate transparent environmental overlays from licensed binary CE masks.

No claim of drinkability, current weather, ice safety, or completeness.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from PIL import Image

REV="7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE=f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}/CETool"
REGIONS={
    "chernarus":("ChernarusPlus", [("fresh-water","water-fresh","Внутренние воды (CE)","#58c7ec"),("sea","water-sea","Море (CE)","#557cc8")]),
    "livonia":("Enoch", [("water","enoch_water","Водоёмы и река (CE)","#58c7ec")]),
    "sakhal":("Sakhal", [("snow","tex_sakhal_snow","Снежная маска (CE)","#d6f1ff")]),
    "nasdara":("Nasdara", [("fresh-water","water-fresh","Водная маска (CE)","#58c7ec")]),
}
def decode(path):
    b=path.read_bytes()
    if struct.unpack("<BBBHHBHHHHBB",b[:18])!=(0,0,11,0,0,0,0,0,4096,4096,8,32):raise ValueError(f"Unexpected TGA {path}")
    out=bytearray();p=18
    while len(out)<4096**2:
        code=b[p];p+=1;n=(code&127)+1
        if code&128:out.extend([b[p]]*n);p+=1
        else:out.extend(b[p:p+n]);p+=n
    if len(out)!=4096**2 or p!=len(b):raise ValueError(f"Bad RLE {path}")
    im=Image.frombytes("L",(4096,4096),bytes(out))
    if sum(im.histogram()[1:255]) or not im.getbbox():raise ValueError(f"Nonbinary or empty mask {path}")
    return im

def build(source_root,out):
    dst=out/"natural";dst.mkdir(parents=True,exist_ok=True)
    data={"revision":REV,"regions":{}}
    for region,(world,layers) in REGIONS.items():
        data["regions"][region]=[]
        for key,source,label,color in layers:
            p=source_root/world/(source+".tga")
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True)
                subprocess.run(["curl","-fLSs","--retry","2","-o",str(p),f"{SOURCE}/{world}/layers/{source}.tga"],check=True)
            mask=decode(p)
            rgba=Image.new("RGBA",mask.size,color+"ff");rgba.putalpha(mask)
            output=dst/f"{region}-{key}.webp"
            rgba.save(output,lossless=True,method=6)
            data["regions"][region].append({"id":key,"label":label,"url":f"/maps/data/natural/{output.name}","color":color})
            print(region,key,output.stat().st_size)
    (out/"natural.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-dir",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:build(args.source_dir or Path(tmp),args.output)
