import sys,unittest,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,NS
from vintage_delight import SOURCE,available_names,metadata,recipe_sources,Resolver,target

class VintageTests(unittest.TestCase):
    def test_model_sprites_use_vanilla_atlas_directories(self):
        root=ROOT/f'build/resource-pack/assets/{NS}'
        for path in (root/'models/vintage').rglob('*.json'):
            for sprite in read_json(path).get('textures',{}).values():
                if sprite.startswith(NS+':'):
                    self.assertTrue(sprite.split(':',1)[1].startswith(('item/','block/','entity/signs/')),f'{path.name}: {sprite} is not stitched into a model atlas')

    def test_progress_fill_stays_on_the_static_arrow(self):
        from png_image import Raster
        root=ROOT/f'build/resource-pack/assets/{NS}/textures/gui/fermenting_jar'
        idle=Raster.open(root/'0.png')
        for frame in range(1,25):
            image=Raster.open(root/f'{frame}.png')
            for i in range(0,len(idle.pixels),4):
                if image.pixels[i:i+4]!=idle.pixels[i:i+4]:
                    self.assertEqual((139,139,139,255),tuple(idle.pixels[i:i+4]),f'Frame {frame} paints outside the arrow at {i//4%176},{i//4//176}')
                    self.assertEqual((255,255,255,255),tuple(image.pixels[i:i+4]))

    def test_fermentation_book_preserves_physical_slots_and_container(self):
        report=read_json(ROOT/'reports/food-integrations.json')['vintage_delight']['fermenting']
        import re,json
        for row in report:
            code=(ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/{row["book_recipe"]}/register.mcfunction').read_text(encoding='utf-8')
            ingredients=json.loads(re.search(r'register.ingredients set value (.*)',code)[1])
            self.assertEqual(6+int(row['serving_container'] is not None),len(ingredients))
            self.assertTrue(all('units' not in v for v in ingredients))
            self.assertIn('cookbook/camp_oven/open',code)

    def test_source_food_and_canonical_identities(self):
        info=metadata();self.assertEqual(69,len(available_names()))
        self.assertEqual('cnk:cheese',target('vintagedelight:cheese_slice'))
        self.assertEqual('cnk:dough',target('vintagedelight:oat_dough'))
        self.assertEqual(600,info['pickle']['consumer']['nourishment_ticks'])
        self.assertEqual(17.6,info['century_egg']['food']['saturation'])
        self.assertEqual('milk_one',info['nut_milk_bottle']['consumer']['action'])
        self.assertEqual({NS+':ghost_pepper','cnk:chili_pepper'},set(Resolver().resolve({'tag':'forge:chilipepper'})))

    def test_every_source_recipe_disposed_and_fermentation_preserved(self):
        report=read_json(ROOT/'reports/food-integrations.json')['vintage_delight']
        source_rows={r['source_recipe']:r for r in report['recipes'] if r['source_file']}
        self.assertEqual(len(recipe_sources()),len(source_rows)+len(report['excluded_recipes']))
        self.assertEqual(11,len(report['fermenting']))
        for row in report['fermenting']:
            source=recipe_sources()[row['source_recipe']][1]
            self.assertEqual(source['processingTime'],row['cooking_ticks'])
            self.assertEqual([sorted(Resolver().resolve(v)) for v in source['ingredients']],row['ingredient_groups'])
            self.assertEqual(source['output'].get('count',1),row['quantity'])
            self.assertEqual(2 if 'secondaryOutput' in source else 1,len(row['outputs']))
        names=set(report['available']);self.assertFalse(any('chef' in n or 'salt_lamp' in n for n in names))

    def test_navigation_always_clickable_with_fresh_directional_scan(self):
        root=ROOT/'build/data-pack/data/cnk/function/cookbook'
        buttons=(root/'incomplete_recipe/buttons.mcfunction').read_text()
        self.assertNotIn('unless score',buttons)
        for direction,trigger in [('previous',9903),('next',9904)]:
            self.assertIn(f'trigger cnk.cookbook_buttons set {trigger}',buttons)
            code=(root/f'buttons/{direction}_incomplete_recipe.mcfunction').read_text()
            self.assertIn(f'calculate_{direction}/loop',code)
            self.assertNotIn(f'calculate_{direction}/main',code)
            self.assertLess(code.index('run return 0'),code.index('cnk.cookbook_current_page ='))

    def test_source_tree_unchanged(self):
        snapshot=read_json(ROOT/'reports/vintage-delight-source.json')
        self.assertEqual(snapshot['files'],{p.relative_to(SOURCE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCE.rglob('*') if p.is_file()})

    def test_original_texture_pixels_and_crop_assets(self):
        from vintage_delight import ASSETS,CROPS
        root=ROOT/f'build/resource-pack/assets/{NS}/textures'
        copied=[p for kind in ['item','block'] for p in (root/kind/'vintage').rglob('*.png')]
        self.assertGreater(len(copied),70)
        for p in copied:
            relative=p.relative_to(root).parts
            self.assertEqual((ASSETS/'textures'/relative[0]/Path(*relative[2:])).read_bytes(),p.read_bytes(),str(p))
        font=read_json(ROOT/f'build/resource-pack/assets/{NS}/font/icons.json')
        for provider in font['providers']:
            if provider.get('file','').split('/')[-1].removesuffix('.png') in set(available_names())|{'coal'}:
                self.assertTrue(all(0xe000<=ord(c)<=0xf8ff for row in provider['chars'] for c in row))
        report=read_json(ROOT/'reports/food-integrations.json')
        self.assertEqual({'age=0','age=1','age=2','age=3','age=4'},set(report['colonies']['states']['gearo_berry']['variants']))
        for name in CROPS:
            definition=read_json(ROOT/f'build/resource-pack/assets/{NS}/items/{name}_crop.json')
            self.assertEqual(list(range(8)),[row['threshold'] for row in definition['model']['fallback']['entries']])
            self.assertTrue((ROOT/f'build/data-pack/data/{NS}/function/crops/{name}/replace.mcfunction').exists())
