import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,CNK,read_json


class SeedGridTests(unittest.TestCase):
    def test_centered_diagram_rows_share_width_and_keep_sources_inside_page(self):
        import re
        from book_layout import base_advances,bitmap_advance
        root=ROOT/'build/resource-pack/assets'
        font=read_json(root/f'{NS}/font/seed_page.json');advances=base_advances()
        for p in font['providers']:
            if p['type']=='space':advances.update(p['advances'])
            elif p['type']=='bitmap':
                for row in p['chars']:
                    for char in row:advances[char]=bitmap_advance(p,char,root if p['file'].startswith(NS+':') else CNK/'cnk/assets')
        grid=read_json(root/f'{NS}/lang/en_us.json')[f'book.{NS}.crop_seeds'].splitlines()
        for y in range(4,17):
            x=0
            for token in re.findall(r'%\d+\$s|.',grid[y]):
                if token.startswith('%'):
                    arg=int(token[1:-2])
                    if not 9<=arg<=15:
                        self.assertGreaterEqual(x,57)
                        self.assertLessEqual(x+18,156,'Seed frame touches the paper edge')
                    x+=17 if 9<=arg<=15 else 18
                else:
                    if token in ['\ue120','\ue121','\ua023']:self.assertGreaterEqual(x,35,'Source drawing extends outside page')
                    x+=advances.get(token,0)
            self.assertLessEqual(x,211-2*4,"Minecraft dialog padding would wrap this row")
            self.assertEqual(201,x,f'Row {y} would center differently from the ingredient grid')
        self.assertIn('\ue120',grid[12]);self.assertIn('%8$s',grid[16])
        self.assertEqual(24,next(p['height'] for p in font['providers'] if p.get('chars')==['\ue121']))

    def test_added_seeds_share_the_original_grid_and_discovery_keys(self):
        language=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
        grid=language[f'book.{NS}.crop_seeds']
        self.assertIn('%2$s',grid);self.assertIn('%3$s',grid)
        self.assertIn('%4$s',grid)
        self.assertIn('%5$s',grid);self.assertIn('%8$s',grid);self.assertIn('%18$s',grid);self.assertIn('%19$s',grid)
        self.assertIn('%6$s',grid);self.assertIn('%7$s',grid)
        self.assertIn('\ue120',grid)
        registration=(ROOT/f'build/data-pack/data/{NS}/function/cookbook/pages/seed_grid/register.mcfunction').read_text()
        self.assertIn(f'item.{NS}.onion',registration)
        self.assertIn(f'item.{NS}.cabbage_seeds',registration)
        self.assertIn(f'item.{NS}.lantern_fruit_seeds',registration)
        for seed in ['cucumber_seeds','ghost_pepper_seeds','peanut','oat_seeds']:self.assertIn(f'item.{NS}.{seed}',registration)
        self.assertIn('static_title set value true',registration)

    def test_seed_grid_uses_public_addon_registration_once(self):
        self.assertFalse((ROOT/'build/data-pack/data/cnk/function/cookbook/pages/crop_seeds/register.mcfunction').exists())
        front=read_json(ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook/front.json')['values']
        self.assertEqual(1,front.count(f'{NS}:cookbook/pages/seed_grid/register'))
        self.assertFalse(any('onion_seeds/register' in v or 'cabbage_seeds/register' in v for v in front))

    def test_background_uses_modern_asset_identifier_and_fd_bricks(self):
        root=read_json(ROOT/f'build/data-pack/data/{NS}/advancement/main/root.json')
        self.assertEqual('minecraft:block/bricks',root['display']['background'])

    def test_camp_matrix_has_touching_columns_and_no_pot_or_arrow(self):
        lang=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
        page=lang['book.cnk.camp_oven_recipe']
        self.assertNotIn('\ue651',page);self.assertNotIn('\ue652',page)
        self.assertIn('\ue653',page)

    def test_custom_recipe_pages_preserve_current_cnk_chrome(self):
        from book_layout import tab_positions
        base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
        language=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
        for count in range(6,10):
            page=language[f'book.cnk.{count}_recipe'].split('\n')
            self.assertEqual(base['book.cnk.5_recipe'].split('\n')[:3],page[:3])
            self.assertEqual('\ub013'+''.join(f'%{n}$s' for n in range(count+4,count+11)),page[3])
            self.assertNotIn('\ua058','\n'.join(page),'Removed upstream page glyph')
        page=language['book.cnk.camp_oven_recipe'].split('\n')
        self.assertEqual(base['book.cnk.5_recipe'].split('\n')[:3],page[:3])
        self.assertIn('%20$s',page[17]);self.assertIn('%21$s',page[18])

    def test_large_recipe_station_fits_between_inputs_and_result(self):
        font=read_json(ROOT/f'build/resource-pack/assets/{NS}/font/grid_page.json')
        station=next(p for p in font['providers'] if p.get('chars')==['\uc998'])
        self.assertEqual(40,station['height']);self.assertEqual(39,station['ascent'])
        self.assertGreater(14*9-station['ascent'],9*9+2)
        self.assertLessEqual(14*9-station['ascent']+station['height'],16*9-15)

    def test_large_and_station_diagrams_fit_the_actual_dialog_text_area(self):
        import re
        from book_layout import base_advances,bitmap_advance
        assets=ROOT/'build/resource-pack/assets'
        language=read_json(assets/f'{NS}/lang/en_us.json')
        for name,keys in [('grid_page',[f'book.cnk.{count}_recipe' for count in range(6,10)]),('camp_oven_page',['book.cnk.camp_oven_recipe'])]:
            advances=base_advances()
            for provider in read_json(assets/f'{NS}/font/{name}.json')['providers']:
                if provider['type']=='space':advances.update(provider['advances'])
                elif provider['type']=='bitmap':
                    for row in provider['chars']:
                        for char in row:advances[char]=bitmap_advance(provider,char,assets if provider['file'].startswith(NS+':') else CNK/'cnk/assets')
            for key in keys:
                for row in [5,7,9]:
                    width=0
                    for token in re.findall(r'%\d+\$s|.',language[key].split('\n')[row]):
                        width+=18 if token.startswith('%') else advances[token]
                        self.assertLessEqual(width,211-2*4,f'{key} row {row} wraps inside the plain-message widget')
                    self.assertEqual(201,width)
