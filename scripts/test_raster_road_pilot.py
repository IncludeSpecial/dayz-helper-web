"""Research-pilot tests; pinned live source reproducible via --source generator."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',ROOT/'scripts/build-raster-road-pilot.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
ARTIFACT=ROOT/'public/maps/data/natural/chernarus-raster-road-pilot.geojson'

class RasterRoadPilotTests(unittest.TestCase):
    def test_artifact_stays_native_independent_and_limited(self):
        data=json.loads(ARTIFACT.read_text())
        m=data['metadata']
        self.assertEqual(m['revision'],builder.REV);self.assertEqual(m['license'],'ADPL-SA')
        self.assertEqual(m['sourceSha256'],builder.SOURCE_SHA);self.assertEqual(m['sourceGitBlobSha1'],builder.SOURCE_BLOB)
        self.assertEqual(m['sourceResolutionM'],7.5);self.assertEqual(m['spanCount'],8);self.assertEqual(m['sourcePixelCount'],486)
        total=0;seen=set()
        for f in data['features']:
            p=f['properties'];chain=p['sourcePixels'];self.assertTrue(p['approximate'])
            self.assertEqual(f['geometry']['type'],'LineString')
            self.assertEqual(f['geometry']['coordinates'],[builder.world_point(v) for v in chain])
            self.assertGreaterEqual(len(chain),builder.MIN_RUN)
            rows={v[1] for v in chain};self.assertTrue(rows.isdisjoint(seen));seen|=rows
            self.assertTrue(all(b[1]-a[1]==1 and abs(b[0]-a[0])<=1 for a,b in zip(chain,chain[1:])))
            self.assertTrue(all(1600<=x<1870 and 800<=y<1300 for x,y in chain))
            total+=len(chain)
        self.assertEqual(total,486)
    def test_contrast_filter_breaks_at_occlusion(self):
        # Synthetic narrow bright stripe, black masked row MUST split the
        # feature rather than guessed continuation.
        a=np.full((24,24,3),[48.,69.,25.]);a[:,10]=[100,96,88];a[11,10]=[0,0,0]
        spans=builder.trace(a,[(0,10),(23,10)])
        self.assertEqual([len(s) for s in spans],[11,12])
        self.assertEqual(spans[0][-1],[10,10]);self.assertEqual(spans[1][0],[10,12])
        a[:]=[65,65,65]
        self.assertEqual(builder.trace(a,[(0,10),(23,10)]),[])
    def test_wrong_source_rejected_and_optional_exact_reproduction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fake.png';Image.new('RGB',(16,16)).save(p)
            with self.assertRaises(ValueError):builder.read_source(p)
        source=os.environ.get('DAYZ_CE_MAP_SOURCE')
        if source:
            generated=builder.generate(builder.read_source(Path(source)))
            # JSON representation uses arrays for tuples; compare canonical form.
            self.assertEqual(json.loads(json.dumps(generated)),json.loads(ARTIFACT.read_text()))

if __name__=='__main__':unittest.main()
