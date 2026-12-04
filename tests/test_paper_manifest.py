import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,generated_resources,inventory,NS
from ingredients import Ingredients


class PaperManifestTests(unittest.TestCase):
    def test_native_definitions_preserve_every_source_input_and_output_count(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        sources=generated_resources('recipe');resolver=Ingredients(inventory()['merges'])
        self.assertGreaterEqual(len(manifest['recipes']),50)
        self.assertEqual(len(manifest['recipes']),len({r['recipe'] for r in manifest['recipes']}))
        ordinary=[r for r in manifest['recipes'] if not r.get('keep_water')]
        self.assertEqual(len(ordinary),len({r['source_recipe'] for r in ordinary}))
        for row in manifest['recipes']:
            if row['source_recipe'].startswith('minecraft:suspicious_stew_from_wild_'):
                from wild_plants import STEW
                from ingredients import MUSHROOMS
                name=row['source_recipe'].removeprefix('minecraft:suspicious_stew_from_')
                effect,duration=STEW[name]
                self.assertEqual([['minecraft:bowl'],sorted(MUSHROOMS),sorted(MUSHROOMS),[NS+':'+name]],row['ingredient_groups'])
                self.assertEqual([{'id':'minecraft:'+effect,'duration':duration}],row['stack']['components']['minecraft:suspicious_stew_effects'])
                self.assertEqual('suspicious_stew',row['group'])
                for group in row['ingredient_groups']:
                    for item in group:self.assertIn(item,manifest['items'])
                continue
            if row['source_recipe'].startswith(('farmstead_feast:trails_tales/', 'trailandtales_delight:', 'nethersdelight:', 'moredelight:', 'ends_delight:', 'barbequesdelight:', 'vintagedelight:', 'veggiesdelight:', 'dumplings_delight:', 'farmstead_feast:vintage_delight/')):
                expansion='dumplings_delight' if row['source_recipe'].startswith('dumplings_delight:') else 'veggies_delight' if row['source_recipe'].startswith('veggiesdelight:') else 'vintage_delight' if row['source_recipe'].startswith(('vintagedelight:','farmstead_feast:vintage_delight/')) else 'barbeques_delight' if row['source_recipe'].startswith('barbequesdelight:') else 'ends_delight' if row['source_recipe'].startswith('ends_delight:') else 'moredelight' if row['source_recipe'].startswith('moredelight:') else 'nethers_delight' if row['source_recipe'].startswith('nethersdelight:') else 'trails_tales'
                imported=read_json(ROOT/'reports/food-integrations.json')[expansion]['recipes']
                definition=next(r for r in imported if r['source_recipe']==row['source_recipe'])
                for key in ['canonical_output','ingredient_groups','quantity']:
                    self.assertEqual(definition[key],row[key])
                continue
            source=read_json(sources[row['source_recipe']])
            if row.get('keep_water'):
                self.assertEqual('farmersdelight:dough',source['type'])
                self.assertEqual('farmersdelight:wheat_dough_from_water',row['source_recipe'])
                continue
            raw=source['ingredients'] if 'ingredients' in source else list(source['key'].values()) if 'key' in source else [source['ingredient']]
            self.assertEqual([sorted(resolver.resolve(v)) for v in raw],row['ingredient_groups'],row['source_recipe'])
            self.assertEqual(source['result'].get('count',1),row['quantity'])
            self.assertEqual(source['type'],row['type'])
            if 'cookingtime' in source:
                self.assertEqual(source['cookingtime'],row['cooking_ticks'])
                self.assertEqual(source['experience'],row['experience'])
            else:self.assertEqual(source.get('pattern'),row.get('pattern'))
            for group in row['ingredient_groups']:
                for item in group:self.assertIn(item,manifest['items'])
            self.assertIn(row['canonical_output'],manifest['items'])

    def test_custom_ingredients_have_identity_predicates_and_source_unlocks(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        for identifier,row in manifest['items'].items():
            if identifier.startswith('minecraft:'):continue
            self.assertTrue(row['selector'],identifier)
            self.assertTrue(row['model'],identifier)
        for row in manifest['recipes']:
            path=row['recipe'].split(':')[1].removeprefix('paper/')
            if row.get('special_always_known'):
                self.assertEqual({},row['discovery']['criteria'])
                self.assertFalse((ROOT/f'build/data-pack/data/{NS}/advancement/recipes/paper/{path}.json').exists())
                continue
            source=read_json(ROOT/f'build/data-pack/data/{NS}/advancement/recipes/paper/{path}.json')
            self.assertFalse(source.get('rewards',{}).get('recipes'))
            self.assertTrue(any(c['trigger']=='minecraft:impossible' for c in source['criteria'].values()))
            self.assertTrue(all(source['requirements']))
