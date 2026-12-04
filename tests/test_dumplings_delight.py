import sys,unittest,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import read_json,NS
from dumplings_delight import SOURCE,ASSETS,CROPS,MERGES,metadata,recipe_sources,names,target,section
class DumplingsTests(unittest.TestCase):
    def test_complete_source_dispositions_and_canonical_items(self):
        report=read_json(ROOT/'reports/food-integrations.json')['dumplings_delight']
        self.assertEqual(33,len(report['available']));self.assertEqual(24,len(report['recipes']))
        disposed={r['source_recipe'] for r in report['recipes']}|{'dumplings_delight:'+Path(r['source']).relative_to('src/main/resources/data/dumplings_delight/recipes').as_posix().removesuffix('.json') for r in report['excluded_recipes']}
        self.assertEqual(set(recipe_sources()),disposed)
        for n,t in MERGES.items():self.assertEqual(t,target('dumplings_delight:'+n));self.assertNotIn(n,names())
    def test_original_food_pixels_and_all_crop_stages(self):
        root=ROOT/f'build/resource-pack/assets/{NS}'
        for n in names():
            self.assertTrue((root/f'items/{n}.json').exists())
            p=ASSETS/f'textures/item/{n}.png'
            if p.exists():self.assertEqual(p.read_bytes(),(root/f'textures/item/dumplings/{n}.png').read_bytes())
        for n in CROPS:
            d=read_json(root/f'items/{n}_crop.json');self.assertEqual(list(range(8)),[v['threshold'] for v in d['model']['fallback']['entries']])
        m=metadata()['pufferfish_boiled_dumpling'];self.assertEqual(.01,m['consumable']['on_consume_effects'][0]['probability'])
        self.assertEqual(17,metadata()['pork_carrot_wonton']['food']['nutrition'])
    def test_tabs_acquisition_and_source_snapshot(self):
        r=read_json(ROOT/'reports/food-integrations.json');self.assertEqual(7,r['dumplings_delight']['structure_loot_tables'])
        tabs={p.stem:read_json(p)['values'] for p in (ROOT/'build/data-pack/data/cnk/tags/function/addons/cookbook').glob('*.json')}
        for row in r['dumplings_delight']['recipes']:
            n=row['canonical_output'].split(':')[1];register=NS+':cookbook/recipes/'+row['book_recipe']+'/register'
            if row['station']=='camp_oven':self.assertIn(register,tabs[section(n)])
        self.assertEqual(read_json(ROOT/'reports/dumplings-delight-source.json')['files'],{p.relative_to(SOURCE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCE.rglob('*') if p.is_file()})
        seed=read_json(ROOT/'reports/food-integrations.json')['seed_grid'];self.assertEqual(19,len(seed['seeds']))
    def test_squid_loot_preserves_ink_and_adds_source_probability(self):
        table=read_json(ROOT/'build/data-pack/data/minecraft/loot_table/entities/squid.json');self.assertEqual('minecraft:ink_sac',table['pools'][0]['entries'][0]['name']);self.assertEqual(.5,table['pools'][1]['condition']['chance']);self.assertEqual(NS+':food/calamari',table['pools'][1]['entries'][0]['value'])
if __name__=='__main__':unittest.main()
