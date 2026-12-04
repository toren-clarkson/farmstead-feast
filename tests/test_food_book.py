import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,read_json
from food_book import FoodBook


class FoodBookTests(unittest.TestCase):
    def test_custom_recipe_pages_have_extension_source(self):
        pages=list((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes').rglob('register.mcfunction'))
        self.assertTrue(pages)
        for page in pages:
            self.assertIn(f'register.source set value {{key:"{NS}.source",font:"{NS}:book_source"}}',page.read_text(encoding='utf-8'),str(page))

    def test_source_marker_keeps_navigation_width_and_readable_hover(self):
        from book_layout import bitmap_advance
        assets=ROOT/'build/resource-pack/assets'
        font=read_json(assets/f'{NS}/font/book_source.json')['providers']
        self.assertEqual(9,bitmap_advance(font[0],'\ue900',assets)+font[1]['advances']['\ue901'])
        language=read_json(assets/f'{NS}/lang/en_us.json')
        self.assertEqual('Farmstead Feast',language[f'{NS}.source'])
        for name in ['recipe_template','grid_template','camp_oven/template']:
            text=(ROOT/f'build/data-pack/data/{NS}/function/cookbook/{name}.mcfunction').read_text(encoding='utf-8')
            self.assertIn('"value":{"translate":$(source_key),"font":"minecraft:default"}',text)

    @classmethod
    def setUpClass(cls):
        from build import Addon
        cls.filter=FoodBook(Addon(ROOT/'build'))

    def test_food_in_either_side_keeps_a_page(self):
        self.assertTrue(self.filter.includes('minecraft:bowl',[{'minecraft:apple'}]))
        self.assertTrue(self.filter.includes('cnk:stew',[{'minecraft:bowl'}]))
        self.assertTrue(self.filter.includes(NS+':melon_popsicle',[{'minecraft:ice'},{'minecraft:stick'}]))
        self.assertFalse(self.filter.includes('minecraft:stripped_oak_log',[{'minecraft:oak_log'}]))
        self.assertFalse(self.filter.includes('cnk:iron_knife',[{'minecraft:iron_ingot'},{'minecraft:stick'}]))
        self.assertFalse(self.filter.includes('cnk:stove',[{'minecraft:iron_ingot'},{'minecraft:campfire'}]))

    def test_nonfood_pages_are_absent_but_game_recipes_remain(self):
        for page in ['materials/cutting/oak_log','materials/tree_bark','iron_knife','stations/stove','pan']:
            self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/{page}/register.mcfunction').exists(),page)
        self.assertTrue((ROOT/f'build/data-pack/data/{NS}/function/materials/cutting/oak_log/finish.mcfunction').exists())
        self.assertTrue((ROOT/f'build/data-pack/data/{NS}/recipe/iron_knife.json').exists())
        self.assertTrue((ROOT/f'build/data-pack/data/{NS}/recipe/stations/stove.json').exists())
        report=read_json(ROOT/'reports/food-integrations.json')['cookbook_filter']
        self.assertEqual(0,report['gameplay_recipes_removed'])
        self.assertTrue(any(v['recipe']=='materials/cutting/oak_log' for v in report['removed_pages']))
