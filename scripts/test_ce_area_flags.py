"""Small synthetic fixtures verify the binary layout without game data."""
import tempfile
import struct
import unittest
from pathlib import Path
from ce_area_flags import AreaFlags, render_tiers

class AreaFlagsTests(unittest.TestCase):
    def fixture(self, path, width, tiers):
        # 2x2 cells: SW, SE, NW, NE, with nonzero first usage word.
        header=struct.pack("<5I",2,2,100,100,32)
        uses=struct.pack("<4I",1,2,4,3)
        encoded=bytes(tiers) if width==8 else bytes([tiers[0]|(tiers[1]<<4),tiers[2]|(tiers[3]<<4)])
        path.write_bytes(header+uses+struct.pack("<I",width)+encoded)
    def test_exact_usage_offset_and_orientation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.map";self.fixture(p,8,[1,2,4,8])
            with AreaFlags(p,100,["A","B","C"],["Tier1","Tier2","Tier3","Tier4"]) as f:
                self.assertEqual(f.at(10,10),(1,1))
                self.assertEqual(f.at(90,10),(2,2))
                self.assertEqual(f.at(10,90),(4,4))
                self.assertEqual(f.at(90,90),(3,8))
                self.assertEqual(list(f.tier_image().getdata()),[4,8,1,2])
    def test_packed_nibbles_and_canonical_unique(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.map";self.fixture(p,4,[1,2,4,8])
            with AreaFlags(p,100,["A","B","C"],["Tier1","Tier2","Tier3","Unique"]) as f:
                self.assertEqual(f.at(90,90),(3,16))
                self.assertEqual(list(f.tier_image().getdata()),[4,8,1,2])
                legend=render_tiers(f,Path(d)/"preview.webp")
                self.assertEqual([x["label"] for x in legend],["Tier1","Tier2","Tier3","Unique"])
    def test_truncated_or_unknown_flags_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.map";self.fixture(p,8,[1,2,4,32])
            with AreaFlags(p,100,["A","B","C"],["Tier1","Tier2","Tier3","Tier4","Unique"]) as f:
                with self.assertRaises(ValueError):f.at(90,90)
            p.write_bytes(p.read_bytes()[:-1])
            with self.assertRaises(ValueError):AreaFlags(p,100,["A","B","C"],["Tier1","Tier2","Tier3","Unique"])
if __name__=="__main__":unittest.main()
