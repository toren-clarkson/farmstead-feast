import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class CookbookTabs(unittest.TestCase):
    def test_actual_drink_pages_are_registered_only_under_drinks_and_snacks(self):
        root=ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook'
        tags={p.stem:json.loads(p.read_text(encoding='utf-8'))['values'] for p in root.glob('*.json')}
        for name in ['cherry_petal_tea','torchflower_tea','pitcher_plant_tea','ancient_coffee']:
            registration='farmstead_feast:cookbook/recipes/trails_tales/'+name+'/register'
            self.assertEqual(['snacks'],[section for section,values in tags.items() if registration in values],name)
