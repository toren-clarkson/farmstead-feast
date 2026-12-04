import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json
from crates import NAMES,STORAGE_NAMES
from wild_plants import NAMES as WILD
from mats import NAMES as MATS
from baskets import NAMES as BASKETS
from ropes import NAMES as ROPES
from vintage_delight import WILD as VINTAGE_WILD
from veggies_delight import WILD as VEGGIE_WILD


class CrateTests(unittest.TestCase):
    def test_all_crates_keep_source_models_and_canonical_crop_quantities(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(NAMES|STORAGE_NAMES|WILD|MATS|BASKETS|ROPES|VINTAGE_WILD|VEGGIE_WILD|{'gearo_berry','tatami','organic_compost','rich_soil','rich_soil_farmland','brown_mushroom_colony','red_mushroom_colony','chorus_succulent','propelplant_cane'},set(manifest['crates']))
        rows={row['source_recipe']:row for row in manifest['recipes']}
        for name in NAMES:
            stack=manifest['items'][NS+':'+name]['stack']
            self.assertEqual('minecraft:chiseled_bookshelf',stack['id'])
            self.assertIn('!minecraft:cooking_fuel',stack['components'])
            original=read_json(FD/f'src/generated/resources/assets/farmersdelight/models/block/{name}.json')
            model=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/{name}.json')
            self.assertEqual(original['parent'],model['parent'])
            self.assertEqual({k:v.replace('farmersdelight:',NS+':') for k,v in original['textures'].items()},model['textures'])
            for texture in original['textures'].values():
                path=texture.split(':')[1]+'.png'
                self.assertEqual((FD/f'src/main/resources/assets/farmersdelight/textures/{path}').read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures/{path}').read_bytes())
            pack=rows['farmersdelight:'+name]
            self.assertEqual(['###']*3,pack['pattern'])
            self.assertEqual(1,pack['quantity'])
            reverse=[row for row in rows.values() if row['ingredient_groups']==[[NS+':'+name]]]
            self.assertEqual(1,len(reverse),name)
            self.assertEqual(9,reverse[0]['quantity'])
            self.assertEqual([reverse[0]['canonical_output']],pack['keys']['#'])
            self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/paper/{name}/register.mcfunction').exists())

    def test_recipe_discovery_recognizes_real_crate_carrier(self):
        from advancements import Predicates
        mapper=Predicates({},NAMES)
        for name in NAMES:
            predicate,icon=mapper.item(NS+':'+name)
            self.assertEqual('minecraft:chiseled_bookshelf',predicate['items'])
            self.assertEqual('minecraft:chiseled_bookshelf',icon['id'])
            self.assertEqual(name,predicate['predicates']['minecraft:custom_data'][NS]['id'])

    def test_rice_bag_and_straw_bale_keep_source_materials_models_and_storage_ratios(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');rows={r['source_recipe']:r for r in manifest['recipes']}
        for name,crop in [('rice_bag','cnk:rice'),('straw_bale',NS+':straw'),('rice_bale',NS+':rice_panicle')]:
            stack=manifest['items'][NS+':'+name]['stack'];components=stack['components']
            self.assertEqual('minecraft:chiseled_bookshelf',stack['id'])
            if name=='straw_bale':self.assertEqual(1000,components['minecraft:cooking_fuel']['burn_time'])
            else:self.assertIn('!minecraft:cooking_fuel',components)
            packing=rows['farmersdelight:'+name];self.assertEqual([crop],packing['keys']['#']);self.assertEqual(['###']*3,packing['pattern'])
            unpacking=[r for r in rows.values() if r['ingredient_groups']==[[NS+':'+name]]]
            self.assertEqual(1,len(unpacking));self.assertEqual(9,unpacking[0]['quantity']);self.assertEqual(crop,unpacking[0]['canonical_output'])
            for model in ([name,name+'_horizontal'] if name=='straw_bale' else [name]):
                original=read_json(FD/f'src/generated/resources/assets/farmersdelight/models/block/{model}.json')
                actual=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/{model}.json')
                self.assertEqual(original['parent'],actual['parent'])
                self.assertEqual({k:v.replace('farmersdelight:',NS+':') for k,v in original['textures'].items()},actual['textures'])
                for texture in original['textures'].values():
                    path=texture.split(':')[1]+'.png'
                    self.assertEqual((FD/f'src/main/resources/assets/farmersdelight/textures/{path}').read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures/{path}').read_bytes())
