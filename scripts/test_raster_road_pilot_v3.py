"""V3 source integrity and independent visible-band provenance verification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('raster_v3',ROOT/'scripts/build-raster-road-pilot-v3.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
V1=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot.geojson'
V2=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot-v2.geojson'
V3=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot-v3.geojson'

class RasterRoadPilotV3Tests(unittest.TestCase):
    def test_artifact_preserves_previous_versions_and_uses_unique_source_pixels(self):
        self.assertEqual(hashlib.sha256(V1.read_bytes()).hexdigest(),'05ff06d4a6363aab26d6519d0806073aa6144421cb254b9d54d3157e2cafe0ff')
        self.assertEqual(hashlib.sha256(V2.read_bytes()).hexdigest(),builder.V2_SHA)
        old=json.loads(V2.read_text());new=json.loads(V3.read_text());m=new['metadata']
        self.assertEqual(new['features'][:36],old['features'])
        self.assertEqual(m['revision'],builder.v1.REV);self.assertEqual(m['schema'],'dayz-ce-raster-road-pilot-v3')
        self.assertEqual(m['license'],'ADPL-SA');self.assertEqual(m['sourceSha256'],builder.v1.SOURCE_SHA)
        self.assertEqual((m['baselineV2SpanCount'],m['baselineV2PixelCount'],m['spanCount'],m['sourcePixelCount']),(36,1560,77,2443))
        water=builder.v2.verified_water_mask();seen=set();last={};profiles=set()
        for f in new['features']:
            p=f['properties'];chain=p['sourcePixels'];self.assertTrue(p['approximate']);name=p['reviewedStrip'];s=m['reviewedStrips'][name];axis=1 if s['scanAxis']=='row' else 0
            self.assertEqual(f['geometry']['coordinates'],[builder.v1.world_point(v) for v in chain]);self.assertGreaterEqual(len(chain),builder.v1.MIN_RUN)
            self.assertTrue(all(b[axis]-a[axis]==1 and abs(b[1-axis]-a[1-axis])<=1 for a,b in zip(chain,chain[1:])))
            left,top,right,bottom=s['cropPixelBounds'];start=s['guide'][0][0];end=s['guide'][-1][0]
            self.assertTrue(all(left<=x<right and top<=y<bottom for x,y in chain))
            self.assertTrue(all(start<=v[axis]<=end for v in chain));self.assertGreater(chain[0][axis],last.get(name,-1));last[name]=chain[-1][axis]
            if name in builder.STRIPS:
                self.assertEqual(s['contrastProfile'],'dim-reviewed-inland' if name in builder.DIM_STRIPS else 'standard')
                profiles.add(s['contrastProfile'])
            for x,y in chain:
                self.assertNotIn((x,y),seen);seen.add((x,y));self.assertFalse(water[y,x])
        self.assertEqual(len(seen),2443);self.assertEqual(profiles,{'standard','dim-reviewed-inland'})
    def test_dim_profile_refuses_occlusion_and_flat_input(self):
        a=np.full((24,24,3),[40.,55.,27.]);a[:,10]=[69.,67.,60.];a[11,10]=[0.,0.,0.]
        spans=builder.trace_dim(a,[(0,10),(23,10)])
        self.assertEqual([len(s) for s in spans],[11,12])
        self.assertEqual(spans[0][-1],[10,10]);self.assertEqual(spans[1][0],[10,12])
        a[:]=[65,65,65];self.assertEqual(builder.trace_dim(a,[(0,10),(23,10)]),[])
    def test_optional_exact_source_and_independent_local_contrast(self):
        source=os.environ.get('DAYZ_CE_MAP_SOURCE')
        if source:
            im=builder.v1.read_source(Path(source));generated=builder.generate(im,builder.v2.verified_water_mask())
            self.assertEqual(builder.encode(generated),V3.read_bytes())
            a=np.asarray(im,dtype=float);score=builder.v1.score_image(a)
            for f in generated['features'][36:]:
                n=f['properties']['reviewedStrip'];axis,g,_=builder.STRIPS[n];dim=n in builder.DIM_STRIPS
                for x,y in f['properties']['sourcePixels']:
                    image=a if axis=='row' else a.transpose(1,0,2);s=score if axis=='row' else score.transpose();u,v=(x,y) if axis=='row' else (y,x)
                    rgb=image[v,u];cx=s[v,u];left=(s[v,u-3]+s[v,u-2])/2;right=(s[v,u+2]+s[v,u+3])/2
                    guide_cross=np.interp(v,*np.array(g).T);self.assertLessEqual(abs(u-round(guide_cross)),1)
                    self.assertGreaterEqual(cx,42 if dim else 52);self.assertGreaterEqual(min(cx-left,cx-right),9 if dim else 12)
                    self.assertGreaterEqual(rgb.mean(),63 if dim else 75);self.assertLessEqual(rgb.max()-rgb.min(),35 if dim else 38)
if __name__=='__main__':unittest.main()
