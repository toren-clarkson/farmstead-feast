import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json
from baskets import NAMES

class BasketAssets(unittest.TestCase):
    def test_both_baskets_keep_source_models_fuel_and_reclaim_recipes(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');rows={row['source_recipe']:row for row in manifest['recipes']};materials=read_json(ROOT/'reports/food-integrations.json')['materials']['implemented']
        for name in NAMES:
            self.assertIn('farmersdelight:'+name,rows)
            self.assertEqual(300,manifest['items'][NS+':'+name]['stack']['components']['minecraft:cooking_fuel']['burn_time'])
            source=read_json(FD/f'src/generated/resources/assets/farmersdelight/models/block/{name}.json');actual=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/{name}.json')
            self.assertEqual({key:value.replace('farmersdelight:',NS+':') for key,value in source['textures'].items()},actual['textures'])
            route=next(row for row in materials if row['source_recipe']=='farmersdelight:cutting/'+name)
            self.assertEqual('axe',route['tool']);self.assertEqual({'item':NS+':canvas','count':1,'chance':1},route['outputs'][0])
        original=read_json(FD/'src/main/resources/assets/farmersdelight/models/block/template_basket.json');actual=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/template_basket.json')
        self.assertEqual(original['elements'],actual['elements'])
