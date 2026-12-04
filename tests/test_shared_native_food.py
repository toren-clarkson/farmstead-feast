import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,generated_resources,read_json,inventory
from ingredients import Ingredients
from book_layout import bitmap_advance


class SharedNativeFoodTests(unittest.TestCase):
    def test_real_cnk_native_recipe_outputs_are_canonical_items(self):
        self.assertEqual('cnk:fried_egg',inventory()['merges']['fried_egg']['target'])
        self.assertFalse((ROOT/f'build/data-pack/data/{NS}/loot_table/food/fried_egg.json').exists())
        result=read_json(ROOT/'build/data-pack/data/cnk/recipe/fried_egg/smelt.json')['result']
        self.assertEqual('minecraft:baked_potato',result['id'])
        self.assertEqual('cnk:fried_egg',result['components']['minecraft:item_model'])
    def test_shared_preparations_preserve_source_quantities_and_charge_containers(self):
        report=read_json(ROOT/'reports/food-integrations.json')['shared_food']
        self.assertEqual(8,len(report['implemented']))
        resolver=Ingredients(inventory()['merges'])
        sources=generated_resources('recipe')
        for row in report['implemented']:
            source=read_json(sources[row['source_recipe']])
            expected=[sorted(resolver.resolve(v)) for v in source['ingredients']]+[[row['serving_container']]]
            self.assertEqual(expected,row['accepted_ingredients'])
            self.assertEqual(source.get('cookingtime',200),row['cooking_ticks'])
            name=row['canonical_output'].split(':')[1]
            wrapper=read_json(ROOT/f'build/data-pack/data/{NS}/loot_table/shared_food/{name}.json')['pools'][0]['entries'][0]
            self.assertEqual('cnk:food/'+name,wrapper['value'])
            self.assertEqual({'id':row['serving_container'],'count':1},wrapper['modifier'][0]['components']['minecraft:use_remainder'])
        self.assertTrue(any('stuffed_pumpkin_block' in r['source_recipe'] for r in report['pending']))

    def test_native_routes_never_match_shared_custom_item_carriers(self):
        report=read_json(ROOT/'reports/food-integrations.json')['native_food']
        self.assertEqual(7,len(report['implemented']))
        sources=generated_resources('recipe')
        for row in report['implemented']:
            namespace,path=row['recipe'].split(':',1)
            built=read_json(ROOT/f'build/data-pack/data/{namespace}/recipe/{path}.json')
            text=json.dumps(built.get('ingredients',built.get('ingredient')))
            self.assertNotIn('poisonous_potato',text)
            if 'station' in row:
                source=read_json(sources[row['source_recipe']])
                self.assertEqual(source['type'],built['type'])
                self.assertEqual(source['cookingtime']*(2 if row['station']=='smoker' else 1),built['cookingtime'])
                self.assertEqual(source['experience'],built['experience'])
                self.assertIn('minecraft:egg',built['ingredient'])
                self.assertEqual('cnk:fried_egg',built['result']['components']['minecraft:item_model'])

    def test_native_unlocks_retain_original_inventory_conditions_and_requirements(self):
        sources=generated_resources('advancement')
        report=read_json(ROOT/'reports/food-integrations.json')['native_food']
        for row in report['implemented']:
            original=next(read_json(p) for p in sources.values() if row['source_recipe'] in read_json(p).get('rewards',{}).get('recipes',[]))
            built=read_json(ROOT/f'build/data-pack/data/{NS}/advancement/recipes/native/{row["source_recipe"].split(":")[1]}.json')
            self.assertEqual(original['requirements'],built['requirements'])
            self.assertEqual([row['recipe']],built['rewards']['recipes'])
            for name,criterion in original['criteria'].items():
                if criterion['trigger']=='minecraft:inventory_changed':self.assertEqual(criterion,built['criteria'][name])

    def test_heating_art_preserves_original_station_advance(self):
        assets=ROOT/'build/resource-pack/assets'
        font=read_json(assets/f'{NS}/font/icons.json')
        advances={c:v for p in font['providers'] if p['type']=='space' for c,v in p['advances'].items()}
        language=read_json(assets/f'{NS}/lang/en_us.json')
        for station in ['furnace','smoker','campfire']:
            icon,pad=language['book.cnk.'+station]
            provider=next(p for p in font['providers'] if icon in ''.join(p.get('chars',[])))
            self.assertEqual(65,bitmap_advance(provider,icon,assets)+advances[pad])
