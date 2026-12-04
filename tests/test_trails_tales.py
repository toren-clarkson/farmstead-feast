import math
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))


class TrailsAndTalesTests(unittest.TestCase):
    def test_asset_dependencies_cannot_escape_the_pack(self):
        from trails_tales import model
        with self.assertRaises(ValueError):
            model(None, 'trailandtales_delight:../../outside')

    def test_source_food_values_and_effects(self):
        from trails_tales import metadata
        foods = metadata()
        self.assertEqual((6, 7.2), (foods['fried_sniffer_egg']['nutrition'], foods['fried_sniffer_egg']['saturation']))
        self.assertEqual(6000, foods['stuffed_sniffer_egg']['consumer']['nourishment_ticks'])
        self.assertEqual(3, len(foods['golden_lantern_fruit']['effects']))
        self.assertEqual(2, foods['pitcher_taro']['effects'][0]['effects'][0]['amplifier'] + 1)

    def test_every_registered_item_has_an_explicit_scope_decision_and_acquisition(self):
        report = json.loads((ROOT / 'reports/food-integrations.json').read_text())['trails_tales']
        from trails_tales import JAVA
        registered = re.findall(r'ITEMS.register\("([a-z_]+)"', (JAVA / 'init/ModItem.java').read_text())
        self.assertEqual(set(registered), {row['source'].split(':')[1] for row in report['items']})
        known = {value for recipe in report['recipes'] for group in recipe['ingredient_groups'] for value in group if value.startswith(('minecraft:', 'cnk:'))}
        known.add('farmstead_feast:cabbage')
        for _ in range(len(report['available'])):
            for recipe in report['recipes']:
                if all(known.intersection(group) for group in recipe['ingredient_groups']):
                    known.add(recipe['canonical_output'])
            if 'farmstead_feast:lantern_fruit_seeds' in known:
                known.add('farmstead_feast:lantern_fruit')
            for feast in json.loads((ROOT / 'reports/food-integrations.json').read_text())['feasts']['definitions']:
                if feast['item'] in known:
                    known.update(feast['servings'])
                    known.update(feast['drops']['0'])
        self.assertFalse({'farmstead_feast:' + name for name in report['available']} - known)
        self.assertTrue(all(recipe['provenance'] in {'source_exact_after_canonical_mapping', 'source_recipe_adapted', 'user_authorized_missing_recipe'} for recipe in report['recipes']))

    def test_lantern_seed_keeps_the_actual_cnk_use_contract(self):
        from catalog import read_json, CNK
        source = read_json(CNK / 'cnk/data/cnk/loot_table/seeds/tomato_seeds.json')['pools'][0]['entries'][0]['modifier'][0]['components']
        built = read_json(ROOT / 'build/data-pack/data/farmstead_feast/loot_table/food/lantern_fruit_seeds.json')['pools'][0]['entries'][0]['modifier'][0]['components']
        for key in ['minecraft:consumable', 'minecraft:use_effects', 'minecraft:food', 'minecraft:villager_food', 'minecraft:compostable']:
            self.assertEqual(source[key], built.get(key), key)
        self.assertNotIn('!minecraft:consumable', built)

    def test_curd_counts_and_five_feast_states(self):
        report = json.loads((ROOT / 'reports/food-integrations.json').read_text())
        recipes = report['trails_tales']['recipes']
        curd = next(r for r in recipes if r['source_recipe'] == 'trailandtales_delight:cooking/curd_block')
        self.assertEqual([['minecraft:milk_bucket']] * 4, curd['ingredient_groups'][:4])
        self.assertEqual(600, curd['cooking_ticks'])
        names = {'cheese_wheel', 'cherry_cake', 'cherry_cheese_pie', 'cooked_sniffer_egg_block', 'stuffed_sniffer_egg_block'}
        feasts = [r for r in report['feasts']['definitions'] if r['source'] in names]
        self.assertEqual(names, {r['source'] for r in feasts})
        for feast in feasts:
            self.assertEqual(4, len(feast['servings']))
            self.assertEqual({'0', '1', '2', '3', '4'}, set(feast['models']))

    def test_no_free_bowls_from_cutting_stuffed_feasts(self):
        report = json.loads((ROOT / 'reports/food-integrations.json').read_text())['trails_tales']
        self.assertFalse(any(r['station'] == 'cutting_board' and r['canonical_output'].endswith(':stuffed_sniffer_egg') for r in report['recipes']))

    def test_canvas_plane_matches_native_text_at_all_sixteen_angles(self):
        source = (ROOT / 'plugin/src/main/java/io/farmsteadfeast/CanvasSigns.java').read_text()
        expression = re.search(r'display.setRotation\((180[+-]yaw),0\)', source).group(1)
        for yaw in range(0, 360, 45):
            for offset in (0, 22.5):
                native = yaw + offset
                display = 180 + native if expression == '180+yaw' else 180 - native
                # Display renderer rotates by -entityYaw then the item renderer by pi.
                actual = math.radians(-display + 180)
                expected = math.radians(-native)
                self.assertAlmostEqual(math.cos(actual - expected), 1,
                                       msg=f'Canvas front and native text disagree at {native} degrees')
