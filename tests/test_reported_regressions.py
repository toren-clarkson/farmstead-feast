import json,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

class ReportedRegressions(unittest.TestCase):
    def test_distiller_callbacks_exist(self):
        root=ROOT/'.cache/compiled-cnk/data-pack/data/cnk/function'
        overrides=ROOT/'build/data-pack/data/cnk/function'
        for original in (root/'recipes/distiller').rglob('*.mcfunction'):
            path=overrides/original.relative_to(root)
            code=(path if path.exists() else original).read_text(encoding='utf-8')
            for name in re.findall(r'distiller.callback set value "cnk:([^"]+)"',code):
                self.assertTrue((overrides/(name+'.mcfunction')).exists() or (root/(name+'.mcfunction')).exists(),name)

    def test_large_recipes_use_grid_template(self):
        code=(ROOT/'build/data-pack/data/farmstead_feast/function/cookbook/recipe_open.mcfunction').read_text(encoding='utf-8')
        for n in range(6,10):self.assertIn('ingredient_count:'+str(n),code)
        lang=json.loads((ROOT/'build/resource-pack/assets/farmstead_feast/lang/en_us.json').read_text(encoding='utf-8'))
        for n in range(6,10):
            self.assertIn('book.cnk.'+str(n)+'_recipe',lang)
            self.assertNotIn('\ua003',lang['book.cnk.'+str(n)+'_recipe'])

    def test_pie_models_have_no_unprovided_mod_dependencies(self):
        root=ROOT/'build/resource-pack/assets/farmstead_feast/models/block'
        for path in root.glob('chorus_fruit_pie*.json'):
            self.assertNotIn('farmersdelight:',path.read_text(encoding='utf-8'),path.name)

    def test_spirited_lore_color_is_serializable(self):
        root=ROOT/'build/data-pack/data/cnk/function/wine_rack/interact/sprite/stamp.mcfunction'
        source=ROOT/'full repos/crop-and-kettle/cnk/data/cnk/function/wine_rack/interact/sprite/stamp.mcfunction'
        self.assertNotRegex((root if root.exists() else source).read_text(encoding='utf-8'),r'color:\d+')

    def test_challenge_tracks_all_registered_outputs(self):
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))
        data=json.loads((ROOT/'build/data-pack/data/farmstead_feast/advancement/main/culinary_extravaganza.json').read_text(encoding='utf-8'))
        self.assertEqual('challenge',data['display']['frame'])
        self.assertTrue(set(report['culinary_challenge']['extension_results'])<=set(data['criteria']))
        self.assertEqual([[key] for key in data['criteria']],data['requirements'])
        base=json.loads((ROOT/'.cache/compiled-cnk/data-pack/data/cnk/advancement/visible/all_recipes.json').read_text(encoding='utf-8'))
        self.assertTrue(set(base['criteria'])<=set(data['criteria']))

    def test_propelplant_source_placement(self):
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))['wild_plants']
        self.assertEqual('minecraft:crimson_forest',report['modifiers']['nethersdelight:propelplant_patch']['allowed_biomes'])
        self.assertEqual(8,report['placed']['propelplant_patch']['placement'][0]['count'])
        self.assertIn('propelplant_cane',report['states'])

    def test_nine_slot_discovery_and_unknown_defaults(self):
        root=ROOT/'build/data-pack/data/cnk/function/cookbook'
        opening=(root/'open.mcfunction').read_text(encoding='utf-8')
        discovery=(ROOT/'build/data-pack/data/farmstead_feast/function/cookbook/groups/flags.mcfunction').read_text(encoding='utf-8')
        automatic=(root/'auto_resolve.mcfunction').read_text(encoding='utf-8')
        for slot in [8,9]:
            self.assertIn(f'slot_{slot}: "item.cnk.unknown"',opening)
            self.assertIn(f'font_{slot}: "cnk.book:base"',opening)
            self.assertIn(f'cookbook.data.slot_{slot}',discovery)
            self.assertIn(f'cookbook.data.slot_{slot}',automatic)

    def test_challenge_includes_brewing_and_every_native_result(self):
        report=json.loads((ROOT/'reports/food-integrations.json').read_text(encoding='utf-8'))['culinary_challenge']
        criteria=json.loads((ROOT/'build/data-pack/data/farmstead_feast/advancement/main/culinary_extravaganza.json').read_text(encoding='utf-8'))['criteria']
        self.assertTrue(set(report['native_outputs'].values())<=set(criteria))
        self.assertGreaterEqual(len(report['native_outputs']),55)
        for name in ['ginger_beer','grape_wine','glow_berry_wine','blazing_wine']:
            custom=criteria['cnk:'+name]['conditions']['items'][0]['predicates']['minecraft:custom_data']['cnk']
            self.assertEqual({'ingredient':{'type':name}},custom)
        self.assertEqual('minecraft:impossible',criteria['cnk:booze_wine']['trigger'])
