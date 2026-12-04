import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

class NetherTests(unittest.TestCase):
    def test_source_food_properties(self):
        from nethers_delight import metadata,model
        food=metadata()
        self.assertEqual(14,len(food))
        self.assertEqual(25.2,food['plate_of_stuffed_hoglin_snout']['food']['saturation'])
        self.assertEqual(4800,food['plate_of_stuffed_hoglin_snout']['consumer']['nourishment_ticks'])
        self.assertEqual(.35,food['ground_strider']['consumable']['on_consume_effects'][1]['probability'])
        self.assertEqual(.8,food['hoglin_ear']['consumable']['consume_seconds'])
        with self.assertRaises(ValueError):model(None,'nethersdelight:../../outside')

    def test_all_content_is_obtainable_without_optional_mechanics(self):
        report=json.loads((ROOT/'reports/food-integrations.json').read_text())
        expansion=report['nethers_delight']
        from nethers_delight import registered
        self.assertEqual(set(registered()),{r['source'].split(':')[1] for r in expansion['items']})
        known={v for r in expansion['recipes'] for g in r['ingredient_groups'] for v in g if not v.startswith('farmstead_feast:')}
        known.update(['farmstead_feast:ham','farmstead_feast:nether_salad','farmstead_feast:hoglin_loin','farmstead_feast:hoglin_hide','farmstead_feast:strider_slice','farmstead_feast:propelpearl','farmstead_feast:propelplant_cane'])
        for _ in expansion['available']:
            for row in expansion['recipes']:
                if all(known.intersection(g) for g in row['ingredient_groups']):known.add(row['canonical_output'])
            for feast in report['feasts']['definitions']:
                if feast['item'] in known:known.update(feast['servings'])
        self.assertFalse({'farmstead_feast:'+n for n in expansion['available']}-known)

    def test_prep_counts_containers_and_generics(self):
        report=json.loads((ROOT/'reports/food-integrations.json').read_text())
        recipes=report['nethers_delight']['recipes']
        raw=next(r for r in recipes if r['canonical_output']=='farmstead_feast:raw_stuffed_hoglin')
        self.assertEqual(9,len(raw['ingredient_groups']))
        self.assertEqual(2,raw['ingredient_groups'].count(['farmstead_feast:hoglin_loin']))
        self.assertEqual(2,raw['ingredient_groups'].count(['farmstead_feast:ham']))
        feast=next(r for r in report['feasts']['definitions'] if r['source']=='stuffed_hoglin')
        self.assertEqual(11,len(feast['servings']))
        self.assertEqual(['farmstead_feast:hoglin_ear']*2,feast['servings'][-2:])
        self.assertEqual(['minecraft:bone']*2,feast['drops']['0'])
        gelatin=next(r for r in report['camp_oven']['implemented_definitions'] if r['canonical_output']=='farmstead_feast:magma_gelatin')
        self.assertEqual('minecraft:lava_bucket',gelatin['serving_container'])
        manifest=json.loads((ROOT/'plugin/src/main/resources/recipes.json').read_text())
        self.assertIn(gelatin['serving_container'],manifest['items'])
        self.assertEqual('minecraft:bucket',gelatin['stack']['components']['minecraft:use_remainder']['id'])
        alternatives=[set(g) for r in report['camp_oven']['cnk_compatibility'] for g in r['ingredient_groups']]
        self.assertTrue(any({'farmstead_feast:hoglin_loin','farmstead_feast:strider_slice','farmstead_feast:ground_strider'}<=g for g in alternatives))
