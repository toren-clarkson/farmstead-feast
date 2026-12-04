import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from catalog import read_json, NS


class RecyclingTests(unittest.TestCase):
    def test_source_recycling_and_milk_routes_are_available_without_book_icons(self):
        rows = {r['source_recipe']:r for r in read_json(ROOT/'plugin/src/main/resources/recipes.json')['recipes']}
        for metal, knife in [('iron','iron'), ('gold','golden')]:
            row = rows[f'farmersdelight:{metal}_nugget_from_blasting_knife']
            self.assertEqual('minecraft:blasting', row['type'])
            self.assertEqual([[f'cnk:{knife}_knife']], row['ingredient_groups'])
            self.assertEqual((1,100,0.1), (row['quantity'],row['cooking_ticks'],row['experience']))
        milk = rows['farmersdelight:milk_bucket_from_bottles']
        self.assertEqual([['minecraft:bucket']]+[['cnk:milk_bottle']]*4, milk['ingredient_groups'])
        self.assertEqual('minecraft:milk_bucket', milk['canonical_output'])
        self.assertFalse((ROOT/f'build/data-pack/data/{NS}/function/cookbook/recipes/paper/milk_bucket_from_bottles/register.mcfunction').exists())

    def test_bamboo_stripping_uses_straw_not_tree_bark(self):
        table = read_json(ROOT/f'build/data-pack/data/{NS}/loot_table/materials/cutting/bamboo_block.json')
        entries = [p['entries'][0] for p in table['pools']]
        self.assertEqual('minecraft:stripped_bamboo_block', entries[0]['name'])
        self.assertEqual(f'{NS}:materials/straw', entries[1]['value'])
