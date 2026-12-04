import sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD, NS, read_json
from cabinets import NAMES
from png_image import Raster


class CabinetTests(unittest.TestCase):
    def test_all_woods_have_real_storage_items_and_source_models(self):
        manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(NAMES,set(manifest['cabinets']))
        rows={r['source_recipe']:r for r in manifest['recipes']}
        for name in NAMES:
            item=manifest['items'][NS+':'+name]['stack']
            self.assertEqual('minecraft:barrel',item['id'])
            self.assertEqual(NS+':'+name,item['components']['minecraft:item_model'])
            if name in {'crimson_cabinet','warped_cabinet'}:
                self.assertIn('!minecraft:cooking_fuel',item['components'])
            else:
                self.assertEqual(300,item['components']['minecraft:cooking_fuel']['burn_time'])
            self.assertEqual(1,rows['farmersdelight:'+name]['quantity'])
            for suffix in ['', '_open']:
                relative=f'models/block/{name}{suffix}.json'
                source=read_json(FD/'src/generated/resources/assets/farmersdelight'/relative)
                model=read_json(ROOT/f'build/resource-pack/assets/{NS}'/relative)
                self.assertEqual(source['parent'],model['parent'])
                for key,texture in source['textures'].items():
                    self.assertEqual(texture.replace('farmersdelight:',NS+':'),model['textures'][key])
                    self.assertEqual((FD/'src/main/resources/assets/farmersdelight/textures'/f'{texture.split(":")[1]}.png').read_bytes(),
                                     (ROOT/f'build/resource-pack/assets/{NS}/textures'/f'{texture.split(":")[1]}.png').read_bytes())
                    image=Raster.open(ROOT/f'build/resource-pack/assets/{NS}/textures'/f'{texture.split(":")[1]}.png')
                    self.assertTrue(all(alpha==255 for alpha in image.pixels[3::4]),'Opaque source faces must cover the carrier: '+texture)

    def test_full_furniture_groups_include_cabinets(self):
        report=read_json(ROOT/'reports/food-integrations.json')['materials']
        routes={r['source_recipe']:r for r in report['implemented']}
        for name in NAMES:
            wood=name.removesuffix('_cabinet')
            self.assertIn(NS+':'+name,routes['farmersdelight:salvaging/'+wood+'_furniture']['accepted_ingredients'])
            self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/paper/{name}/register.mcfunction').exists())
