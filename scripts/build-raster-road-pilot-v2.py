#!/usr/bin/env python3
"""Expand limited road-band pilot from verified native CE pixels, not XAM.

Preserves v1 asset and features for old service worker/app clients. New independent
row or column strips have manually visually reviewed guides and the same v1
contrast threshold. Split at every rejected pixel and any classified water cell
in the native pixel footprint. Not a complete or surveyed road network.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
spec=importlib.util.spec_from_file_location('raster_v1',HERE/'build-raster-road-pilot.py')
v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
NATURAL=ROOT/'public/maps/data/natural'
# (scan axis, manually read scan-coordinate/cross-coordinate guide, reviewed pixel box).
# Only unambiguously visible road bands selected. Reviewed independently at native
# crop scale with nearest-neighbour display; trace is accepted only at valid contrast.
STRIPS={
'east-far-north':('row',[(580,1788),(590,1782),(600,1776),(610,1771),(620,1766),(630,1762),(640,1758),(649,1754)],(1720,568,1820,660)),
'east-south':('row',[(1300,1785),(1310,1785),(1320,1784),(1330,1784),(1340,1784),(1350,1785),(1360,1786),(1370,1789),(1380,1792),(1390,1795),(1400,1799),(1410,1799),(1420,1800),(1430,1799),(1440,1799),(1450,1799),(1460,1797),(1470,1794),(1480,1790),(1490,1785),(1500,1779),(1510,1771)],(1730,1290,1830,1520)),
'southeast-curve':('column',[(1635,1579),(1640,1578),(1650,1577),(1660,1576),(1670,1574),(1680,1571),(1690,1567),(1700,1561),(1710,1555),(1720,1548),(1730,1542),(1740,1535),(1750,1529),(1760,1521),(1770,1511)],(1615,1490,1800,1594)),
'southwest-coast':('column',[(303,1764),(310,1769),(320,1771),(330,1774),(340,1777),(350,1778),(360,1779),(370,1779),(380,1777),(390,1775),(400,1772),(410,1767),(420,1760),(430,1755),(440,1748)],(290,1730,450,1795)),
'south-coast':('column',[(580,1710),(590,1716),(600,1720),(610,1723),(620,1724),(630,1728),(640,1734),(650,1740),(660,1747),(670,1755),(680,1763),(690,1766),(700,1768),(710,1770),(720,1772),(730,1772),(740,1770)],(565,1685,755,1800)),
'north-arterial-west':('column',[(500,300),(510,298),(520,298),(530,301),(540,301),(550,301),(560,305),(570,309),(580,306),(590,304),(600,308),(610,314),(620,318),(630,323),(640,328),(650,329),(660,332),(670,335),(680,339),(690,344),(700,353),(710,361),(720,363),(730,368)],(485,285,740,380)),
'north-arterial':('column',[(740,369),(750,368),(760,365),(770,361),(780,359),(790,358),(800,358),(810,357),(820,357),(830,355),(840,354),(850,353),(860,353),(870,352),(880,351),(890,356),(900,360),(910,363),(920,361),(930,358),(940,356),(950,353),(960,352),(970,354),(980,358),(990,363)],(725,335,1005,380)),
}
MASK_SHA={
'sea':'fda112cb3025b848aafcafb9e2d66164dd04cad9de146812ad8aaf58a5368577',
'fresh':'bfd7d35f8e54951a30276c1d2469ff80c9f727d064c9a52cace2c2b5f61cfa0f',
}

def verified_water_mask(natural=NATURAL):
    """Use shipped lossless 4096² alpha masks, verify reconstructed source SHA.

    Each 7.5m pixel covers exactly four 3.75m source water cells. Any classified
    one disqualifies a road point; refuse to guess even a plausible crossing.
    """
    meta=json.loads((natural/'chernarus-water-cells.geojson').read_text())['metadata']
    if meta['revision']!=v1.REV or meta['gridSize']!=4096 or meta['worldSize']!=v1.WORLD:
        raise ValueError('Wrong water-mask metadata')
    combined=np.zeros((4096,4096),dtype=bool)
    for kind,filename in [('sea','chernarus-sea.webp'),('fresh','chernarus-fresh-water.webp')]:
        with Image.open(natural/filename) as im:
            if im.size!=(4096,4096):raise ValueError('Unexpected water mask size')
            alpha=np.asarray(im.getchannel('A'))
            if not np.all((alpha==0)|(alpha==255)):raise ValueError('Non-binary alpha water mask')
            if hashlib.sha256(alpha.tobytes()).hexdigest()!=MASK_SHA[kind] or meta['layers'][kind]['reconstructedMaskSha256']!=MASK_SHA[kind]:
                raise ValueError(f'Unverified water mask: {kind}')
            combined|=alpha==255
    return combined.reshape(2048,2,2048,2).any(axis=(1,3))

def split_water(chain,water):
    accepted=[]; span=[]
    for x,y in chain:
        if water[y,x]:
            if len(span)>=v1.MIN_RUN:accepted.append(span)
            span=[]
        else:span.append([x,y])
    if len(span)>=v1.MIN_RUN:accepted.append(span)
    return accepted

def trace_strips(a,water):
    for name,(axis,guide,box) in STRIPS.items():
        raw=v1.trace(a if axis=='row' else a.transpose(1,0,2),guide)
        for chain in raw:
            if axis=='column':chain=[[y,x] for x,y in chain]
            for span in split_water(chain,water):
                if not all(box[0]<=x<box[2] and box[1]<=y<box[3] for x,y in span):raise ValueError('Points outside reviewed source crop')
                yield name,span

def generate(im,water):
    original=v1.generate(im)
    metadata=original['metadata']; features=original['features']
    if any(water[y,x] for f in features for x,y in f['properties']['sourcePixels']):
        raise ValueError('Original v1 feature intersects classified water')
    old_count=metadata['spanCount'];old_points=metadata['sourcePixelCount']
    strips={name:{'scanAxis':'row','guide':g,'cropPixelBounds':v1.CROP} for name,g in v1.GUIDES}
    strips.update({name:{'scanAxis':axis,'guide':g,'cropPixelBounds':crop} for name,(axis,g,crop) in STRIPS.items()})
    for name,chain in trace_strips(np.asarray(im,dtype=float),water):
        features.append({'type':'Feature','properties':{'id':f'pilot-{len(features)+1}','kind':'raster-traced-visible-road-band','reviewedStrip':name,
                         'sourcePixels':chain,'sourceResolutionM':v1.CELL,'approximate':True},
                         'geometry':{'type':'LineString','coordinates':[v1.world_point(p) for p in chain]}})
    all_points=[tuple(p) for f in features for p in f['properties']['sourcePixels']]
    if len(set(all_points))!=len(all_points):raise ValueError('Duplicate pixel across independent strips')
    metadata.update({'schema':'dayz-ce-raster-road-pilot-v2','originalSpanCount':old_count,'originalPixelCount':old_points,
                     'spanCount':len(features),'sourcePixelCount':len(all_points),
                     'reviewedStrips':strips,'waterMaskSha256':MASK_SHA,
                     'method':'Manually guided local native RGB-band threshold; row/column scans; exclude any of four classified water cells; split at all rejected pixels',
                     'notice':'Approximate raster interpretation of limited visually reviewed road bands, not surveyed road centre, width, topology or current navigability. Native source 7.5 m/px. No guessed connections.'})
    del metadata['guidesRowColumn'];del metadata['cropPixelBounds']
    return original

def proof_images(im,data,dst):
    dst.mkdir(parents=True,exist_ok=True)
    for name,strip in data['metadata']['reviewedStrips'].items():
        box=strip['cropPixelBounds'];crop=im.crop(box);scale=5
        base=crop.resize((crop.width*scale,crop.height*scale),Image.Resampling.NEAREST);over=base.copy();d=ImageDraw.Draw(over)
        for f in data['features']:
            if f['properties']['reviewedStrip']==name:
                pts=[((x-box[0]+.5)*scale,(y-box[1]+.5)*scale) for x,y in f['properties']['sourcePixels']]
                d.line(pts,fill='#00d7ff',width=2)
        result=Image.new('RGB',(base.width*2,base.height));result.paste(base,(0,0));result.paste(over,(base.width,0));result.save(dst/f'{name}.png')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path);p.add_argument('--output',type=Path,default=NATURAL/'chernarus-raster-road-pilot-v2.geojson');p.add_argument('--proof-dir',type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        source=args.source or Path(tmp)/'map.png'
        if not args.source:subprocess.run(['curl','-fLSs','--retry','2','-o',str(source),v1.SOURCE],check=True)
        im=v1.read_source(source);data=generate(im,verified_water_mask())
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')
        if args.proof_dir:proof_images(im,data,args.proof_dir)
        print(data['metadata']['spanCount'],'independent spans',data['metadata']['sourcePixelCount'],'original pixel centres')
