"""Offline geometry, validation and committed data checks."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("build_building_bounds",ROOT/"scripts/build-building-bounds.py")
gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)

class BoundsTests(unittest.TestCase):
    def test_noncentered_origin_and_orientation(self):
        lo=(-2,-1,-1);hi=(4,3,7)
        self.assertEqual(gen.ring_for(lo,hi,100,200,90),
                         [[98,199],[104,199],[104,207],[98,207],[98,199]])
        self.assertEqual(gen.ring_for(lo,hi,100,200,0),
                         [[99,202],[99,196],[107,196],[107,202],[99,202]])
        self.assertEqual(gen.ring_for(lo,hi,100,200,180),
                         [[101,198],[101,204],[93,204],[93,198],[101,198]])

    def test_validation(self):
        lo=(-5,-2,-8);hi=(5,4,8)
        pts=[(-4,0,-6),(-3,0,1),(3,1,-2),(4,1,6),(0,1,2),(1,1,-3)]
        self.assertIsNotNone(gen.validate_bounds(lo,hi,pts))
        self.assertIsNone(gen.validate_bounds(lo,hi,pts+[(20,0,0)]))
        self.assertIsNone(gen.validate_bounds(lo,hi,pts+[(0,20,0)]))
        self.assertIsNone(gen.validate_bounds(lo,hi,[(1,0,i) for i in range(-4,5)]))
        self.assertIsNone(gen.validate_bounds(lo,hi,pts[:4]*3))

    def test_committed_packages(self):
        out=ROOT/"public/maps/data/building-bounds"
        manifest=json.loads((out/"manifest.json").read_text())
        self.assertEqual(manifest["license"],"ADPL-SA")
        self.assertEqual(manifest["source"]["samplesRevision"],gen.SAMPLES_REV)
        self.assertEqual(manifest["source"]["centralEconomyRevision"],gen.CE_REV)
        for region,(_,size) in gen.REGIONS.items():
            package=json.loads((out/f"{region}.geojson").read_text())
            self.assertEqual(package["type"],"FeatureCollection")
            stats=manifest["regions"][region]
            self.assertEqual(len(package["features"]),stats["count"])
            self.assertEqual(len(package["features"]),sum(stats["counts"].values()))
            counts=gen.Counter()
            for f in package["features"]:
                p=f["properties"]; counts[p["className"]]+=1
                self.assertIs(p["approximate"],True)
                self.assertIn("/19 ",p["sourceDate"])
                proof=stats["validatedClasses"][p["className"].lower()]
                self.assertGreaterEqual(proof["lootPointCount"],6)
                self.assertTrue(all(.30<=v<=1 for v in proof["horizontalSpan"]))
                self.assertTrue(all(0<=v<=.25 for v in proof["horizontalOverflowM"]))
                self.assertEqual(f["geometry"]["type"],"Polygon")
                ring=f["geometry"]["coordinates"][0]
                self.assertEqual(len(ring),5)
                self.assertEqual(ring[0],ring[-1])
                self.assertEqual(len(set(map(tuple,ring[:4]))),4)
                self.assertTrue(all(0<=x<=size and 0<=z<=size for x,z in ring))
                # area matches local bounds rectangle within 0.3% (0.01 m rounding)
                area=abs(sum(x1*z2-z1*x2 for ((x1,z1),(x2,z2)) in zip(ring,ring[1:]))/2)
                lo,hi=proof["localBoundsMin"],proof["localBoundsMax"]
                expected=(hi[0]-lo[0])*(hi[2]-lo[2])
                self.assertAlmostEqual(area/expected,1,delta=.003)
            self.assertEqual(dict(counts),stats["counts"])

if __name__=="__main__":
    unittest.main()
