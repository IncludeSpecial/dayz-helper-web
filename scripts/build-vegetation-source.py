#!/usr/bin/env python3
"""Offline pinned ADPL-SA CE plant placements; no shapes or inferred forests."""
import argparse
import collections
import gzip
import importlib.util
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location('ce', Path(__file__).with_name('build-cluster-source.py'))
ce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ce)
SCHEMA = 'dayz-ce-vegetation-v1'
CELL = 2048

def kind(name, shape):
    s = (name + ' ' + shape).lower()
    if 'stump' in s: return 1
    if 'fallen' in s: return 2
    if 'bush' in s or 'shrub' in s: return 3
    if name.startswith(('BetulaPendula','FagusSylvatica','PiceaAbies','PinusSylvestris','QuercusRobur')) or 'tree' in s:
        return 0
    return 4

def quantize(value, size):
    # Round to nearest decimetre but preserve source 64m cell membership.
    # This avoids moving exact points across either 64m or 2048m boundaries.
    start = ce.grid_lower(value,size,64)*10
    return max(start,min(round(value*10),start+639 if value<size else size*10))

def build(root, out, baseline):
    tree=json.loads((root/'tree.json').read_text())
    if tree.get('sha')!=ce.REVISION or tree.get('truncated'): raise ValueError('wrong official tree')
    hashes={e['path']: e['sha'] for e in tree['tree']}
    for i in (3,4,5):
        e=f'dayzOffline.enoch/mapgroupcluster{i:02}.xml'; n=f'dayzOffline.nasdara/mapgroupcluster{i:02}.xml'
        if hashes[e]!=hashes[n]: raise ValueError('Nasdara duplicate evidence changed')
    prot={}
    for region,(folder,_,_,last) in ce.REGIONS.items():
        path=ce.region_xml_names(folder,last)[0]
        prot[region]=ce.prototype(ET.fromstring(ce.read_verified(root,path,hashes)))
    candidates=collections.defaultdict(set)
    for shapes,_ in prot.values():
        for key,shape in shapes.items(): candidates[key].add(shape.lower())
    aliases={k:next(iter(v)) for k,v in candidates.items() if len(v)==1}
    ambiguous={k for k,v in candidates.items() if len(v)>1}
    pack_hashes={}
    baseline_index=json.loads((baseline/'index.json').read_text())
    if baseline_index.get('revision')!=ce.REVISION: raise ValueError('baseline revision mismatch')
    out.mkdir(parents=True,exist_ok=True)
    for region,(folder,_,size,last) in ce.REGIONS.items():
        paths=ce.region_xml_names(folder,last)
        shapes,fruit=prot[region]
        seen=set(); shards=collections.defaultdict(list); agg=collections.Counter(); counts=collections.Counter()
        for path in paths[1:]:
            for e in ET.fromstring(ce.read_verified(root,path,hashes)).findall('group'):
                name=e.get('name') or ''
                try: x,y,z=map(float,e.attrib['pos'].split()); a=float(e.attrib['a'])
                except (KeyError,ValueError): continue
                if not all(math.isfinite(v) for v in (x,y,z,a)) or min(x,z)<0 or max(x,z)>size: continue
                key=(name,x,y,z,a)
                if key in seen: continue
                seen.add(key)
                shape=shapes.get(name)
                if not shape and name in ambiguous: continue
                shape=shape or aliases.get(name,'')
                if ce.classify(name,shape,fruit)!='vegetation': continue
                k=kind(name,shape); X=quantize(x,size); Z=quantize(z,size)
                cx=ce.grid_lower(x,size,CELL)//CELL; cz=ce.grid_lower(z,size,CELL)//CELL
                shards[f'{cx}:{cz}'].append([X,Z,k])
                agg[(ce.grid_lower(x,size,64),ce.grid_lower(z,size,64))]+=1
                counts[k]+=1
        # Independently compare every aggregate against the already committed
        # CE source pack (not just regional totals).
        baseline_bytes=(baseline/f'{region}.json.gz').read_bytes()
        if ce.hashlib.sha256(baseline_bytes).hexdigest()!=baseline_index['packSha256'][region]: raise ValueError('baseline hash mismatch')
        base=json.loads(gzip.decompress(baseline_bytes))
        old={(v['x'],v['z']):v['count'] for shard in base['shards'].values() for v in shard['vegetation']}
        if dict(agg)!=old or sum(counts.values()) != base['metadata']['counts']['vegetation']:
            raise ValueError(f'{region}: vegetation counts differ from existing verified source')
        pack={'schema':SCHEMA,'revision':ce.REVISION,'region':region,'worldSize':size,'cellSize':CELL,
              'precision':0.1,'count':sum(counts.values()),'kindCounts':[counts[k] for k in range(5)],
              'sourceFiles':[{'path':p,'gitBlobSha1':hashes[p]} for p in paths],
              'shards':{k:sorted(v) for k,v in sorted(shards.items())}}
        packed=gzip.compress(ce.compact(pack),compresslevel=9,mtime=0)
        (out/f'{region}.json.gz').write_bytes(packed)
        pack_hashes[region]=ce.hashlib.sha256(packed).hexdigest()
        print(region,pack['count'],pack['kindCounts'],len(shards),len(packed))
    (out/'index.json').write_bytes(ce.compact({'schema':SCHEMA,'revision':ce.REVISION,'license':'ADPL-SA',
       'precision':0.1,'source':'https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/'+ce.REVISION,
       'packSha256':pack_hashes})+b'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,default=Path('data/vegetation-packs'))
    p.add_argument('--baseline-dir',type=Path,default=Path('data/cluster-packs'))
    a=p.parse_args(); build(a.source_dir,a.output_dir,a.baseline_dir)
