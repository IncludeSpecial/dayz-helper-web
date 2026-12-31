"""Standard mission coordinates are NOT verified explicit seasonal positions."""
import hashlib
import importlib.util
import json
import os
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location("baseline", Path(__file__).with_name("build-seasonal-baseline-examples.py"))
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


class BaselineExamples(unittest.TestCase):
    def test_published_provenance_counts_and_source_metadata(self):
        raw = baseline.OUTPUT.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "03d67eaa7cd91a013be8e6f5c431fc7cfd7660983c9489bb0f5156d1b7394d67")
        d = json.loads(raw, parse_float=Decimal)
        self.assertEqual(d["schema"], "dayz-ce-seasonal-baseline-examples-v1")
        self.assertEqual(d["provenance"], baseline.PROVENANCE)
        self.assertEqual(d["sourceRevision"], baseline.explicit.REVISION)
        self.assertEqual(d["license"], "ADPL-SA")
        self.assertEqual(set(d["regions"]), {"chernarus", "livonia"})
        self.assertEqual((d["announcedStartDate"], d["announcedEndDate"]), ("2026-12-14", "2027-01-11"))
        for region, item in d["regions"].items():
            self.assertEqual(item["worldSize"], baseline.WORLD[region])
            for role, relative in zip(("standardMissionPositions", "seasonalEventDefinitions"), baseline.FILES[region]):
                meta = item["sourceFiles"][role]
                self.assertEqual(meta["sha256"], baseline.HASHES[relative])
                self.assertTrue(meta["url"].endswith(relative))
            for kind, event in item["events"].items():
                pairs = [(p["x"], p["z"]) for p in event["points"]]
                self.assertEqual((event["rawCount"], len(set(pairs))), baseline.EXPECTED[region][kind])
                self.assertEqual(len(pairs), len(set(pairs)))
                self.assertTrue(all(0 <= v <= item["worldSize"] for pair in pairs for v in pair))
        self.assertEqual(d["regions"]["chernarus"]["events"]["tree"]["points"][0], {"x": Decimal("6560.29"), "z": Decimal("2462.12")})
        self.assertEqual(d["regions"]["livonia"]["events"]["sleigh"]["points"][0], {"x": Decimal("11517.86"), "z": Decimal("6975.37")})
        # The old explicit asset remains distinct and byte-identical.
        old = baseline.explicit.OUTPUT.read_bytes()
        self.assertEqual(hashlib.sha256(old).hexdigest(), "dfd0741bc752cca0f64815a099acdd76d101251e2fc6a6ee53db1034a7b65d10")

    def test_reject_unknown_and_hash_mismatches(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                baseline.read_xml("unknown.xml", root)
            relative = next(iter(baseline.HASHES))
            wrong = root / relative
            wrong.parent.mkdir(parents=True)
            wrong.write_text("<root/>")
            with self.assertRaises(ValueError):
                baseline.read_xml(relative, root)

    @unittest.skipUnless(os.environ.get("DAYZ_CE_SEASONAL_BASELINE_SOURCE_DIR"), "Exact pinned standard mission and seasonal definition XML inputs not provided")
    def test_exact_pinned_source_regeneration_and_independent_position_equality(self):
        root = Path(os.environ["DAYZ_CE_SEASONAL_BASELINE_SOURCE_DIR"])
        data = json.loads(baseline.OUTPUT.read_bytes(), parse_float=Decimal)
        self.assertEqual(baseline.explicit.encode(baseline.build(root)), baseline.OUTPUT.read_bytes())
        for name, digest in baseline.HASHES.items():
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest)
        for region, (spawns_path, events_path) in baseline.FILES.items():
            spawns, definitions = ET.parse(root / spawns_path).getroot(), ET.parse(root / events_path).getroot()
            for kind, event in data["regions"][region]["events"].items():
                block = spawns.find(f"event[@name='{event['eventId']}']")
                raw = [(Decimal(p.attrib["x"]), Decimal(p.attrib["z"])) for p in block.findall("pos")]
                self.assertEqual(event["rawCount"], len(raw))
                self.assertEqual([(p["x"], p["z"]) for p in event["points"]], list(dict.fromkeys(raw)))
                definition = definitions.find(f"event[@name='{event['eventId']}']")
                self.assertEqual(definition.findtext("active"), "1")
                self.assertEqual(definition.findtext("position"), event["positionMode"])
                if (region, kind) == ("livonia", "sleigh"):
                    self.assertEqual(raw.count((Decimal("5968.4"), Decimal("8080.4"))), 2)

if __name__ == "__main__":
    unittest.main()
