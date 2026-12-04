import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json
class MaterialCraftingTests(unittest.TestCase):
    def test_material_routes_and_source_yields(self):
        rows={r['source_recipe']:r for r in read_json(ROOT/'plugin/src/main/resources/recipes.json')['recipes']}
        for name,count in [('canvas',1),('book_from_canvas',1),('paper_from_tree_bark',1),('packed_mud_from_straw',2)]:
            self.assertEqual(count,rows['farmersdelight:'+name]['quantity'])
        stack=read_json(ROOT/'plugin/src/main/resources/recipes.json')['items']['farmstead_feast:canvas']['stack']
        self.assertEqual(400,stack['components']['minecraft:cooking_fuel']['burn_time'])
        self.assertNotIn('minecraft:compostable',stack['components'])
    def test_all_result_hover_templates_use_ascii_quantity(self):
        for name in ['recipe_template','grid_template','camp_oven/template']:
            s=(ROOT/f'build/data-pack/data/farmstead_feast/function/cookbook/{name}.mcfunction').read_text(encoding='utf-8')
            self.assertIn('x$(result_count)',s)
            self.assertNotIn(chr(215),s)
