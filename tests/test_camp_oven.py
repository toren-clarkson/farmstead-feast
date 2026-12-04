import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,inventory,generated_resources,canonical,CNK,NS
from ingredients import Ingredients
from png_image import Raster


class CampOvenTests(unittest.TestCase):
    def test_distinct_station_identity_and_acquisition(self):
        aliases=inventory()['merges']
        self.assertNotIn('cooking_pot',aliases)
        self.assertEqual(NS+':camp_oven',canonical('farmersdelight:cooking_pot',aliases))
        recipe=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/stations/camp_oven.json')
        self.assertEqual(NS+':camp_oven',recipe['result']['components']['minecraft:item_model'])
        self.assertNotIn('cnk',recipe['result']['components']['minecraft:custom_data'])

    def test_source_recipes_keep_six_inputs_and_separate_serving_container(self):
        report=read_json(ROOT/'reports/food-integrations.json')['camp_oven']
        sources=generated_resources('recipe');resolver=Ingredients(inventory()['merges'])
        self.assertGreaterEqual(len(report['implemented_definitions']),24)
        for r in report['implemented_definitions']:
            if not r['source_recipe'].startswith('farmersdelight:'):
                continue
            source=read_json(sources[r['source_recipe']])
            self.assertEqual([sorted(resolver.resolve(g)) for g in source['ingredients']],r['ingredient_groups'])
            self.assertLessEqual(len(r['ingredient_groups']),6)
            self.assertTrue(r['distinct_slots'])
            self.assertEqual(source.get('cookingtime',200),r['cooking_ticks'])
            self.assertEqual(source['result'].get('count',1),r['quantity'])
        self.assertEqual(6,report['input_slots'])

    def test_each_camp_recipe_registers_in_only_one_book_section(self):
        tags=ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook'
        registrations=[]
        for p in tags.glob('*.json'):registrations.extend(read_json(p).get('values',[]))
        camp=read_json(ROOT/'reports/food-integrations.json')['camp_oven']['implemented_definitions']
        for row in camp:
            path=row.get('book_recipe',('shared/' if row['canonical_output'].startswith('cnk:') else '')+row['source_recipe'].split(':')[1])
            value=f'{NS}:cookbook/recipes/{path}/register'
            self.assertEqual(1,registrations.count(value),value)

    def test_transparent_art_and_original_palette(self):
        image=Raster.open(ROOT/'artwork/stations/camp_oven.png')
        self.assertEqual((64,64),image.size)
        colors=set()
        for name in ['cooking_pot','mixing_bowl','cutting_board']:
            im=Raster.open(CNK/f'cnk/assets/cnk.book/textures/icon/item/{name}.png')
            colors.update(tuple(im.pixels[i:i+3]) for i in range(0,len(im.pixels),4) if im.pixels[i+3]>=128)
        occupied=[(i//4%64,i//4//64) for i in range(0,len(image.pixels),4) if image.pixels[i+3]]
        self.assertTrue(occupied)
        self.assertTrue(all(4<=x<60 and 4<=y<60 for x,y in occupied))
        self.assertTrue(all(tuple(image.pixels[i:i+3]) in colors for i in range(0,len(image.pixels),4) if image.pixels[i+3]))

    def test_camp_diagram_tabs_and_original_cnk_pages(self):
        lang=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
        self.assertNotIn('book.cnk.5_recipe',lang)
        template=lang['book.cnk.camp_oven_recipe']
        font=read_json(ROOT/f'build/resource-pack/assets/{NS}/font/camp_oven_page.json')
        from book_layout import base_advances
        import re
        advances=base_advances();advances.update(font['providers'][0]['advances'])
        from book_layout import bitmap_advance
        for provider in font['providers']:
            if provider['type']=='bitmap':
                for row in provider['chars']:
                    for c in row:advances[c]=bitmap_advance(provider,c,ROOT/'build/resource-pack/assets')
        seen={}
        for line in template.split('\n'):
            x=0
            for token in re.findall(r'%\d+\$s|.',line):
                if token.startswith('%'):
                    n=int(token[1:-2])
                    if 11<=n<=17:seen[n]=x
                    x+=18 if 2<=n<=8 else 49 if n==9 else 17 if n==10 else 0
                else:x+=advances.get(token,0)
        self.assertEqual({n:162 for n in range(11,18)},seen)

