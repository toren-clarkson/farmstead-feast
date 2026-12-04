import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json
from composting import LAYERS


class CompostingTests(unittest.TestCase):
    def test_source_chances_use_exact_native_providers_and_canonical_items(self):
        report=read_json(ROOT/'reports/food-integrations.json')['composting']
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(report['implemented'],manifest['compostables'])
        for target,chance in report['implemented'].items():
            self.assertEqual({'layers':LAYERS[chance]},manifest['items'][target]['stack']['components']['minecraft:compostable'])
        for target,chance in {'cnk:rice':.3,'cnk:noodles':.85,'cnk:tomato':.65,NS+':cabbage_leaf':.5,'cnk:apple_pie':1,NS+':cabbage_seeds':.3}.items():
            self.assertEqual(chance,report['implemented'][target])
        self.assertIn(NS+':brown_mushroom_colony',report['implemented'])
        from veggies_delight import compost_chances
        from dumplings_delight import compost_chances as dumpling_chances
        self.assertEqual(len(dumpling_chances())+len(compost_chances())+len(read_json(FD/'src/generated/resources/data/neoforge/data_maps/item/compostables.json')['values']),len(report['implemented'])+len(report['pending']))

    def test_old_inventory_refresh_only_sets_composting_and_recipe_results_agree(self):
        modifier=read_json(ROOT/f'build/data-pack/data/{NS}/item_modifier/composting/refresh.json')
        for entry in modifier['functions']:
            self.assertIn('minecraft:custom_data',entry['item_filter']['predicates'])
            self.assertEqual({'minecraft:compostable'},set(entry['on_pass']['on_fail']['components']))
        recipe=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/native/honey_cookie.json')
        self.assertEqual({'layers':'minecraft:compostable/medium_high'},recipe['result']['components']['minecraft:compostable'])
