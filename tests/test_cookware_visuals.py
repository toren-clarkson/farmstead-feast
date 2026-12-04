import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,CNK,NS,read_json
from png_image import Raster


class CookwareVisuals(unittest.TestCase):
    def test_portable_oven_fill_bar_and_handle_keep_source_assets(self):
        original=FD/'src/main/resources/assets/farmersdelight'
        output=ROOT/f'build/resource-pack/assets/{NS}'
        self.assertEqual(read_json(original/'models/block/cooking_pot_handle.json')['elements'],read_json(output/'models/block/camp_oven_handle.json')['elements'])
        self.assertEqual((original/'textures/block/cooking_pot_handle.png').read_bytes(),(output/'textures/block/cooking_pot_handle.png').read_bytes())
        icon=Raster.open(original/'textures/item/cooking_pot.png')
        for width in range(14):
            image=Raster.open(output/f'textures/item/camp_oven_fill/{width}.png')
            for y in range(16):
                for x in range(16):
                    at=(y*16+x)*4
                    expected=bytes((102,102,255,255)) if width and y==13 and 2<=x<2+width else bytes((0,0,0,255)) if width and y in [13,14] and 2<=x<15 else icon.pixels[at:at+4]
                    self.assertEqual(expected,image.pixels[at:at+4])
    def test_trays_keep_original_geometry_and_texture_pixels(self):
        original=FD/'src/main/resources/assets/farmersdelight'
        output=ROOT/f'build/resource-pack/assets/{NS}'
        for source,target in [('skillet_tray','skillet_tray'),('cooking_pot_tray','camp_oven_tray')]:
            a=read_json(original/f'models/block/{source}.json');b=read_json(output/f'models/block/{target}.json')
            self.assertEqual(a['elements'],b['elements'])
        for name in ['heating_tray_side','heating_tray_top']:
            self.assertEqual((original/f'textures/block/{name}.png').read_bytes(),(output/f'textures/block/{name}.png').read_bytes())

    def test_gui_frames_use_original_heat_pixels_and_vanilla_slot_positions(self):
        original=Raster.open(FD/'src/main/resources/assets/farmersdelight/textures/gui/cooking_pot.png')
        output=ROOT/f'build/resource-pack/assets/{NS}/textures/gui/camp_oven'
        for heat in range(2):
            for progress in range(25):
                image=Raster.open(output/f'{heat}_{progress}.png');self.assertEqual((176,166),image.size)
                # First input and bowl are aligned with native chest slots 1 and 23.
                for ox,oy,x,y in [(29,16,25,17),(91,54,97,53),(123,54,133,53)]:
                    for row in range(18):
                        a=((oy+row)*original.size[0]+ox)*4;b=((y+row)*176+x)*4
                        self.assertEqual(original.pixels[a:a+72],image.pixels[b:b+72])
                if heat:
                    for row in range(15):
                        a=(row*original.size[0]+176)*4;b=((54+row)*176+44)*4
                        self.assertEqual(original.pixels[a:a+68],image.pixels[b:b+68])

    def test_pan_progress_matches_fd_bar_width_and_color(self):
        for progress in range(14):
            image=Raster.open(ROOT/f'build/resource-pack/assets/{NS}/textures/item/pan_feedback/{progress}.png')
            row=[tuple(image.pixels[(13*16+x)*4:(13*16+x+1)*4]) for x in range(2,16)]
            self.assertEqual(progress,row.count((255,139,79,255)))
            self.assertEqual(14-progress,row.count((0,0,0,255)))
        model=read_json(ROOT/f'build/resource-pack/assets/{NS}/items/pan_feedback.json')
        self.assertEqual(13,len(model['model']['fallback']['entries']))

    def test_native_pan_placement_has_no_stepped_ray_fallback(self):
        functions=ROOT/f'build/data-pack/data/{NS}/function/pan'
        self.assertFalse((functions/'held/ray.mcfunction').exists())
        place=(functions/'held/place.mcfunction').read_text()
        self.assertIn('positioned $(x) $(y) $(z)',place)
        self.assertIn('pan/read_$(hand)',place)
