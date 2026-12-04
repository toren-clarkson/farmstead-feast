import unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import CNK,NS,read_json


class SharedRegressions(unittest.TestCase):
    def test_vanilla_block_results_use_real_block_localization_keys(self):
        import re
        blocks=set(read_json(ROOT/'config/vanilla-block-labels.json')['block_items'])
        recipes=ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes'
        found_cake=False
        for p in recipes.rglob('register.mcfunction'):
            text=p.read_text()
            for prefix,name in re.findall(r'page_name set value "(item|block)\.minecraft\.([a-z_]+)"',text):
                if name in blocks:self.assertEqual('block',prefix,str(p))
                if name=='cake':found_cake=True
        self.assertFalse(found_cake)  # Native crafting belongs in its own recipe book.

    def test_corrected_cake_label_reuses_the_original_icon_font(self):
        base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
        extension=read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json')
        self.assertEqual(extension['book.item.minecraft.cake'],extension['book.block.minecraft.cake'])
        self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/paper/cake_from_milk_bottle/register.mcfunction').exists())

    def test_canonical_icon_translations_never_leak_an_extension_font(self):
        base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
        for p in (ROOT/f'build/resource-pack/assets/{NS}/lang').glob('*.json'):
            lang=read_json(p)
            for key in base:
                if key.startswith(('book.item.','book.block.')):
                    self.assertTrue(key not in lang or lang[key]==base[key],(p.name,key))
        self.assertNotIn('book.item.minecraft.iron_ingot',read_json(ROOT/f'build/resource-pack/assets/{NS}/lang/en_us.json'))

    def test_all_pan_offhand_reads_use_the_current_equipment_location(self):
        root=ROOT/f'build/data-pack/data/{NS}/function/pan'
        combined='\n'.join(p.read_text() for p in root.rglob('*.mcfunction'))
        self.assertNotIn('Slot:-106',combined)
        self.assertIn('equipment.offhand',combined)

