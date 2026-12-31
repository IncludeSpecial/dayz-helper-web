"""Lossless per-bit verification; optional exact reproduction against 84 MB pinned CE source."""
from importlib.util import spec_from_file_location, module_from_spec
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "public/maps/data/usage-v1"
spec = spec_from_file_location("build_chernarus_usage", ROOT / "scripts/build-chernarus-usage.py")
generator = module_from_spec(spec)
spec.loader.exec_module(generator)


def open_mask(path):
    with Image.open(path) as im:
        if im.mode != "P" or im.info.get("transparency") != 0:
            raise AssertionError(f"Unexpected indexed transparency: {path}")
        colors = im.getpalette()
        if colors[3:6] != list(generator.COLOR):
            raise AssertionError(f"Unexpected classification color: {path}")
        data = np.asarray(im).copy()
    if data.shape != (4096, 4096) or np.any(data > 1):
        raise AssertionError(f"Invalid native mask: {path}")
    return data


class UsageMasksTest(unittest.TestCase):
    def test_exact_published_counts_hashes_metadata_and_overlaps(self):
        manifest = json.loads((ASSETS / "manifest.json").read_text())
        self.assertEqual(manifest["schema"], "dayz-ce-usage-masks-v1")
        self.assertEqual(manifest["revision"], generator.REVISION)
        self.assertEqual(manifest["sources"], {"areaflags.map": generator.FLAGS_SHA, "cfglimitsdefinition.xml": generator.LIMITS_SHA})
        self.assertEqual((manifest["worldSize"], manifest["gridSize"], manifest["cellSize"], manifest["rowOrder"]), (15360, 4096, 3.75, "north-to-south"))
        self.assertEqual(manifest["license"], "ADPL-SA")
        self.assertEqual(manifest["color"], "#8b43b9")
        included = {k:v for k,v in generator.EXPECTED_COUNTS.items() if v}
        self.assertEqual([entry["id"] for entry in manifest["classes"]], list(included))
        self.assertEqual(manifest["zeroUsageFlags"], [k for k,v in generator.EXPECTED_COUNTS.items() if not v])
        self.assertEqual({p.name for p in ASSETS.glob("*.png")}, {k.lower()+".png" for k in included})
        # Recombine independent masks; overlap is intentionally preserved.
        rebuilt = np.zeros((4096, 4096), dtype=np.uint32)
        for entry in manifest["classes"]:
            key=entry["id"]
            self.assertEqual(entry["bit"], list(generator.EXPECTED_COUNTS).index(key))
            self.assertEqual(entry["cells"], included[key])
            path=ASSETS / entry["file"]
            self.assertEqual(generator.sha(path), entry["sha256"])
            mask = open_mask(path)
            self.assertEqual(int(mask.sum()), included[key])
            rebuilt[mask != 0] |= 1 << entry["bit"]
        self.assertEqual(int(np.count_nonzero(rebuilt & (rebuilt-1))), 45863)
        # Exact two-bit source cell (X13651.875 / Z3373.125), as well as a
        # single-bit interior sample and an empty corner. Row zero is north.
        self.assertEqual(int(rebuilt[4095-899, 3640]), 0x10040)
        self.assertEqual(int(rebuilt[4095-int(8791.875/3.75), int(12635.625/3.75)]), 16)
        self.assertEqual(int(rebuilt[0, 0]), 0)
        self.assertLess(sum(p.stat().st_size for p in ASSETS.glob("*.png")), 110_000)

    def test_synthetic_indexed_mask_keeps_zero_transparent_and_one_opaque(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"sample.png"
            generator.write_mask(np.array([[False,True],[True,False]]),path)
            with Image.open(path) as im:
                self.assertEqual(im.size,(2,2))
                self.assertEqual(list(im.convert("RGBA").getdata()),
                    [(0,0,0,0),(*generator.COLOR,255),(*generator.COLOR,255),(0,0,0,0)])

    @unittest.skipUnless(os.environ.get("DAYZ_CE_USAGE_SOURCE_DIR"), "Set the pinned source directory for full independent bit reconstruction")
    def test_all_16777216_cells_reconstruct_against_original_flags(self):
        source=Path(os.environ["DAYZ_CE_USAGE_SOURCE_DIR"])
        # Separate direct offset-based read, no generator orientation helper.
        self.assertEqual(generator.sha(source/"areaflags.map"), generator.FLAGS_SHA)
        self.assertEqual(generator.sha(source/"cfglimitsdefinition.xml"), generator.LIMITS_SHA)
        original=np.memmap(source/"areaflags.map",mode="r",dtype="<u4",offset=20,shape=(4096,4096))
        rebuilt=np.zeros_like(original,dtype=np.uint32)
        for bit,name in enumerate(generator.EXPECTED_COUNTS):
            if generator.EXPECTED_COUNTS[name]==0:
                self.assertFalse(np.any(original & (1<<bit)))
                continue
            mask=open_mask(ASSETS / (name.lower()+".png"))[::-1]
            self.assertTrue(np.array_equal(mask!=0,(original&(1<<bit))!=0),name)
            rebuilt[mask!=0] |= 1<<bit
        self.assertTrue(np.array_equal(rebuilt,original))


if __name__=="__main__":
    unittest.main()
