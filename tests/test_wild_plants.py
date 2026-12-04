import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build import Addon
from catalog import NS,read_json,write_json,inventory
from wild_plants import wild_plants,convert_loot,NAMES,STEW


class WildPlantAssets(unittest.TestCase):
    def test_original_assets_drops_discovery_and_biome_filters(self):
        with tempfile.TemporaryDirectory() as folder:
            addon=Addon(Path(folder));write_json(addon.rp/f'assets/{NS}/font/icons.json',{'providers':[]})
            report=wild_plants(addon,inventory()['merges'])
            self.assertEqual(NAMES,set(report['available']))
            self.assertEqual({'half=lower','half=upper'},set(report['states']['wild_rice']['variants']))
            self.assertEqual(6,len(report['stew_effects']))
            self.assertEqual({'id':'minecraft:strength','duration':120},report['stew_effects']['wild_cabbages'])
            for name in NAMES:
                loot=read_json(addon.dp/f'data/{NS}/loot_table/wild_plants/{name}.json')
                self.assertEqual('minecraft:block',loot['type'])
                text=str(loot)
                self.assertNotIn('farmersdelight:',text);self.assertNotIn('neoforge:',text)
                discovery=read_json(addon.dp/f'data/{NS}/advancement/cookbook/{name}/item.json')
                self.assertEqual('minecraft:chiseled_bookshelf',discovery['criteria']['requirement']['conditions']['items'][0]['items'])
            rice=read_json(addon.dp/f'data/{NS}/loot_table/wild_plants/wild_rice.json')
            self.assertEqual(1,len(rice['pools']))
            self.assertIn('cnk:seeds/rice_seeds',str(rice))
            self.assertIn('is_wet/overworld',report['common_biome_tags']['tags'])
            wet=read_json(addon.dp/'data/c/tags/worldgen/biome/is_wet/overworld.json')
            self.assertIn('minecraft:swamp',wet['values'])
            self.assertEqual(.4,report['modifiers']['wild_carrots']['min_temperature'])
            self.assertEqual(120,report['placed']['patch_wild_carrots']['placement'][0]['chance'])

    def test_unhandled_tool_and_block_state_conditions_cannot_silently_migrate(self):
        for condition in [{'condition':'neoforge:can_item_perform_ability','ability':'other'},
                          {'condition':'minecraft:block_state_property','block':'farmersdelight:wild_rice'}]:
            with self.assertRaises(ValueError):convert_loot(condition,{})
