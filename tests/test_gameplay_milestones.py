import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DP=ROOT/'build/data-pack/data'
FD=ROOT/'full repos/FarmersDelight/src/generated/resources/data/farmersdelight/advancement/main'


class GameplayMilestones(unittest.TestCase):
    def test_original_checklist_rewards_and_placement_conditions(self):
        for name in ['place_campfire','place_cooking_pot','place_skillet','use_cutting_board','plant_rice','plant_all_crops']:
            original=json.loads((FD/(name+'.json')).read_text(encoding='utf-8'))
            actual=json.loads((DP/'farmstead_feast/advancement/main'/(name+'.json')).read_text(encoding='utf-8'))
            self.assertEqual(original['requirements'],actual['requirements'])
            self.assertEqual(original.get('rewards'),actual.get('rewards'))
            self.assertEqual(original['display'].get('frame'),actual['display'].get('frame'))
            for key,criterion in original['criteria'].items():
                if criterion['trigger']=='minecraft:placed_block' and criterion['conditions']['location'][0]['block'].startswith('minecraft:'):
                    self.assertEqual({'trigger':'minecraft:impossible'},actual['criteria'][key])
                    manifest=json.loads((ROOT/'plugin/src/main/resources/recipes.json').read_text(encoding='utf-8'))
                    self.assertIn({'advancement':'farmstead_feast:main/'+name,'criterion':key,'block':criterion['conditions']['location'][0]['block']},manifest['placements'])
                else:self.assertEqual({'trigger':'minecraft:impossible'},actual['criteria'][key])
        self.assertEqual(19,len(actual['criteria']))

    def test_custom_planting_awards_only_after_success(self):
        for crop in ['onion','cabbage','rice','tomato']:
            path=DP/('cnk/function/seeds' if crop in ['rice','tomato'] else 'farmstead_feast/function/crops')/crop/'place.mcfunction'
            text=path.read_text(encoding='utf-8')
            award='execute if entity @s[type=minecraft:player] run advancement grant @s only farmstead_feast:main/plant_all_crops '+crop
            self.assertIn(award,text);self.assertLess(text.index('run return fail'),text.index(award));self.assertLess(text.index('run summon item_display'),text.index(award))
        hook=json.loads((DP/'cnk/tags/function/addons/on_chef/cutting_board.json').read_text(encoding='utf-8'))
        self.assertIn('farmstead_feast:advancements/cutting_board',hook['values'])
