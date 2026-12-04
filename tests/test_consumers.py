import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,FD,read_json,inventory
from food_content import food_metadata
from consumer_items import consumer_specs


class ConsumerTests(unittest.TestCase):
    def test_nourishment_uses_source_durations_and_no_saturation_commands(self):
        metadata=food_metadata();specs=consumer_specs(inventory()['merges'])
        self.assertEqual(3600,specs[NS+':onion_soup']['nourishment_ticks'])
        self.assertEqual(600,specs[NS+':cooked_rice']['nourishment_ticks'])
        self.assertEqual(1200,specs['cnk:stock']['nourishment_ticks'])
        self.assertEqual(6000,specs['minecraft:rabbit_stew']['nourishment_ticks'])
        effects=ROOT/f'build/data-pack/data/{NS}/function/effects'
        self.assertTrue(effects.exists())
        self.assertFalse(any('effect give' in p.read_text() for p in effects.glob('*.mcfunction')))

    def test_drinks_without_food_values_and_zero_nutrition_effects_are_preserved(self):
        metadata=food_metadata()
        self.assertFalse(metadata['melon_juice']['has_food'])
        self.assertEqual('minecraft:absorption',metadata['apple_cider']['effects'][0]['effects'][0]['id'])
        stack=read_json(ROOT/f'build/data-pack/data/{NS}/loot_table/food/melon_juice.json')['pools'][0]['entries'][0]['modifier'][0]['components']
        self.assertIn('!minecraft:food',stack)
        self.assertEqual('minecraft:glass_bottle',stack['minecraft:use_remainder']['id'])
        self.assertEqual('drink',stack['minecraft:consumable']['animation'])

    def test_horse_feed_hay_and_rice_bale_routes_are_complete(self):
        source=read_json(FD/'src/generated/resources/data/farmersdelight/recipe/horse_feed.json')
        output=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/horse_feed.json')
        self.assertEqual(['minecraft:hay_block','minecraft:apple','minecraft:apple','minecraft:golden_carrot'],output['ingredients'])
        self.assertEqual(source['result']['count'],output['result']['count'])
        self.assertEqual(16,output['result']['components']['minecraft:max_stack_size'])
        self.assertIn('!minecraft:food',output['result']['components'])
        report=read_json(ROOT/'reports/food-integrations.json')['consumer_effects']
        self.assertEqual('implemented',report['recipes'][0]['status'])
        self.assertEqual([],report['recipes'][0]['remaining'])
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(read_json(FD/'src/generated/resources/data/farmersdelight/tags/entity_type/horse_feed_users.json')['values'],manifest['horse_feed_users'])

    def test_nourishment_advancement_uses_original_wording_and_companion_hook(self):
        page=read_json(ROOT/f'build/data-pack/data/{NS}/advancement/main/eat_nourishing_food.json')
        self.assertEqual('minecraft:impossible',page['criteria']['nourishment']['trigger'])
        self.assertEqual('advancements.farmstead_feast.eat_nourishing_food.title',page['display']['title']['translate'])

    def test_native_results_preserve_source_food_tooltips_and_brand_once(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        for name in ['dog_food','onion_soup','horse_feed','melon_juice']:
            lore=manifest['items'][NS+':'+name]['stack']['components']['minecraft:lore']
            self.assertEqual(1,sum(line.get('translate')==NS+'.tooltip' for line in lore),name)
        lore=manifest['items'][NS+':dog_food']['stack']['components']['minecraft:lore']
        self.assertTrue(any(line.get('translate')==f'tooltip.{NS}.dog_food.when_feeding' for line in lore))
        lore=manifest['items'][NS+':onion_soup']['stack']['components']['minecraft:lore']
        self.assertTrue(any(any(part.get('translate')==f'effect.{NS}.nourishment' for part in line.get('extra',[])) for line in lore))
        stew=manifest['items'][NS+':chicken_soup']['stack']['components']['minecraft:lore']
        self.assertTrue(any(any(part.get('translate')==f'effect.{NS}.nourishment' for part in line.get('extra',[])) for line in stew))
