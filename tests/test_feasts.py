import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,FD,canonical,inventory,read_json,generated_resources
from feast_states import FEASTS,PIES


class FeastTests(unittest.TestCase):
    def test_whole_feast_discovery_matches_actual_carrier_and_identity(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        for row in manifest['feasts']:
            if not row['item'].startswith(NS+':'):continue
            name=row['item'].split(':')[1]
            path=ROOT/f'build/data-pack/data/{NS}/advancement/cookbook/{name}/item.json'
            predicate=read_json(path)['criteria']['requirement']['conditions']['items'][0]
            stack=manifest['items'][row['item']]['stack']
            self.assertEqual(stack['id'],predicate['items'],name)
            self.assertEqual(stack['components']['minecraft:custom_data'][NS]['id'],predicate['predicates']['minecraft:custom_data'][NS]['id'],name)

    def test_whole_feasts_and_portions_have_distinct_identities(self):
        aliases=inventory()['merges'];manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        for name,(portion,count,leftovers) in FEASTS.items():
            whole=canonical('farmersdelight:'+name,aliases);meal=canonical('farmersdelight:'+portion,aliases)
            self.assertNotEqual(whole,meal)
            stack=manifest['items'][whole]['stack'];self.assertEqual('minecraft:player_head',stack['id'])
            self.assertIn('!minecraft:food',stack['components']);self.assertIn('!minecraft:consumable',stack['components'])
            self.assertNotIn('cnk',stack['components']['minecraft:custom_data'])
            self.assertEqual(1,stack['components']['minecraft:max_stack_size'])

    def test_original_model_stages_and_break_drops_are_preserved(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');definitions={r['source']:r for r in manifest['feasts'] if r['source'] in FEASTS or r['source'] in PIES}
        self.assertEqual(10,len(definitions))
        for name,row in definitions.items():
            path=FD/f'src/generated/resources/assets/farmersdelight/blockstates/{name}.json'
            for key,value in read_json(path)['variants'].items():
                props=dict(part.split('=') for part in key.split(','));remaining=4-int(props['bites']) if row['pie'] else int(props['servings'])
                actual=row['models'][str(remaining)][props['facing']];item=read_json(ROOT/f'build/resource-pack/assets/{NS}/items/{actual["model"].split(":")[1]}.json')
                self.assertEqual(value['model'].replace('farmersdelight:',NS+':'),item['model']['model'])
                self.assertEqual(value.get('y',0),actual['yaw'])
        roast=definitions['roast_chicken_block'];self.assertEqual([roast['item']],roast['drops']['4'])
        self.assertEqual(['minecraft:bowl','minecraft:bone_meal'],roast['drops']['3'])
        self.assertEqual([],definitions['stuffed_pumpkin_block']['drops']['1'])
        self.assertTrue(all(not drops for drops in definitions['apple_pie']['drops'].values()))

    def test_rice_roll_order_and_container_requirements_follow_source(self):
        aliases=inventory()['merges'];rows={r['source']:r for r in read_json(ROOT/'plugin/src/main/resources/recipes.json')['feasts']}
        expected=[canonical('farmersdelight:'+v,aliases) for v in ['cod_roll','cod_roll','salmon_roll','salmon_roll','salmon_roll','kelp_roll_slice','kelp_roll_slice','kelp_roll_slice']]
        self.assertEqual(expected,rows['rice_roll_medley_block']['servings'])
        self.assertEqual([None]*8,rows['rice_roll_medley_block']['containers'])
        for name in FEASTS.keys()-{'rice_roll_medley_block'}:self.assertEqual(['minecraft:bowl']*4,rows[name]['containers'])
        for name in PIES:self.assertFalse(rows[name]['sneak_place'])

    def test_whole_preparation_recipes_keep_source_quantities(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');recipes=generated_resources('recipe');seen=set()
        for row in manifest['recipes']+manifest['camp_oven']:
            if not row['canonical_output'].startswith(NS+':whole_'):continue
            original=read_json(recipes[row['source_recipe']]);seen.add(row['source_recipe'])
            self.assertEqual(original['result'].get('count',1),row['quantity'])
            self.assertEqual(1,row['quantity'])
        self.assertIn('farmersdelight:roast_chicken_block',seen)
        self.assertIn('farmersdelight:cooking/stuffed_pumpkin_block',seen)

    def test_large_recipe_grid_preserves_tab_positions(self):
        import re
        from book_layout import base_advances
        assets=ROOT/f'build/resource-pack/assets/{NS}'
        layout=read_json(assets/'lang/en_us.json')['book.cnk.7_recipe']
        advances=base_advances();advances.update(read_json(assets/'font/grid_page.json')['providers'][0]['advances'])
        for line in layout.split('\n'):
            x=0
            for token in re.findall(r'%\d+\$s|.',line):
                if token.startswith('%'):
                    n=int(token[1:-2])
                    if 11<=n<=17:self.assertEqual(162,x,n)
                    if 2<=n<=8:x+=18
                    if n==10:x+=17
                else:x+=advances.get(token,0)
