import hashlib,json,os,unittest,copy
from pathlib import Path
from collections import Counter
from ce_named_events import enrich_points,REV,COUNTS,BUILDINGS,event_alias
BASE=Path(__file__).resolve().parents[1]/"public/maps/data"
class NamedEvents(unittest.TestCase):
    def test_bundle(self):
        raw=(BASE/"chernarus.json").read_bytes()
        data=json.loads(raw)
        pts=data["points"]; comp=json.loads((BASE/"chernarus-compatibility.json").read_bytes())
        self.assertEqual(len(pts),22535)
        # Removing only the two display fields must recover the exact #7 source
        # map bytes: every original sourceIndex, coordinate, class, category and
        # event stays unchanged. Update this baseline only with a CE revision.
        baseline={**data,"points":[{k:v for k,v in p.items() if k not in {"displayLabel","eventGroup"}} for p in pts]}
        baseline_raw=(json.dumps(baseline,ensure_ascii=False,separators=(",",":"))+"\n").encode()
        self.assertEqual(hashlib.sha256(baseline_raw).hexdigest(),"d7e8be66e73d92fd55063c2e833ee173354769262ee57a3a172ffe7989e16351")
        self.assertEqual(comp["pointDataSha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(comp["pointCount"],len(pts))
        events=[p for p in pts if "eventGroup" in p]
        self.assertEqual(Counter(p["detail"] for p in events),COUNTS)
        self.assertEqual(len(set(p["eventGroup"] for p in events)),83)
        self.assertEqual(len({(p["detail"],p["x"],p["z"]) for p in events}),83)
        for group in ["Train_Accident_Rify","Abandoned_Sinystok","Traffic_Topolniki","Supply_GreenMountain"]:
            self.assertEqual(sum(p["eventGroup"]==group for p in events),1)
        p=next(p for p in events if p["eventGroup"]=="Train_Accident_Solnichniy")
        self.assertEqual((p["x"],p["z"]),(13213.5,6894.0))
        self.assertIn("Солнечный",p["displayLabel"])
        for p in pts:
            if p["label"] in BUILDINGS:
                self.assertEqual(p["displayLabel"],BUILDINGS[p["label"]])
    @unittest.skipUnless(os.environ.get("CE_SOURCE_DIR"),"optional source verification")
    def test_repro(self):
        pts=json.loads((BASE/"chernarus.json").read_bytes())["points"]
        baseline=[{k:v for k,v in p.items() if k not in {"displayLabel","eventGroup"}} for p in pts]
        enriched=copy.deepcopy(baseline)
        enrich_points(enriched,Path(os.environ["CE_SOURCE_DIR"]))
        self.assertEqual(enriched,pts)
        # A second enrichment is idempotent.
        enrich_points(enriched,Path(os.environ["CE_SOURCE_DIR"]))
        self.assertEqual(enriched,pts)
    def test_unknown_alias_rejected(self):
        with self.assertRaises(ValueError): event_alias("Train_Unknown_Unreviewed")
if __name__=="__main__":unittest.main()
