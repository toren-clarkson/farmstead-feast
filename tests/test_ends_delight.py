import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

class EndsDelightTests(unittest.TestCase):
    def test_star_dispatch_keeps_actor_guard_and_clears_interaction(self):
        code=(ROOT/'build/data-pack/data/cnk/function/cutting_board/interact/on_interaction.mcfunction').read_text(encoding='utf-8')
        self.assertLess(code.index('execute on target unless entity'),code.index('weapon.mainhand minecraft:nether_star'))
        self.assertLess(code.index('data remove entity @s interaction'),code.index('weapon.mainhand minecraft:nether_star'))
    def test_png_reader_stops_at_end_chunk(self):
        from ends_delight import ASSETS,Raster
        # The supplied Dragon Tooth PNG has two trailing bytes after IEND.
        image=Raster.open(ASSETS/'textures/item/dragon_tooth.png')
        self.assertEqual((16,16),image.size)
    def test_source_food_values_and_effects(self):
        from ends_delight import metadata,available_names
        foods=metadata();self.assertEqual(57,len(available_names()))
        self.assertEqual({'nutrition':20,'saturation':20.0,'can_always_eat':True},foods['fried_dragon_egg']['food'])
        self.assertEqual(4800,foods['fried_dragon_egg']['consumable']['on_consume_effects'][0]['effects'][0]['duration'])
        self.assertEqual(6000,foods['steamed_dragon_egg']['consumer']['nourishment_ticks'])
        self.assertEqual('minecraft:shulker_shell',foods['assorted_salad']['remainder'])
        self.assertEqual(.8,foods['chorus_fruit_pie_slice']['consumable']['consume_seconds'])
        self.assertEqual(600,foods['chorus_fruit_pie_slice']['consumable']['on_consume_effects'][0]['effects'][0]['duration'])

    def test_every_source_registration_and_recipe_has_disposition(self):
        from ends_delight import registered,recipe_sources,SOURCE
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))['ends_delight']
        self.assertEqual(set(registered()),{r['source'].split(':')[1] for r in report['items']})
        accounted={r['source_file'] for r in report['recipes']}|{r['source'] for r in report['excluded_recipes']}
        self.assertEqual({str(p.relative_to(SOURCE)) for p,r in recipe_sources().values()},accounted)
        self.assertEqual(68,len(report['recipes']))

    def test_actual_source_recipes_match_emitted_ingredients_and_quantities(self):
        from ends_delight import SOURCE,Resolver,ALIASES,target
        resolver=Resolver(ALIASES)
        for row in json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))['ends_delight']['recipes']:
            source=json.loads((SOURCE/row['source_file']).read_text(encoding='utf-8'));raw=source.get('ingredients')
            if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
            self.assertEqual([sorted(resolver.resolve(v)) for v in raw],row['ingredient_groups'],row['source_recipe'])
            result=source['result'] if isinstance(source['result'],dict) else source['result'][0]['item']
            self.assertEqual((target(result['id']),result.get('count',1)),(row['canonical_output'],row['quantity']))
            if 'pattern' in source:self.assertEqual(source['pattern'],row['pattern'])
            if 'cookingtime' in source:self.assertEqual((source['cookingtime'],source.get('experience',0)),(row['cooking_ticks'],row['experience']))
            if row['station']=='cutting_board':self.assertFalse(any(row['canonical_output'] in group for group in row['ingredient_groups']))

    def test_survival_graph_and_actual_culinary_tabs(self):
        from ends_delight import available_names,FEASTS
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'));expansion=report['ends_delight']
        known={v for row in expansion['recipes'] for group in row['ingredient_groups'] for v in group if not v.startswith('farmstead_feast:')}
        known.update(row['serving_container'] for row in expansion['recipes'] if (row.get('serving_container') or '').startswith('minecraft:'))
        known.update('farmstead_feast:'+n for n in set(report['food_definitions'])-set(available_names()))
        known.update('farmstead_feast:'+n for n in ['dragon_leg','raw_dragon_meat','dragon_tooth','raw_ender_mite_meat','enderman_gristle','shulker_meat','chorus_succulent'])
        for _ in available_names():
            for row in expansion['recipes']:
                if all(known.intersection(g) for g in row['ingredient_groups']) and (not row.get('serving_container') or row['serving_container'] in known):
                    known.add(row['canonical_output']);known.update(v['item'] for v in row.get('outputs',[]))
            for name,(portion,count,pie) in FEASTS.items():
                if 'farmstead_feast:'+name in known:known.add('farmstead_feast:'+portion)
        self.assertFalse({'farmstead_feast:'+n for n in available_names()}-known)
        tags={p.stem:json.loads(p.read_text(encoding='utf-8'))['values'] for p in (ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook').glob('*.json')}
        for row in expansion['recipes']:
            if row.get('mixing_alternative'):path='assembly/'+row['book_recipe']
            elif row['station'] in {'camp_oven','cutting_board'}:path=row['book_recipe']
            else:continue
            registration='farmstead_feast:cookbook/recipes/'+path+'/register'
            actual=[section for section,entries in tags.items() if registration in entries]
            self.assertEqual([expansion['sections'][row['canonical_output'].split(':')[1]]],actual,path)

    def test_succulent_source_patch_and_cluster_states(self):
        from ends_delight import SOURCE
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))
        self.assertEqual(20,report['wild_plants']['configured']['chorus_succulent']['config']['count'])
        self.assertEqual(8,report['wild_plants']['placed']['chorus_succulent']['placement'][0]['chance'])
        self.assertEqual('minecraft:end_highlands',report['wild_plants']['modifiers']['ends_delight:chorus_succulent']['allowed_biomes'])
        self.assertEqual({'age=0','age=1','age=2'},set(report['colonies']['states']['chorus_succulent']['variants']))
