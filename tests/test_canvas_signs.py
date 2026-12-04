import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import ROOT,FD,NS,read_json
from canvas_signs import NAMES,elements

class CanvasSignAssets(unittest.TestCase):
    def test_source_model_polygon_geometry_and_uvs(self):
        source=read_json(ROOT/'config/source-sign-models.json')
        standing=elements(source['standing'],{'sign','stick'},2/3,[8,8,8]);self.assertEqual(2,len(standing));self.assertEqual([0,9.333333,7.333333],standing[0]['from']);self.assertEqual([16,17.333333,8.666667],standing[0]['to'])
        self.assertEqual([.5,1,6.5,7],standing[0]['faces']['south']['uv']);self.assertEqual([7,1,13,7],standing[0]['faces']['north']['uv'])
        hanging=elements(source['hanging'],{'board','normalChains'},1,[8,10,8]);self.assertEqual(5,len(hanging));self.assertEqual([1,0,7],hanging[0]['from']);self.assertEqual([15,10,9],hanging[0]['to']);self.assertEqual([.5,7,4,12],hanging[0]['faces']['south']['uv'])
        self.assertEqual([-45,-45,45,45],sorted(part['rotation']['angle'] for part in hanging[1:]))
        self.assertEqual(2,len(elements(source['hanging'],{'board','vChains'},1,[8,10,8])))
        self.assertEqual(6,len(elements(source['hanging'],{'board','plank','normalChains'},1,[8,10,8])))

    def test_every_source_sign_has_unchanged_pixels_and_real_native_recipe(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json');rows={row['source_recipe']:row for row in manifest['recipes']};self.assertEqual(34,len(NAMES))
        for name in NAMES:
            hanging='hanging_canvas_sign' in name;stack=manifest['items'][NS+':'+name]['stack'];self.assertEqual('minecraft:spruce_hanging_sign' if hanging else 'minecraft:spruce_sign',stack['id']);self.assertEqual(64,stack['components']['minecraft:max_stack_size']);self.assertEqual(800 if hanging else 200,stack['components']['minecraft:cooking_fuel']['burn_time'])
            self.assertIn('farmersdelight:'+name,rows)
            original=FD/f'src/main/resources/assets/farmersdelight/textures/item/{name}.png';target=ROOT/f'build/resource-pack/assets/{NS}/textures/item/{name}.png';self.assertEqual(original.read_bytes(),target.read_bytes())
            for variant in ['hanging','attached','wall_hanging'] if hanging else ['standing','wall']:
                model=read_json(ROOT/f'build/resource-pack/assets/{NS}/models/block/{name}_{variant}.json');texture=model['textures']['canvas'].split(':')[1]+'.png';self.assertEqual((FD/'src/main/resources/assets/farmersdelight/textures'/texture).read_bytes(),(ROOT/f'build/resource-pack/assets/{NS}/textures'/texture).read_bytes())
