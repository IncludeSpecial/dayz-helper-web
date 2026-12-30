import copy
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from render_terrain import FeatureIndex, InvalidDataset, intersects, load, render, sample, validate


def synthetic():
    # Entirely fictional, rectangular demo only; never publish as game geography.
    return {
        "schema": "dayz-terrain-v1",
        "metadata": {
            "terrain_id": "synthetic-test", "title": "Synthetic test data",
            "source": "urn:fixture:synthetic-terrain", "license": "CC0-1.0",
            "revision": "test-1", "attribution": "Synthetic fixture",
            "redistribution_allowed": True, "width_m": 8000, "height_m": 8000
        },
        "elevation_m": [[50, 90, 150], [40, 100, 160], [30, 80, 120]],
        "landcover": [{"kind": "forest", "ring": [[.1, .2], [.4, .2], [.4, .45], [.1, .45]]}],
        "water": [{"ring": [[.55, .55], [.8, .55], [.8, .8], [.55, .8]]}],
        "roads": [{"kind": "major", "line": [[.2, .5], [.8, .5]]}],
        "footprints": [{"ring": [[.1, .1], [.2, .1], [.2, .2], [.1, .2]]}],
        "places": [{"id": "p1", "name": "Fictional town", "kind": "settlement", "point": [.35, .45]}]
    }


class DatasetTests(unittest.TestCase):
    def test_validate_and_orient_elevation(self):
        data = validate(synthetic())
        self.assertEqual(data["metadata"]["revision"], "test-1")
        self.assertAlmostEqual(sample(data["elevation"], np.array([0]), np.array([1]))[0], 50)
        self.assertAlmostEqual(sample(data["elevation"], np.array([1]), np.array([0]))[0], 120)
        self.assertAlmostEqual(sample(data["elevation"], np.array([.5]), np.array([.5]))[0], 100)

    def test_required_metadata_and_rights(self):
        for key in ["license", "source", "revision", "attribution", "terrain_id", "title", "width_m", "height_m"]:
            raw = synthetic()
            del raw["metadata"][key]
            with self.subTest(key=key), self.assertRaises(InvalidDataset):
                validate(raw)
        raw = synthetic()
        raw["metadata"]["redistribution_allowed"] = False
        with self.assertRaises(InvalidDataset):
            validate(raw)
        raw["metadata"]["redistribution_allowed"] = True
        raw["metadata"]["license"] = "unknown"
        with self.assertRaises(InvalidDataset):
            validate(raw)

    def test_reject_bad_data(self):
        for bad in [-.1, 1.1, float("nan"), True, "bad"]:
            raw = synthetic()
            raw["places"][0]["point"][0] = bad
            with self.subTest(value=bad), self.assertRaises(InvalidDataset):
                validate(raw)
        raw = synthetic()
        raw["elevation_m"][0].pop()
        with self.assertRaises(InvalidDataset):
            validate(raw)
        raw = synthetic()
        raw["places"].append(copy.deepcopy(raw["places"][0]))
        with self.assertRaises(InvalidDataset):
            validate(raw)
        raw = synthetic()
        raw["water"][0]["ring"] = [[.1,.1], [.2,.2], [.3,.3]]
        with self.assertRaises(InvalidDataset):
            validate(raw)

    def test_mmap_elevation_matches_inline_and_is_disk_backed(self):
        raw = synthetic()
        inline = validate(raw)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"elevation").mkdir()
            np.save(root/"elevation/fixture.npy", np.array(raw.pop("elevation_m"), dtype=np.float32))
            raw["elevation_npy"] = "elevation/fixture.npy"
            path = root/"dataset.json"
            path.write_text(json.dumps(raw))
            mapped = load(path)
            self.assertIsInstance(mapped["elevation"], np.memmap)
            self.assertFalse(mapped["elevation"].flags.writeable)
            self.assertEqual(mapped["elevation_min"], inline["elevation_min"])
            self.assertEqual(mapped["elevation_max"], inline["elevation_max"])
            render(mapped, root/"mapped", 256, 0, quiet=True)
            render(inline, root/"inline", 256, 0, quiet=True)
            self.assertEqual((root/"mapped/tiles/0/0/0.png").read_bytes(),
                             (root/"inline/tiles/0/0/0.png").read_bytes())

    def test_mmap_rejects_bad_path_and_invalid_array(self):
        raw = synthetic()
        raw.pop("elevation_m")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            # Absolute and parent traverse paths and symlink outside dataset dir.
            dataset = root/"input"
            dataset.mkdir()
            outside = root/"outside.npy"
            np.save(outside, np.zeros((2,2), dtype=np.float32))
            (dataset/"escape.npy").symlink_to(outside)
            for path in [str(outside), "../outside.npy", "escape.npy", "missing.npy"]:
                raw["elevation_npy"] = path
                with self.subTest(path=path), self.assertRaises(InvalidDataset):
                    validate(raw, dataset)
            raw["elevation_npy"] = "grid.npy"
            p = dataset/"grid.npy"
            for bad_data in [np.array([[0,1],[2,np.nan]]), np.array([[0,1],[2,100001]]),
                             np.array([[True,False],[True,False]]),
                             np.array([["a","b"],["c","d"]]), np.zeros((2,2,2)),
                             np.zeros((2,16386)), np.asfortranarray(np.zeros((3,4))),
                             np.array([["a","b"],["c","d"]], dtype=object)]:
                np.save(p, bad_data)
                with self.subTest(dtype=str(bad_data.dtype), shape=bad_data.shape), self.assertRaises(InvalidDataset):
                    validate(raw, dataset)
            # A shape beyond old JSON ceiling is accepted without loading everything.
            np.save(p, np.zeros((2,4097), dtype=np.int16))
            self.assertEqual(validate(raw, dataset)["elevation"].shape, (2,4097))
            raw["elevation_m"] = [[0,0],[0,0]]
            with self.assertRaises(InvalidDataset):
                validate(raw, dataset)

    def test_invalid_constant_in_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"schema":"dayz-terrain-v1","elevation_m":NaN}')
            with self.assertRaises(InvalidDataset):
                load(p)


class RenderTests(unittest.TestCase):
    def test_feature_index_matches_naive_intersections(self):
        data = validate(synthetic())
        features = data["polygons"] + data["roads"]
        features.append(("forest", [(0,0), (1,0), (1,1)], (0,0,1,1)))
        index = FeatureIndex(features)
        for bounds in [(-.1,-.1,.2,.2), (.4,.4,.6,.6), (.9,.9,1.1,1.1), (0,0,1,1)]:
            self.assertEqual(index.query(bounds), [f for f in features if intersects(f[2], bounds)])


    def test_render_256_xyz_and_labels(self):
        data = validate(synthetic())
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "tiles"
            manifest = render(data, output, 256, 2, quiet=True)
            self.assertEqual(manifest["tile_count"], 21)
            files = list((output/"tiles").glob("*/*/*.png"))
            self.assertEqual(len(files), 21)
            for path in files:
                with Image.open(path) as img:
                    self.assertEqual(img.size, (256, 256))
                    self.assertEqual(img.mode, "RGB")
            with Image.open(output/"tiles/1/1/0.png") as img:
                # The north-eastern water is rendered in the expected XYZ quadrant.
                self.assertEqual(img.getpixel((80, 120)), (69, 110, 128))
            self.assertEqual(json.loads((output/"places.json").read_text())["places"][0]["x"], .35)
            self.assertEqual(json.loads((output/"manifest.json").read_text())["scheme"], "xyz")
            with self.assertRaises(InvalidDataset):
                render(data, output, 256, 0, quiet=True)

    def test_render_512(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "tiles512"
            manifest = render(validate(synthetic()), output, 512, 0, quiet=True)
            self.assertEqual(manifest["tile_size"], 512)
            with Image.open(output/"tiles/0/0/0.png") as img:
                self.assertEqual(img.size, (512, 512))
                self.assertGreater(len(img.getcolors(512*512)), 16)


if __name__ == "__main__":
    unittest.main()
