import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build import Addon
from catalog import FD,NS,read_json,write_json
from source_assets import _path
from soils import soils


class SourceAssets(unittest.TestCase):
    def test_soil_models_keep_original_geometry_pixels_and_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            addon=Addon(Path(folder));report=soils(addon)
            self.assertEqual({'organic_compost','rich_soil','rich_soil_farmland'},set(report['available']))
            self.assertEqual(.2,report['boost_chance'])
            for path in (addon.rp/f'assets/{NS}/textures').rglob('*.png'):
                original=FD/'src/main/resources/assets/farmersdelight/textures'/path.relative_to(addon.rp/f'assets/{NS}/textures')
                self.assertEqual(original.read_bytes(),path.read_bytes())
            template=read_json(addon.rp/f'assets/{NS}/models/block/template_farmland_custom.json')
            original=read_json(FD/'src/main/resources/assets/farmersdelight/models/block/template_farmland_custom.json')
            self.assertEqual(original['elements'],template['elements'])
            self.assertIn(NS+':rich_soil',report['rules']['compost_activators'])

    def test_resource_dependency_import_rejects_paths_outside_fd(self):
        for path in ['minecraft:block/stone','farmersdelight:../outside','farmersdelight:/absolute','farmersdelight:block/./outside']:
            with self.assertRaises(ValueError):_path(path)

    def test_colony_stages_reuse_source_geometry_and_book_pixels(self):
        from colonies import colonies
        with tempfile.TemporaryDirectory() as folder:
            addon=Addon(Path(folder))
            write_json(addon.rp/f'assets/{NS}/font/icons.json',{'providers':[]})
            report=colonies(addon)
            self.assertEqual({'brown_mushroom_colony','red_mushroom_colony'},set(report['available']))
            self.assertEqual([NS+':rich_soil'],report['growable_on'])
            for name,state in report['states'].items():
                self.assertEqual({'age='+str(i) for i in range(4)},set(state['variants']))
                for i in range(4):
                    actual=read_json(addon.rp/f'assets/{NS}/models/block/{name}_stage{i}.json')
                    source=read_json(FD/f'src/generated/resources/assets/farmersdelight/models/block/{name}_stage{i}.json')
                    self.assertEqual(source.get('elements'),actual.get('elements'))
            self.assertEqual(2,len(read_json(addon.rp/f'assets/{NS}/font/icons.json')['providers']))
            for row in addon.changes:
                if row['kind']=='source_block_book_icon':self.assertTrue((addon.rp/row['path']).exists())
