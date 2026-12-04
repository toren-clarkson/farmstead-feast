import unittest
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,FD,NS,generated_resources
from station_recipes import station_prototype


class StationRecipeTests(unittest.TestCase):
    def test_station_recipes_preserve_cnk_placeable_components_and_fd_shape(self):
        report=read_json(ROOT/'reports/food-integrations.json')['station_recipes']['implemented']
        self.assertEqual(3,len(report))
        sources=generated_resources('recipe')
        for row in report:
            name=row['canonical_output'].split(':')[1]
            actual=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/stations/{name}.json')
            original=read_json(sources[row['source_recipe']])
            self.assertEqual(original['pattern'],actual['pattern'])
            from camp_oven import prototype as camp_prototype
            self.assertEqual(camp_prototype() if name=='camp_oven' else station_prototype(name),actual['result'])
            self.assertEqual(row['ingredient_units'],sum(c!=' ' for line in original['pattern'] for c in line))
            self.assertNotIn('poisonous_potato',str(actual['key']))

    def test_native_station_unlocks_retain_the_original_conditions(self):
        sources=generated_resources('advancement')
        for name in ['cooking_pot','cutting_board','stove']:
            identifier='farmersdelight:'+name
            source=next(read_json(p) for p in sources.values() if identifier in read_json(p).get('rewards',{}).get('recipes',[]))
            actual=read_json(ROOT/f'build/data-pack/data/{NS}/advancement/recipes/native/{name}.json')
            self.assertEqual(source['requirements'],actual['requirements'])
            self.assertEqual([f'{NS}:stations/'+('camp_oven' if name=='cooking_pot' else name)],actual['rewards']['recipes'])
            for key,condition in source['criteria'].items():
                if condition['trigger']=='minecraft:inventory_changed':self.assertEqual(condition,actual['criteria'][key])

    def test_cutting_board_accepts_every_target_plank(self):
        planks=read_json(ROOT/'config/vanilla-ingredient-tags.json')['tags']['minecraft:planks']
        report=read_json(ROOT/'reports/food-integrations.json')['station_recipes']['implemented']
        board=next(r for r in report if r['canonical_output']=='cnk:cutting_board')
        self.assertEqual(planks,board['accepted_keys']['#'])
        self.assertIn('minecraft:poplar_planks',planks)

    def test_canonical_station_alternatives_share_native_groups(self):
        for name in ['cutting_board','stove']:
            base=read_json(ROOT/f'build/data-pack/data/cnk/recipe/{name}.json')
            added=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/stations/{name}.json')
            self.assertEqual(f'{NS}:cnk/{name}',base['group'])
            self.assertEqual(base['group'],added['group'])
        oven=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/stations/camp_oven.json')
        self.assertEqual(f'{NS}:{NS}/camp_oven',oven['group'])
        for source,target in [('flint_knife','stone_knife'),('iron_knife','iron_knife'),('golden_knife','golden_knife'),('diamond_knife','diamond_knife')]:
            base=read_json(ROOT/f'build/data-pack/data/cnk/recipe/{target}.json')
            added=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/{source}.json')
            self.assertEqual(f'{NS}:cnk/{target}',base['group'])
            self.assertEqual((base['group'],base['category']),(added['group'],added['category']))
