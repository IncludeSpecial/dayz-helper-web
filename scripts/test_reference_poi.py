"""Regression tests for the pinned licensed POI subset."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location("references",Path(__file__).with_name("build-reference-poi.py"))
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
DATA=Path(__file__).resolve().parents[1]/"public/maps/references"

class ReferenceTests(unittest.TestCase):
    def test_select_known_world_not_sample(self):
        raw='console_positions_samplemap={{name="Test",pos="1 2 3"}}\nconsole_positions_sakhal={{name="Volcano",pos="100 20 300"},{name="Testing Island",pos="2 3 4"},{name="Cute-Island",pos="4 5 6"}}'
        self.assertEqual(module.references(raw,"sakhal",15360),[dict(id="reference-1",label="Volcano",x=100,y=20,z=300)])
        self.assertEqual(module.references(raw,"nasdara",16384),[])
    def test_no_interior_or_examples(self):
        labels=["HWTunnel_EastEntrance_Outter","HWTunnel_WestEntrance_Tunnel_Outter2","bunker_basement_outter_0004","RadioBunker_Outter_Example","bunker_basement_outter_example","HWTunnel_EastSection_Inner","HWTunnel_EastEntrance_RefugeShelter_Outter","HWTunnel_EastEntrance_Connector_Outter",""]
        self.assertEqual([x for x in labels if module.selected_trigger("nasdara",x)],labels[:3])
        self.assertTrue(module.selected_trigger("sakhal","warheadstorage-facility-entrance-outside"))
        self.assertFalse(module.selected_trigger("sakhal","warheadstorage-facility-entrance"))
        self.assertFalse(module.selected_trigger("enoch","Entrance"))
    def test_bounds_and_types(self):
        for coord in [(-1,0,10),(30,0,11),(0,float("nan"),1),(True,1,1),(1,2)]:
            with self.assertRaises(ValueError): module.point("label",coord,20,"id")
        self.assertEqual(module.point("label",(20,-4,0),20,"id")["y"],-4)
    def test_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/"profile_fixed.cfg").write_text("wrong")
            with self.assertRaises(ValueError): module.read_source("profile_fixed.cfg","",p)
    def test_generated_manifest(self):
        meta=json.loads((DATA/"manifest.json").read_text())
        self.assertEqual(meta["sources"]["reference"]["license"],"DPL")
        self.assertEqual(meta["sources"]["underground"]["license"],"ADPL-SA")
        self.assertEqual(meta["sources"]["reference"]["revision"],module.SCRIPT_REV)
        self.assertEqual(meta["sources"]["underground"]["revision"],module.CE_REV)
        expected={"chernarus":(24,0),"livonia":(21,0),"sakhal":(14,3),"nasdara":(0,32)}
        for region,(world,size) in module.REGIONS.items():
            for kind,n in zip(("reference","underground"),expected[region]):
                filename=f"{region}-{kind}.json"
                self.assertEqual(meta["regions"][region][kind],"/maps/references/"+filename)
                data=json.loads((DATA/filename).read_text())
                self.assertEqual((data["schema"],data["region"],data["kind"]),(1,region,kind))
                self.assertEqual(len(data["points"]),n)
                self.assertEqual(len({p["id"] for p in data["points"]}),n)
                for p in data["points"]:
                    self.assertEqual(module.point(p["label"],(p["x"],p["y"],p["z"]),size,p["id"]),p)
                    if kind=="underground": self.assertTrue(module.selected_trigger(world,p["label"]))
                    else: self.assertNotIn(p["label"],module.EXCLUDED.get(world,set()))
        self.assertEqual(json.loads((DATA/"sakhal-reference.json").read_text())["points"][0],
                         dict(id="reference-1",label="Volcano",x=10027.62,y=557.06,z=12094.57))
if __name__=="__main__": unittest.main()
