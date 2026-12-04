import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,FD,read_json


class RiceTests(unittest.TestCase):
    def test_source_processing_and_bale_preparation_states(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');report=read_json(ROOT/'reports/food-integrations.json')
        rows={r['source_recipe']:r for r in manifest['recipes']}
        self.assertEqual('cnk:rice',rows['farmersdelight:rice']['canonical_output'])
        self.assertEqual([[NS+':rice_panicle']],rows['farmersdelight:rice']['ingredient_groups'])
        self.assertEqual(9,rows['farmersdelight:rice_panicle']['quantity'])
        self.assertEqual([[NS+':rice_bale']],rows['farmersdelight:rice_panicle']['ingredient_groups'])
        cut=next(r for r in report['materials']['implemented'] if r['source_recipe']=='farmersdelight:cutting/rice_panicle')
        self.assertEqual([{'item':'cnk:rice','count':1,'chance':1},{'item':NS+':straw','count':1,'chance':1}],cut['outputs'])
        self.assertIn(NS+':rice_bale',rows['farmersdelight:horse_feed']['ingredient_groups'][0])
        self.assertIn('minecraft:hay_block',rows['farmersdelight:horse_feed']['ingredient_groups'][0])
        self.assertEqual(read_json(FD/'src/generated/resources/assets/farmersdelight/blockstates/rice_bale.json')['variants'],manifest['rice_bale'])
        self.assertEqual((FD/'src/main/resources/assets/farmersdelight/textures/item/rice_panicle.png').read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures/item/rice_panicle.png').read_bytes())

    def test_canonical_seed_pool_and_quantities_are_retained(self):
        source=read_json(ROOT/'full repos/crop-and-kettle/cnk/data/cnk/loot_table/drops/crop/rice/break.json')
        actual=read_json(ROOT/'build/data-pack/data/cnk/loot_table/drops/crop/rice/break.json')
        self.assertEqual(source['pools'][0],actual['pools'][0])
        choices=actual['pools'][1]['entries'][0]['children']
        self.assertEqual(['cnk:food/rice',NS+':materials/rice_panicle'],[e['value'] for e in choices])
        self.assertTrue(all(e['modifier']==source['pools'][1]['entries'][0]['modifier'] for e in choices))
