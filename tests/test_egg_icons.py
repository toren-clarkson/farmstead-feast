import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from food_recipes import Book
class EggIconTests(unittest.TestCase):
    def test_interchangeable_eggs_use_normal_icon_without_losing_alternatives(self):
        book=Book.__new__(Book);book.entry=lambda v:{'key':'item.'+v.replace(':','.'),'font':'cnk.book:icons'}
        group=book.group({'minecraft:blue_egg','minecraft:egg','minecraft:brown_egg'})
        self.assertEqual('item.minecraft.egg',group['key']);self.assertEqual(group['key'],group['representative']);self.assertEqual(3,len(group['alternatives']))
        expanded=book.group({'minecraft:egg','minecraft:blue_egg','minecraft:brown_egg','minecraft:turtle_egg','minecraft:sniffer_egg'})
        self.assertEqual('item.minecraft.egg',expanded['key']);self.assertEqual(5,len(expanded['alternatives']))
        self.assertEqual('item.minecraft.blue_egg',book.group({'minecraft:blue_egg'})['key']);self.assertNotIn('representative',book.group({'minecraft:blue_egg'}))

    def test_built_groups_keep_normal_representative(self):
        import json
        count=0
        for path in (ROOT/'build/data-pack').rglob('register.mcfunction'):
            for line in path.read_text(encoding='utf-8').splitlines():
                if 'register.ingredients set value ' not in line:continue
                try:groups=json.loads(line.split('register.ingredients set value ',1)[1])
                except json.JSONDecodeError:continue
                for group in groups:
                    keys={a['key'] for a in group.get('alternatives',[])}
                    if 'item.minecraft.egg' in keys and len(keys)>1 and keys<={'item.minecraft.egg','item.minecraft.blue_egg','item.minecraft.brown_egg'}:
                        self.assertEqual('item.minecraft.egg',group['key'],str(path));self.assertEqual(group['key'],group['representative']);count+=1
        self.assertGreaterEqual(count,15)
