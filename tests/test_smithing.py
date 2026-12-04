import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,read_json


class SmithingTests(unittest.TestCase):
    def test_source_smithing_reuses_canonical_knives_and_original_inputs(self):
        original=read_json(FD/'src/generated/resources/data/farmersdelight/recipe/netherite_knife_smithing.json')
        route=read_json(ROOT/'reports/food-integrations.json')['basic_tools']['smithing'][0]
        self.assertEqual(original['template']['item'],route['template'])
        self.assertEqual(original['addition']['item'],route['addition'])
        self.assertEqual('cnk:diamond_knife',route['base'])
        self.assertEqual('cnk:netherite_knife',route['canonical_output'])
        self.assertEqual(original['result']['count'],route['quantity'])
        items=read_json(ROOT/'plugin/src/main/resources/recipes.json')['items']
        self.assertEqual('minecraft:diamond_sword',items[route['base']]['stack']['id'])
        result=items[route['canonical_output']]['stack']
        self.assertEqual('minecraft:netherite_sword',result['id'])
        self.assertEqual(3660,result['components']['minecraft:max_damage'])
        self.assertTrue(result['components']['minecraft:custom_data']['cnk']['netherite'])
