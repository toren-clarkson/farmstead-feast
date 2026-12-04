import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,CNK,read_json,inventory
from ingredients import Ingredients

SHELF='minecraft:shelf_mushroom'


class MushroomTests(unittest.TestCase):
    def test_shared_mushroom_and_vegetable_domains_include_shelf(self):
        resolver=Ingredients(inventory()['merges'])
        self.assertIn(SHELF,resolver.tag('c:mushrooms'))
        self.assertIn(SHELF,resolver.tag('c:foods/vegetable'))
        self.assertEqual({'minecraft:red_mushroom'},resolver.resolve({'item':'minecraft:red_mushroom'}))

    def test_shelf_discovery_preserves_original_or_requirements_and_rewards(self):
        for group in ['mushroom','vegetable']:
            path=f'data/cnk/advancement/cookbook/any_{group}/item.json'
            original=read_json(CNK/'cnk'/path);current=read_json(ROOT/'build/data-pack'/path)
            self.assertEqual(original['rewards'],current['rewards'])
            self.assertIn(SHELF,current['requirements'][0])
            self.assertEqual([{'items':SHELF}],current['criteria'][SHELF]['conditions']['items'])
            for key,value in original['criteria'].items():self.assertEqual(value,current['criteria'][key])

    def test_camp_oven_accepts_shelf_in_both_cnk_and_fd_generic_recipes(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        rows={row['source_recipe']:row for row in manifest['camp_oven']}
        for source in ['cnk:mushroom_risotto','farmersdelight:cooking/bone_broth','farmersdelight:cooking/cabbage_rolls','farmersdelight:cooking/vegetable_noodles']:
            self.assertTrue(any(SHELF in group for group in rows[source]['ingredient_groups']),source)
        for source in ['farmersdelight:cooking/mushroom_rice','farmersdelight:cooking/mushroom_stew']:
            self.assertEqual([['minecraft:brown_mushroom'],['minecraft:red_mushroom']],rows[source]['ingredient_groups'][:2])
            self.assertFalse(any(SHELF in group for group in rows[source]['ingredient_groups']),source)
        self.assertEqual('minecraft:shelf_mushroom',manifest['items'][SHELF]['stack']['id'])
