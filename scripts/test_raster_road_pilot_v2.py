"""Expanded source pixel proof including conservative four-cell water exclusion."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('raster_v2',ROOT/'scripts/build-raster-road-pilot-v2.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
V1=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot.geojson'
V2=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot-v2.geojson'

class RasterRoadPilotV2Tests(unittest.TestCase):
    def test_artifact_preserves_v1_and_uses_original_unique_native_pixels(self):
        self.assertEqual(hashlib.sha256(V1.read_bytes()).hexdigest(),'05ff06d4a6363aab26d6519d0806073aa6144421cb254b9d54d3157e2cafe0ff')
        old=json.loads(V1.read_text());new=json.loads(V2.read_text());m=new['metadata']
        self.assertEqual(new['features'][:8],old['features'])
        self.assertEqual(m['revision'],builder.v1.REV);self.assertEqual(m['schema'],'dayz-ce-raster-road-pilot-v2')
        self.assertEqual(m['license'],'ADPL-SA');self.assertEqual(m['sourceSha256'],builder.v1.SOURCE_SHA)
        self.assertEqual(m['sourceResolutionM'],7.5);self.assertEqual(m['sourcePixelCount'],1560);self.assertEqual(m['spanCount'],36)
        water=builder.verified_water_mask();seen=set();last={};total=0
        for f in new['features']:
            p=f['properties'];chain=p['sourcePixels'];self.assertTrue(p['approximate']);name=p['reviewedStrip'];s=m['reviewedStrips'][name];axis=1 if s['scanAxis']=='row' else 0
            self.assertEqual(f['geometry']['coordinates'],[builder.v1.world_point(v) for v in chain]);self.assertGreaterEqual(len(chain),builder.v1.MIN_RUN)
            self.assertTrue(all(b[axis]-a[axis]==1 and abs(b[1-axis]-a[1-axis])<=1 for a,b in zip(chain,chain[1:])))
            left,top,right,bottom=s['cropPixelBounds'];start=s['guide'][0][0];end=s['guide'][-1][0]
            self.assertTrue(all(left<=x<right and top<=y<bottom for x,y in chain))
            self.assertTrue(all(start<=v[axis]<=end for v in chain));self.assertGreater(chain[0][axis],last.get(name,-1));last[name]=chain[-1][axis]
            for x,y in chain:
                self.assertNotIn((x,y),seen);seen.add((x,y));self.assertFalse(water[y,x]);total+=1
        self.assertEqual(total,1560)
    def test_water_splits_and_discards_short_strands(self):
        water=np.zeros((25,25),dtype=bool);water[10,12]=1;water[10,21]=1
        spans=builder.split_water([[x,10] for x in range(25)],water)
        self.assertEqual([len(s) for s in spans],[12,8]);self.assertEqual(spans[0][-1],[11,10]);self.assertEqual(spans[1][0],[13,10])
    def test_optional_exact_source_reproduction(self):
        source=os.environ.get('DAYZ_CE_MAP_SOURCE')
        if source:
            result=builder.generate(builder.v1.read_source(Path(source)),builder.verified_water_mask())
            self.assertEqual(json.loads(json.dumps(result)),json.loads(V2.read_text()))
if __name__=='__main__':unittest.main()
