#!/usr/bin/env python3
"""Unit tests; --source-dir equivalent via DAYZ_CRAFT_SOURCE_DIR verifies canonical bundle."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
G = runpy.run_path(str(ROOT / 'scripts/build-craft-recipes.py'))

class CraftBundleTests(unittest.TestCase):
    def test_parser_ignores_comments(self):
        result = G['parse_recipe']('''
           class Example extends RecipeBase {
             // InsertIngredient(0,"Ignored");
             InsertIngredientEx(0, "Rag", "Tag");
             /* AddResult("Ignored"); */
             InsertIngredient(1,"SewingKit");
             AddResult("Armband_White");
           }
        ''')
        self.assertEqual(result, ('Example', {0:{'Rag'},1:{'SewingKit'}}, ['Armband_White']))

    def test_bundle_contract(self):
        data = json.loads((ROOT/'data/craft-recipes.json').read_text())
        self.assertEqual(data['schema'], 'dayz-craft-recipes-v1')
        self.assertEqual(data['gameBuild'], '1.30.164484')
        self.assertEqual(data['scriptRevision'], '128487')
        self.assertEqual(data['sourceRevision'], G['REVISION'])
        self.assertEqual(data['license'], 'DPL')
        rows = data['recipes']
        self.assertEqual(len(rows), len(G['ROWS']))
        self.assertEqual({r['category'] for r in rows}, {'food','equipment','medical','tools','repair'})
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        for r in rows:
            self.assertEqual(len(r['ingredients']), 2)
            self.assertIn(G['REVISION'], r['sourceUrl'])
            self.assertTrue(all(i['classes'] and i['label'] for i in r['ingredients']))
            if not r['results']: self.assertTrue(r['notes'])
        # Guard intentionally reviewed whitelist: no disabled/unregistered recipes, weapons,
        # ammo, explosives, or weapon-related attachments.
        classes = [c for r in rows for i in r['ingredients'] for c in i['classes']]
        classes += [i['className'] for r in rows for i in r['results']]
        for bad in ('weapon','bayonet','ammo','grenade','explosive','suppressor','magazine','rifle','pistol','arrow','spear','sword','bow'):
            self.assertFalse(any(bad in c.lower() for c in classes), bad)
        self.assertNotIn('cleanrags', {r['id'] for r in rows})
        self.assertNotIn('repaireyepatch', {r['id'] for r in rows})
        self.assertTrue(any('случайно' in n for n in next(r for r in rows if r['id']=='cutouttomatoseeds')['notes']))

    def test_unreviewed_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            first = next(iter(G['HASHES']))
            (Path(d)/(first+'.c')).write_bytes(b'unreviewed')
            with self.assertRaisesRegex(ValueError, 'Unreviewed source revision'):
                G['build'](Path(d))

    @unittest.skipUnless(os.environ.get('DAYZ_CRAFT_SOURCE_DIR'), 'optional official source verification')
    def test_exact_reproducibility(self):
        built = G['build'](Path(os.environ['DAYZ_CRAFT_SOURCE_DIR']))
        committed = json.loads((ROOT/'data/craft-recipes.json').read_text())
        self.assertEqual(built, committed)

if __name__ == '__main__':
    unittest.main()
