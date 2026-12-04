import sys,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json
from mats import NAMES

class MatAssets(unittest.TestCase):
    def test_original_models_names_fuels_and_native_recipes(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');rows={row['source_recipe']:row for row in manifest['recipes']}
        fuels=read_json(FD/'src/generated/resources/data/neoforge/data_maps/item/furnace_fuels.json')['values']
        for name in NAMES:
            stack=manifest['items'][NS+':'+name]['stack'];self.assertEqual(fuels['farmersdelight:'+name]['burn_time'],stack['components']['minecraft:cooking_fuel']['burn_time'])
            source=read_json(FD/f'src/generated/resources/assets/farmersdelight/blockstates/{name}.json')
            self.assertEqual(json.loads(json.dumps(source).replace('farmersdelight:',NS+':')),manifest['mats']['states'][name])
            for variant in source['variants'].values():
                path=variant['model'].split(':')[1]+'.json';generated=FD/'src/generated/resources/assets/farmersdelight/models'/path;original=read_json(generated if generated.exists() else FD/'src/main/resources/assets/farmersdelight/models'/path)
                actual=read_json(ROOT/f'build/resource-pack/assets/{NS}/models'/path);self.assertEqual(original.get('elements'),actual.get('elements'))
            self.assertIn('farmersdelight:'+name,rows)
        self.assertEqual(NS+':canvas',rows['farmersdelight:canvas_from_canvas_rug']['canonical_output'])
        self.assertEqual(2,rows['farmersdelight:full_tatami_mat']['quantity'])
        self.assertEqual(2,rows['farmersdelight:half_tatami_mat']['quantity'])
