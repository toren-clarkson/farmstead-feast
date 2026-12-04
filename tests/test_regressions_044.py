import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class RegressionTests(unittest.TestCase):
    def test_recipe_categories_follow_culinary_roles(self):
        import sys
        sys.path.insert(0,str(ROOT/'tools'))
        from book_categories import category
        for name,section in {'torchflower_tea':'snacks','ancient_coffee':'snacks','lantern_fruit':'snacks','cherry_cake':'desserts','whole_shepherds_pie_block':'feasts','stuffed_sniffer_egg_block':'feasts','cherry_petal':'staple','grilled_strider':'hearty'}.items():
            self.assertEqual(section,category(None,'farmstead_feast:'+name,'staple'),name)
    def test_combined_pack_keeps_cnk_entity_sprite_source(self):
        original=json.loads((ROOT/'full repos/crop-and-kettle/cnk/assets/minecraft/atlases/blocks.json').read_text(encoding='utf-8'))
        built=json.loads((ROOT/'build/resource-pack/assets/minecraft/atlases/blocks.json').read_text(encoding='utf-8'))
        for source in original['sources']:
            self.assertIn(source,built['sources'])

    def test_cookbook_bitmaps_have_unique_codepoints(self):
        font=json.loads((ROOT/'build/resource-pack/assets/farmstead_feast/font/icons.json').read_text(encoding='utf-8'))
        characters={}
        for provider in font['providers']:
            if provider['type']!='bitmap':continue
            for row in provider['chars']:
                for character in row:
                    self.assertFalse(character in characters,f'Duplicate {ord(character):x}: {characters.get(character)} and {provider["file"]}')
                    characters[character]=provider['file']
