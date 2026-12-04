import sys,unittest,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,NS
from barbeques_delight import SOURCE,ASSETS,GENERATED,KINDS,SEASONINGS,SECTIONS,metadata,recipe_sources,Resolver,target

class BarbequeTests(unittest.TestCase):
    def test_source_registration_food_values_and_optional_scope(self):
        foods=metadata();self.assertEqual(24,len(foods))
        self.assertEqual(14,foods['grilled_cod_skewer']['saturation'])
        self.assertEqual(19.2,foods['grilled_lamb_skewer']['saturation'])
        self.assertEqual(1,foods['grilled_rabbit_skewer']['effects'][0]['probability'])
        self.assertEqual({'nourishment_ticks':1800,'nourishment_chance':.5},foods['grilled_potato_skewer']['consumer'])
        self.assertTrue(foods['burnt_skewer']['always_eat'])
        report=read_json(ROOT/'reports/food-integrations.json')['barbeques_delight']
        self.assertEqual(set(foods),set(report['available']))
        self.assertEqual(33,len(report['items']))
        self.assertEqual(set(SEASONINGS),{v['source'].split(':')[1] for v in report['items'] if v['status']=='omitted_optional_seasoning'})

    def test_every_source_recipe_has_disposition_and_exact_counts(self):
        report=read_json(ROOT/'reports/food-integrations.json')['barbeques_delight'];rows={r['source_recipe']:r for r in report['recipes'] if r['source_file']}
        self.assertEqual(23,len(rows));self.assertEqual(26,len(rows)+len(report['excluded_recipes']))
        resolver=Resolver()
        for key,(path,source) in recipe_sources().items():
            if key not in rows:
                self.assertIn(str(path.relative_to(SOURCE)),[v['source'] for v in report['excluded_recipes']]);continue
            row=rows[key]
            if source['type'].endswith('skewering'):raw=[source['tool']]+[source['ingredient']]*source['ingredientCount']+([source['side']]*source['sideCount'] if source.get('sideCount') else [])
            else:raw=source.get('ingredients',[source.get('ingredient')])
            self.assertEqual([sorted(resolver.resolve(v)) for v in raw],row['ingredient_groups'],key)
            self.assertEqual(1,row['quantity'])
            if source['type'].endswith('grilling'):self.assertEqual(source['barbecuingTime'],row['cooking_ticks'])

    def test_actual_book_tabs_and_persistent_challenge(self):
        report=read_json(ROOT/'reports/food-integrations.json')['barbeques_delight']
        root=ROOT/'build/data-pack/data'
        tabs={n:set(read_json(root/f'cnk/tags/function/addons/cookbook/{n}.json')['values']) for n in ['staple','snacks','light','hearty','feasts','desserts']}
        for row in report['recipes']:
            key=row['source_recipe'];name=row['canonical_output'].split(':')[1]
            page='pan/'+key.replace(':','/') if row['source_file'] and row['station']=='campfire' else row['book_recipe'] if row['station']=='campfire' else 'assembly/'+row['book_recipe']
            self.assertEqual([SECTIONS[name]],[tab for tab,values in tabs.items() if f'{NS}:cookbook/recipes/{page}/register' in values],page)
        challenge=read_json(root/f'{NS}/advancement/main/culinary_extravaganza.json')
        self.assertTrue({NS+':'+name for name in report['available']}<=set(challenge['criteria']))

    def test_original_item_pixels_and_names_are_retained(self):
        for name in metadata():
            model=read_json(GENERATED/f'assets/barbequesdelight/models/item/{name}.json')
            tex=model['textures']['layer0'].split(':')[1]
            self.assertEqual((ASSETS/f'textures/{tex}.png').read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures/{tex}.png').read_bytes())
            lang=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
            source=read_json(GENERATED/'assets/barbequesdelight/lang/en_us.json')
            self.assertEqual(source['item.barbequesdelight.'+name],lang['item.'+NS+'.'+name])

    def test_every_food_has_a_survival_preparation(self):
        report=read_json(ROOT/'reports/food-integrations.json')['barbeques_delight'];foods={NS+':'+n for n in report['available']}
        known={v for row in report['recipes'] for group in row['ingredient_groups'] for v in group}-foods
        for _ in foods:
            for row in report['recipes']:
                if all(known.intersection(g) for g in row['ingredient_groups']):known.add(row['canonical_output'])
        self.assertTrue(foods<=known)
        self.assertEqual(1,len([r for r in report['recipes'] if r['provenance'].startswith('authored')]))

    def test_heating_keeps_the_skewer_stick_in_the_cooked_food(self):
        for kind in KINDS:
            root=ROOT/f'build/data-pack/data/{NS}/function/recipes/pot/stove/barbequesdelight/grilled_{kind}_skewer/cook.mcfunction'
            self.assertIn('function cnk:recipes/remove',root.read_text(encoding='utf-8'))
            self.assertNotIn('consume_slot',root.read_text(encoding='utf-8'))

    def test_supplied_repository_is_unchanged(self):
        report=read_json(ROOT/'reports/barbeques-delight-source.json')
        for name,sha in report['files'].items():self.assertEqual(sha,hashlib.sha256((SOURCE/name).read_bytes()).hexdigest(),name)
