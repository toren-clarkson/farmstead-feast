import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from catalog import NS,read_json


class TradeTests(unittest.TestCase):
    def test_source_prices_limits_and_canonical_reuse(self):
        rows=read_json(ROOT/'reports/food-integrations.json')['trades']['offers']
        self.assertEqual(23,len(rows));self.assertEqual(21,sum(r['status']=='implemented' for r in rows))
        for row in rows:
            namespace,path=row['trade'].split(':');trade=read_json(ROOT/f'build/data-pack/data/{namespace}/villager_trade/{path}.json')
            self.assertEqual(row['cost_count'],trade['wants']['count']);self.assertEqual(row['max_uses'],trade['max_uses']);self.assertEqual(row['xp'],trade['xp']);self.assertEqual(.05,trade['reputation_discount'])
            if row['kind']=='wandering_trader':
                self.assertEqual(12 if row.get('source')=='veggiesdelight' else 1,trade['max_uses']);self.assertEqual(1 if row.get('source')=='veggiesdelight' else 12,trade['xp']);self.assertEqual('minecraft:emerald',trade['wants']['id']);self.assertEqual(1,trade['gives']['count'])
            else:
                self.assertEqual({'minecraft:item_model','minecraft:item_name'},set(trade['wants']['components']))
                self.assertEqual('minecraft:emerald',trade['gives']['id'])
                if row['status']=='retained_cnk':self.assertEqual(12,row['cost_count']);self.assertEqual(1,row['level'])
        farmers={r['item']:r for r in rows if r['kind']=='farmer'}
        self.assertEqual(26,farmers[NS+':onion']['cost_count']);self.assertEqual(16,farmers[NS+':cabbage']['cost_count']);self.assertEqual(2,farmers[NS+':cabbage']['level'])

    def test_pool_additions_never_replace_or_duplicate_canonical_trades(self):
        for level,name in [(1,'onion'),(2,'cabbage')]:
            tag=read_json(ROOT/f'build/data-pack/data/minecraft/tags/villager_trade/farmer/level_{level}.json')
            self.assertFalse(tag.get('replace',False));self.assertIn(NS+':farmer/'+name,tag['values']);self.assertEqual(8 if level==1 else 1,len(tag['values']))
        tag=read_json(ROOT/'build/data-pack/data/minecraft/tags/villager_trade/wandering_trader/common.json')
        self.assertFalse(tag.get('replace',False));self.assertEqual(12,len(tag['values']));self.assertEqual(12,len(set(tag['values'])))
