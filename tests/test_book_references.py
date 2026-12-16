import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from catalog import ROOT,CNK

def effective(relative):
    path=ROOT/"build/data-pack/data"/relative
    if not path.exists():path=CNK/"cnk/data"/relative
    return path.read_text(encoding="utf-8")

class BookReferenceTests(unittest.TestCase):
    def test_every_emitted_ingredient_reference_has_a_dispatch_route(self):
        switch=effective('cnk/function/cookbook/buttons/switch.mcfunction')
        for position in range(1,20):
            self.assertRegex(switch,rf'matches 991{position} run function [^\n]+reference_{position}(?:\n|$)')

    def test_click_resolves_same_per_player_ingredients_as_renderer(self):
        for position in range(1,6):
            handler=effective(f'cnk/function/cookbook/buttons/reference_{position}.mcfunction')
            self.assertIn('function farmstead_feast:cookbook/references/resolve',handler)
            self.assertIn(f'cookbook.current_page.ingredients[{position-1}].key',handler)
