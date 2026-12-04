import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

class MoreDelightTests(unittest.TestCase):
    def test_source_food_properties(self):
        from more_delight import metadata,available_names
        foods=metadata()
        self.assertEqual(31,len(available_names()))
        self.assertEqual((14,22.4,3600),(foods['cooked_rice_with_beef']['nutrition'],foods['cooked_rice_with_beef']['saturation'],foods['cooked_rice_with_beef']['nourishment_ticks']))
        self.assertEqual(.8,foods['toast']['consume_seconds'])
        self.assertEqual(100,foods['chicken_salad']['effects'][0]['effects'][0]['duration'])
        self.assertEqual('minecraft:bowl',foods['mashed_potatoes']['remainder'])
        self.assertIsNone(foods['omelette']['remainder'])

    def test_every_source_item_and_recipe_has_an_explicit_disposition(self):
        from more_delight import registered,recipe_sources,SOURCE
        report=json.loads((ROOT/'reports/food-integrations.json').read_text())['moredelight']
        self.assertEqual(set(registered()),{r['source'].split(':')[1] for r in report['items']})
        accounted={r['source_file'] for r in report['recipes']}|{r['source'] for r in report['excluded_recipes']}
        self.assertEqual({str(p.relative_to(SOURCE)) for p,r in recipe_sources().values()},accounted)
        self.assertTrue(all(r['provenance']=='source_exact_after_canonical_mapping' for r in report['recipes']))

    def test_source_ingredients_quantities_patterns_and_times(self):
        from more_delight import SOURCE,Resolver,ALIASES,target
        resolver=Resolver(ALIASES)
        for row in json.loads((ROOT/'reports/food-integrations.json').read_text())['moredelight']['recipes']:
            source=json.loads((SOURCE/row['source_file']).read_text())
            raw=source.get('ingredients')
            if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
            self.assertEqual([sorted(resolver.resolve(v)) for v in raw],row['ingredient_groups'],row['source_recipe'])
            result=source['result'] if isinstance(source['result'],dict) else source['result'][0]['item']
            self.assertEqual(target(result['id']),row['canonical_output'])
            self.assertEqual(result.get('count',1),row['quantity'])
            if 'pattern' in source:self.assertEqual(source['pattern'],row['pattern'])
            if 'cookingtime' in source:self.assertEqual((source['cookingtime'],source['experience']),(row['cooking_ticks'],row['experience']))
            if row['station']=='cutting_board':self.assertFalse(any(row['canonical_output'] in group for group in row['ingredient_groups']))

    def test_all_foods_have_survival_paths_and_correct_real_book_tabs(self):
        from more_delight import available_names
        report=json.loads((ROOT/'reports/food-integrations.json').read_text())
        expansion=report['moredelight'];known={v for row in expansion['recipes'] for group in row['ingredient_groups'] for v in group if not v.startswith('farmstead_feast:')}
        known.update('farmstead_feast:'+n for n in set(report['food_definitions'])-set(available_names()))
        for _ in available_names():
            for row in expansion['recipes']:
                if all(known.intersection(g) for g in row['ingredient_groups']):known.add(row['canonical_output'])
        self.assertFalse({'farmstead_feast:'+n for n in available_names()}-known)
        tags={p.stem:json.loads(p.read_text())['values'] for p in (ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook').glob('*.json')}
        self.assertEqual(set(available_names()),set(expansion['sections']))
        for row in expansion['recipes']:
            if row.get('mixing_alternative'):path='assembly/'+row['book_recipe']
            elif row['station'] in {'camp_oven','cutting_board'}:path=row['book_recipe']
            else:continue
            registration='farmstead_feast:cookbook/recipes/'+path+'/register'
            expected=expansion['sections'].get(row['canonical_output'].split(':')[1],'hearty')
            if row['canonical_output'].startswith('cnk:'):continue
            self.assertEqual([expected],[section for section,entries in tags.items() if registration in entries],path)
