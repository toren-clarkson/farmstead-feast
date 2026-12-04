import unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,NS

class PanChallengeTests(unittest.TestCase):
    def test_crafting_and_ordinary_drops_are_not_explosive(self):
        recipe=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/pan.json')
        self.assertNotIn('explosive_pan',str(recipe['result']))
        loot=read_json(ROOT/'build/data-pack/data/cnk/loot_table/zzz_secret/pan.json')
        self.assertNotIn('explosive_pan',str(loot))
        challenge=read_json(ROOT/'build/data-pack/data/cnk/advancement/visible/pan.json')
        predicate=challenge['criteria']['']['conditions']['items'][0]['predicates']['minecraft:custom_data']
        self.assertEqual({NS:{'explosive_pan':True},'cnk':{'pan':True}},predicate)
