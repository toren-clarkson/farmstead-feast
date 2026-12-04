import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json


class TatamiTests(unittest.TestCase):
    def test_original_variants_models_and_pixels_are_retained(self):
        root=FD/'src/generated/resources/assets/farmersdelight';original=FD/'src/main/resources/assets/farmersdelight'
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(read_json(root/'blockstates/tatami.json')['variants'],manifest['tatami'])
        self.assertEqual(12,len(manifest['tatami']))
        for name in ['tatami_half','tatami_even','tatami_odd']:
            path=root/f'models/block/{name}.json';model=read_json(path if path.exists() else original/f'models/block/{name}.json')
            converted=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/{name}.json')
            self.assertEqual(model.get('elements'),converted.get('elements'))
            self.assertEqual('minecraft:block/block' if model['parent']=='block/block' else model['parent'],converted['parent'])
            for key,value in model['textures'].items():
                self.assertEqual(value.replace('farmersdelight:',NS+':'),converted['textures'][key])
                path=value.split(':')[1]+'.png';self.assertEqual((original/f'textures/{path}').read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures/{path}').read_bytes())

    def test_original_recipe_fuel_and_item_identity(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');row=next(r for r in manifest['recipes'] if r['source_recipe']=='farmersdelight:tatami')
        original=read_json(FD/'src/generated/resources/data/farmersdelight/recipe/tatami.json')
        self.assertEqual(original['pattern'],row['pattern']);self.assertEqual(2,row['quantity'])
        self.assertEqual([NS+':canvas'],row['keys']['c']);self.assertEqual([NS+':straw'],row['keys']['s'])
        item=manifest['items'][NS+':tatami']['stack'];self.assertEqual('minecraft:chiseled_bookshelf',item['id'])
        self.assertEqual(400,item['components']['minecraft:cooking_fuel']['burn_time'])
        self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/paper/tatami/register.mcfunction').exists())
