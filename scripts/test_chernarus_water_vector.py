"""Offline water mask topology, shape, provenance and lossless round-trip checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',ROOT/'scripts/build-chernarus-water-vector.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

def loops(mask):
    rings, _=builder.trace_rings(mask)
    return builder.group_polygons(rings)

class WaterVectorTests(unittest.TestCase):
    def test_exact_tiny_masks_holes_diagonal_and_islands(self):
        full=np.ones((7,7),dtype=bool)
        full[2:5,2:5]=False
        full[3,3]=True
        diagonal=np.eye(6,dtype=bool)
        touching=np.ones((7,7),dtype=bool)
        touching[0,0]=False;touching[1,1]=False;touching[2,2]=False
        for mask in [full,diagonal,touching,np.ones((4,4),dtype=bool),np.zeros((4,4),dtype=bool)]:
            p=loops(mask)
            self.assertTrue(np.array_equal(builder.rasterize_polygons(p,len(mask)),mask))
            for poly in p:
                self.assertGreater(builder.area2(poly[0]),0)
                for hole in poly[1:]:self.assertLess(builder.area2(hole),0)
                for ring in poly:
                    self.assertEqual(len(ring)-1,len(set(ring[:-1])))
    def test_random_small_binary_topology(self):
        # Adversarial checkerboards and touching holes, no smoothed or invented geometry.
        rng=np.random.default_rng(42)
        for _ in range(50):
            mask=rng.random((8,8))>.5
            self.assertTrue(np.array_equal(builder.rasterize_polygons(loops(mask),8),mask))
    def test_committed_geojson_reconstructs_official_mask_webps(self):
        base=ROOT/'public/maps/data/natural'
        data=json.loads((base/'chernarus-water-cells.geojson').read_text())
        self.assertEqual(data['type'],'FeatureCollection')
        meta=data['metadata']
        self.assertEqual(meta['schema'],'dayz-ce-water-cells-v1')
        self.assertEqual(meta['region'],'chernarus')
        self.assertEqual(meta['revision'],builder.REV)
        self.assertEqual(meta['license'],'ADPL-SA')
        self.assertEqual(meta['gridSize'],4096)
        self.assertEqual(meta['worldSize'],15360)
        self.assertEqual(meta['cellSizeM'],3.75)
        self.assertEqual({f['properties']['kind'] for f in data['features']},{'sea','fresh'})
        for f in data['features']:
            kind=f['properties']['kind']; filename,blob,cells=builder.SOURCES[kind]
            m=meta['layers'][kind]
            self.assertEqual(m['gitBlobSha1'],blob)
            self.assertEqual(m['maskCells'],cells)
            self.assertEqual(f['geometry']['type'],'MultiPolygon')
            self.assertEqual(f['properties']['resolutionM'],3.75)
            self.assertEqual(f['properties']['cellCount'],cells)
            polygons=[]
            for polygon in f['geometry']['coordinates']:
                grid=[]
                for ring in polygon:
                    self.assertEqual(ring[0],ring[-1])
                    self.assertGreaterEqual(len(ring),5)
                    self.assertEqual(len(ring)-1,len(set(map(tuple,ring[:-1]))))
                    q=[]
                    for x,z in ring:
                        self.assertTrue(0<=x<=15360 and 0<=z<=15360)
                        self.assertEqual(x/3.75,round(x/3.75))
                        self.assertEqual(z/3.75,round(z/3.75))
                        q.append((round(x/3.75),round((15360-z)/3.75)))
                    for a,b in zip(q,q[1:]):
                        self.assertTrue((a[0]==b[0]) != (a[1]==b[1]))
                    grid.append(list(reversed(q)))
                self.assertGreater(builder.area2(grid[0]),0)
                for hole in grid[1:]:self.assertLess(builder.area2(hole),0)
                polygons.append(grid)
            self.assertEqual(len(polygons),m['polygons'])
            self.assertEqual(sum(len(p)-1 for p in polygons),m['holes'])
            self.assertEqual(sum(len(r)-1 for p in polygons for r in p),m['vertices'])
            with Image.open(base/('chernarus-sea.webp' if kind=='sea' else 'chernarus-fresh-water.webp')) as im:
                source=np.asarray(im.getchannel('A'))==255
            actual=builder.rasterize_polygons(polygons,4096)
            self.assertTrue(np.array_equal(actual,source))
            self.assertEqual(int(actual.sum()),cells)
            sha=hashlib.sha256(np.where(actual,255,0).astype(np.uint8).tobytes()).hexdigest()
            self.assertEqual(sha,m['reconstructedMaskSha256'])
if __name__=='__main__':unittest.main()
