import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import FD,NS,read_json


class AnimalFoodTests(unittest.TestCase):
    def test_source_food_membership_and_canonical_preparations(self):
        report=read_json(ROOT/'reports/food-integrations.json')['animal_food'];manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
        self.assertEqual(report,manifest['animal_food']);self.assertEqual(7,len(report))
        expected={'cat':['cnk:salmon_fillets','cnk:cod_fillets'],'chicken':[NS+':cabbage_seeds','cnk:tomato_seeds','cnk:rice'],'parrot':[NS+':cabbage_seeds','cnk:tomato_seeds','cnk:rice'],'pig':[NS+':cabbage','cnk:tomato'],'rabbit':[NS+':cabbage']}
        for animal,items in expected.items():
            original=read_json(FD/f'src/generated/resources/data/minecraft/tags/item/{animal}_food.json')['values']
            self.assertEqual(len(original),len(report['minecraft:'+animal]['items']));self.assertEqual(items,report['minecraft:'+animal]['items'])
            for item in items:self.assertIn(item,manifest['items'])
            self.assertNotIn(NS+':cabbage_leaf',items)
        self.assertEqual('minecraft:cod',report['minecraft:cat']['proxy'])
