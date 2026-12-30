"""Offline regression and opt-in exact CE source verification for Christmas data."""
from decimal import Decimal
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location("seasonal", Path(__file__).with_name("build-seasonal-events.py"))
seasonal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seasonal)


class SeasonalTests(unittest.TestCase):
    def fixture(self):
        events = ET.fromstring("""<events>
            <event name="StaticChristmasTree"><active>1</active><position>uniform</position></event>
            <event name="StaticSantaCrash"><active>1</active><position>fixed</position></event>
            <event name="Other"><active>1</active><position>fixed</position></event>
        </events>""")
        positions = ET.fromstring("""<eventposdef>
            <event name="StaticChristmasTree"><pos x="1.25" z="2.000001"/><pos x="1.250" z="2.000001"/></event>
            <event name="StaticSantaCrash"><zone r="45"/><pos x="5" z="6" a="20"/></event>
            <event name="Other"><pos x="7" z="8"/></event>
        </eventposdef>""")
        return positions, events

    def test_extract_exact_unique_coordinates(self):
        spawns, events = self.fixture()
        self.assertEqual(seasonal.extract(spawns, events, "tree", 10), [{"x": 1.25, "z": 2.000001}])
        self.assertEqual(seasonal.extract(spawns, events, "sleigh", 10), [{"x": 5., "z": 6.}])

    def test_reject_inactive_wrong_mode_or_duplicate_event(self):
        for path, replacement in (("active", "0"), ("position", "fixed")):
            spawns, events = self.fixture()
            events[0].find(path).text = replacement
            with self.assertRaises(ValueError):
                seasonal.extract(spawns, events, "tree", 10)
        spawns, events = self.fixture()
        events.append(events[0])
        with self.assertRaises(ValueError):
            seasonal.extract(spawns, events, "tree", 10)

    def test_reject_bad_coordinates(self):
        for text in (None, "", "bad", "NaN", "Infinity", "-0.01", "10.01"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                seasonal.coordinate(text, 10)
        self.assertEqual(seasonal.coordinate("0", 10), 0)
        self.assertEqual(seasonal.coordinate("10", 10), 10)

    def test_reject_unpinned_or_modified_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValueError):
                seasonal.read_xml("unknown.xml", root)
            relative = next(iter(seasonal.HASHES))
            (root / relative).parent.mkdir(parents=True)
            (root / relative).write_text("<eventposdef/>")
            with self.assertRaisesRegex(ValueError, "SHA256"):
                seasonal.read_xml(relative, root)

    def test_committed_payload_shape_and_counts(self):
        data = json.loads(seasonal.OUTPUT.read_bytes(), parse_float=Decimal)
        self.assertEqual(data["schema"], "dayz-ce-seasonal-events-v1")
        self.assertEqual(data["edition"], "christmas-2026")
        self.assertEqual(data["announcedStartDate"], "2026-12-14")
        self.assertEqual(data["announcedEndDate"], "2027-01-11")
        self.assertEqual(data["announcementUrl"], seasonal.ANNOUNCEMENT)
        self.assertEqual(data["sourceRevision"], seasonal.REVISION)
        self.assertEqual(data["license"], "ADPL-SA")
        self.assertEqual(data["licenseUrl"], seasonal.LICENSE_URL)
        self.assertEqual(set(data["regions"]), {"sakhal", "nasdara"})
        count = 0
        for region, item in data["regions"].items():
            self.assertEqual(item["worldSize"], seasonal.WORLD[region])
            self.assertEqual(set(item["events"]), {"tree", "sleigh"})
            for filename, meta in item["sourceFiles"].items():
                self.assertEqual(meta["sha256"], seasonal.HASHES[f"ChristmasOffline.{region}/{filename}"])
            for kind, event in item["events"].items():
                self.assertEqual((event["eventId"], event["positionMode"]), seasonal.EVENTS[kind])
                pairs = [(point["x"], point["z"]) for point in event["points"]]
                self.assertEqual(len(pairs), seasonal.EXPECTED[region][kind])
                self.assertEqual(len(set(pairs)), len(pairs))
                self.assertTrue(all(0 <= v <= item["worldSize"] for p in pairs for v in p))
                count += len(pairs)
        self.assertEqual(count, 171)

    @unittest.skipUnless(os.environ.get("DAYZ_CE_SEASONAL_SOURCE_DIR"), "Exact pinned XML inputs not provided")
    def test_exact_pinned_source_regeneration_and_independent_position_equality(self):
        root = Path(os.environ["DAYZ_CE_SEASONAL_SOURCE_DIR"])
        raw = seasonal.OUTPUT.read_bytes()
        self.assertEqual(seasonal.encode(seasonal.build(root)), raw)
        data = json.loads(raw, parse_float=Decimal)
        for name, digest in seasonal.HASHES.items():
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest)
        for region, item in data["regions"].items():
            directory = root / f"ChristmasOffline.{region}"
            source = ET.parse(directory / "cfgeventspawns.xml").getroot()
            definitions = ET.parse(directory / "db/events.xml").getroot()
            for kind, event in item["events"].items():
                expected = [(Decimal(p.attrib["x"]), Decimal(p.attrib["z"]))
                            for candidate in source if candidate.attrib.get("name") == event["eventId"]
                            for p in candidate if p.tag == "pos"]
                observed = [(p["x"], p["z"]) for p in event["points"]]
                self.assertEqual(observed, expected)
                definition = definitions.find(f"event[@name='{event['eventId']}']")
                self.assertEqual(definition.findtext("active"), "1")
                self.assertEqual(definition.findtext("position"), event["positionMode"])


if __name__ == "__main__":
    unittest.main()
