#!/usr/bin/env python3
"""Chernarus CE configured loot point extents, not a physical building map."""
import argparse,collections,gzip,hashlib,json,math
from pathlib import Path
import xml.etree.ElementTree as ET
REV='7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
SCHEMA='dayz-ce-loot-extents-v1'
SIZE=15360; CELL=2048
NAMES=('mapgrouppos.xml','mapgroupproto.xml')
# Narrow building-like classes, no wrecks/boats/prop classes; Mil_/Misc_ are
# intentionally excluded because names alone do not establish building type.
PREFIXES=('land_house_','land_houseblock_','land_shed_','land_garage_','land_barn_','land_tenement_','land_workshop','land_guardhouse','land_church','land_chapel','land_lighthouse','land_boathouse','land_hotel','land_prison','land_office','land_medical','land_factory','land_city_','land_village_')
def vec(s):
    v=tuple(map(float,s.split()))
    if len(v)!=3 or not all(math.isfinite(x) for x in v):raise ValueError('bad vector')
    return v
def hull(points):
    pts=sorted(set(points))
    if len(pts)<3:return []
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>=2 and cross(h[-2],h[-1],p)<=0:h.pop()
            h.append(p)
        return h
    ring=half(pts)[:-1]+half(reversed(pts))[:-1]
    return ring if len(ring)>=3 else []
def project(point,x,z,a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    lx,lz=point
    return (x+lx*s+lz*c,z-lx*c+lz*s)
def blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def compact(o):return json.dumps(o,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def build(source,tree,out):
    t=json.loads(tree.read_text())
    if t['sha']!=REV or t.get('truncated'):raise ValueError('wrong official tree')
    hashes={e['path']:e['sha'] for e in t['tree']}
    provenance=[]; xml={}
    for name in NAMES:
        rel='dayzOffline.chernarusplus/'+name
        b=(source/name).read_bytes()
        if blob(b)!=hashes[rel]:raise ValueError('source blob mismatch: '+name)
        provenance.append({'path':rel,'gitBlobSha1':hashes[rel]})
        xml[name]=ET.fromstring(b)
    prot={}; rejected=collections.Counter()
    for g in xml[NAMES[1]].findall('group'):
        name=g.get('name','')
        if not name.lower().startswith(PREFIXES):continue
        points=sorted(set(vec(p.get('pos','')) for p in g.findall('.//point')))
        ring=hull([(p[0],p[2]) for p in points])
        if not ring:continue
        if name in prot:raise ValueError('duplicate prototype')
        prot[name]=(points,ring)
    seen=set(); shards=collections.defaultdict(list); classes=collections.Counter(); reach=0
    for i,g in enumerate(xml[NAMES[0]].findall('group')):
        name=g.get('name','')
        if name not in prot:rejected['noEligiblePrototype']+=1;continue
        try:
            x,y,z=vec(g.get('pos',''));roll,pitch,yaw=vec(g.get('rpy',''));a=float(g.get('a','nan'))
        except ValueError:rejected['badPlacement']+=1;continue
        if not math.isfinite(a) or abs((a-(90-yaw)+180)%360-180)>.01:raise ValueError('CE angle mismatch')
        if max(abs(roll),abs(pitch))>0.0001:rejected['tilted']+=1;continue
        key=(name,x,y,z,a)
        if key in seen:rejected['duplicate']+=1;continue
        seen.add(key)
        points,ring=prot[name]
        # Only actual point centres contribute. Do not inflate using radii.
        world_ring=hull([tuple(round(v,3) for v in project(p,x,z,a)) for p in ring])
        if not world_ring or not all(0<=v<=SIZE for p in world_ring for v in p) or not(0<=x<=SIZE and 0<=z<=SIZE):
            rejected['invalidExtent']+=1;continue
        cx=min(int(x//CELL),math.ceil(SIZE/CELL)-1);cz=min(int(z//CELL),math.ceil(SIZE/CELL)-1)
        reach=max(reach,max(math.hypot(px-x,pz-z) for px,pz in world_ring))
        feature={'id':i,'className':name,'x':x,'y':y,'z':z,'pointCount':len(points),'angle':a,
                 'yMin':round(y+min(p[1] for p in points),3),'yMax':round(y+max(p[1] for p in points),3),'hull':world_ring}
        shards[f'{cx}:{cz}'].append(feature);classes[name]+=1
    pack={'schema':SCHEMA,'revision':REV,'region':'chernarus','worldSize':SIZE,'cellSize':CELL,
          'maxReach':math.ceil(reach)+1,'count':sum(classes.values()),'classes':dict(sorted(classes.items())),
          'excluded':dict(rejected),'sourceFiles':provenance,'prototypes':{n:prot[n][0] for n in sorted(classes)},'shards':dict(sorted(shards.items()))}
    out.mkdir(parents=True,exist_ok=True)
    b=gzip.compress(compact(pack),mtime=0,compresslevel=9);(out/'chernarus.json.gz').write_bytes(b)
    (out/'index.json').write_bytes(compact({'schema':SCHEMA,'revision':REV,'license':'ADPL-SA','source':'https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/'+REV,'sha256':hashlib.sha256(b).hexdigest()})+b'\n')
    print(pack['count'],len(classes),len(shards),len(b),pack['maxReach'],pack['excluded'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-dir',type=Path,required=True);p.add_argument('--tree',type=Path,required=True);p.add_argument('--output-dir',type=Path,default=Path('data/loot-extents-packs'));a=p.parse_args();build(a.source_dir,a.tree,a.output_dir)
