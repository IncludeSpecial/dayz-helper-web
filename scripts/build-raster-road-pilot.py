#!/usr/bin/env python3
"""Research-only conservative pixel-chain pilot from the official CE satellite PNG.

Not a complete road network, measured centreline, route planner or HD upgrade.
Guide vertices were manually read from the pinned native pixel crop, not another
map. Each accepted pixel must independently pass a visible contrast test.
No connection across rejected pixels or guessed occlusions. Data is an explicitly optional local pilot layer, not a coverage claim.
Requires Python 3, numpy, Pillow; curl if no --source.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from PIL import Image,ImageDraw

REV="7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE=f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}/CETool/ChernarusPlus/map.png"
SOURCE_SHA="803d15eb0204c3d0db66fee8342a7d5e12e302139d429c2e72cefa31ca5ef067"
SOURCE_BLOB="2baabefadd19f3604dd4a02ee219e12df913222d"
CELL=7.5;WORLD=15360;PIXELS=2048
# Column estimates at selected rows of the unmistakable grey coastal band.
GUIDE=[(1050,1741),(1060,1744),(1070,1748),(1080,1753),(1090,1758),(1100,1762),
       (1110,1767),(1120,1772),(1130,1776),(1140,1779),(1150,1782),(1160,1785),
       (1170,1788),(1180,1792),(1185,1794),(1190,1795),(1200,1795),(1210,1795),
       (1220,1793),(1230,1792),(1240,1791),(1250,1789),(1260,1788),(1270,1787),
       (1280,1786),(1290,1785),(1299,1785)]
# Adjacent northward visually reviewed strip; kept independent, no inferred
# connection to the separately reviewed benchmark crop.
NORTH_GUIDE=[(800,1717),(810,1716),(820,1714),(830,1712),(840,1711),(850,1709),
             (860,1709),(870,1709),(880,1711),(890,1714),(900,1717),(910,1721),
             (920,1726),(930,1729),(940,1732),(950,1734),(960,1736),(970,1737),
             (980,1738),(990,1738),(1000,1739),(1010,1739),(1020,1740),(1030,1740),
             (1040,1741),(1049,1741)]
GUIDES=[("north",NORTH_GUIDE),("benchmark",GUIDE)]
CROP=(1600,800,1870,1300)
MIN_RUN=6

def read_source(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=SOURCE_BLOB:
        raise ValueError("Unverified official source")
    with Image.open(path) as im:
        if im.size!=(PIXELS,PIXELS) or im.mode!="RGB":raise ValueError("Unexpected native source pixels")
        return im.copy()

def score_image(a):
    # Gray road band is locally brighter/less saturated than adjacent terrain.
    return a.mean(axis=2)-.8*(a.max(axis=2)-a.min(axis=2))

def accepted(a,score,x,y):
    ctr=score[y,x]
    left=(score[y,x-3]+score[y,x-2])/2
    right=(score[y,x+2]+score[y,x+3])/2
    return (ctr>=52 and min(ctr-left,ctr-right)>=12 and a[y,x].mean()>=75
            and a[y,x].max()-a[y,x].min()<=38)

def trace(a,guide=GUIDE):
    scores=score_image(a)
    ys=np.arange(guide[0][0],guide[-1][0]+1)
    expected=np.interp(ys,*np.array(guide).T)
    spans=[];span=[]
    for y,x0 in zip(ys,expected):
        x=max(range(round(x0)-1,round(x0)+2),key=lambda col:scores[y,col]-.5*abs(col-x0))
        valid=accepted(a,scores,x,y)
        if not valid or (span and (y-span[-1][1]!=1 or abs(x-span[-1][0])>1)):
            if len(span)>=MIN_RUN:spans.append(span)
            span=[]
        if valid:span.append([x,int(y)])
    if len(span)>=MIN_RUN:spans.append(span)
    return spans

def world_point(pixel):
    x,y=pixel
    return [(x+.5)*CELL,WORLD-(y+.5)*CELL]

def generate(im):
    raw=np.asarray(im,dtype=float)
    chains=[(name,chain) for name,guide in GUIDES for chain in trace(raw,guide)]
    features=[]
    for i,(name,chain) in enumerate(chains,1):
        features.append({"type":"Feature","properties":{"id":f"pilot-{i}","kind":"raster-traced-visible-road-band","reviewedStrip":name,
             "sourcePixels":chain,"sourceResolutionM":CELL,"approximate":True},
             "geometry":{"type":"LineString","coordinates":[world_point(p) for p in chain]}})
    return {"type":"FeatureCollection","metadata":{"schema":"dayz-ce-raster-road-pilot-v1",
        "region":"chernarus","revision":REV,"license":"ADPL-SA","sourceUrl":SOURCE,
        "sourceGitBlobSha1":SOURCE_BLOB,"sourceSha256":SOURCE_SHA,"sourcePixels":PIXELS,"worldSize":WORLD,
        "sourceResolutionM":CELL,"cropPixelBounds":CROP,"guidesRowColumn":dict(GUIDES),
        "method":"Manually guided local native RGB-band threshold, no interpolation across rejected rows",
        "thresholds":{"grayScoreMin":52,"sideContrastMin":12,"meanRgbMin":75,"channelSpreadMax":38,"maxColumnStep":1,"minRun":MIN_RUN},
        "sourcePixelCount":sum(len(c) for _,c in chains),"spanCount":len(chains),
        "notice":"Research-only raster interpretation, no surveyed road centre, width, topology or current navigability. Native source 7.5 m/px. No guessed connections."},
        "features":features}

def proof_image(im,data,dst):
    crop=im.crop(CROP);scale=5
    base=crop.resize((crop.width*scale,crop.height*scale),Image.Resampling.NEAREST)
    overlay=base.copy();d=ImageDraw.Draw(overlay)
    for f in data["features"]:
        pts=[((x-CROP[0]+.5)*scale,(y-CROP[1]+.5)*scale) for x,y in f["properties"]["sourcePixels"]]
        d.line(pts,fill="#00d7ff",width=2)
    result=Image.new("RGB",(base.width*2,base.height))
    result.paste(base,(0,0));result.paste(overlay,(base.width,0));result.save(dst)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path)
    p.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data/natural/chernarus-raster-road-pilot.geojson")
    p.add_argument("--proof-image",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        source=args.source or Path(tmp)/"map.png"
        if not args.source:subprocess.run(["curl","-fLSs","--retry","2","-o",str(source),SOURCE],check=True)
        im=read_source(source);data=generate(im)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(data,separators=(",",":"),allow_nan=False)+"\n")
        if args.proof_image:proof_image(im,data,args.proof_image)
        print(data["metadata"]["spanCount"],"independent spans",data["metadata"]["sourcePixelCount"],"original pixel centres")
