import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json
class WaterDoughTests(unittest.TestCase):
    def test_source_slot_rules_and_reusable_water(self):
        rows=[r for r in read_json(ROOT/'plugin/src/main/resources/recipes.json')['recipes'] if r.get('keep_water') and r['canonical_output']=='cnk:dough']
        self.assertEqual(8,len(rows))
        for buckets,row in enumerate(rows,1):
            self.assertEqual([['minecraft:wheat']]+[['minecraft:water_bucket']]*buckets,row['ingredient_groups'])
            self.assertEqual('cnk:dough',row['canonical_output']);self.assertEqual(1,row['quantity'])
            self.assertEqual('farmersdelight:wheat_dough_from_water',row['source_recipe'])
            self.assertTrue(row['special_always_known'])

    def test_egg_and_water_dough_share_native_recipe_group(self):
        recipe=read_json(ROOT/'build/data-pack/data/farmstead_feast/recipe/native/wheat_dough_from_egg.json')
        self.assertEqual('farmstead_feast:cnk/dough',recipe['group'])
