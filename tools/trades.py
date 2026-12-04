"""FD trading additions through Minecraft 26.3's native trade registries."""
import re
from catalog import FD,NS,ROOT,canonical,read_json
from paper_recipes import item_definition


def trades(addon,aliases):
    source=(FD/'src/main/java/vectorwing/farmersdelight/common/event/VillagerEvents.java').read_text(encoding='utf-8')
    farmers=re.findall(r'trades.get\((\d)\).add\(emeraldForItemsTrade\(ModItems\.(\w+)\.get\(\), (\d+), (\d+), (\d+)\)\)',source)
    wanderers=re.findall(r'trades.add\(itemForEmeraldTrade\(ModItems\.(\w+)\.get\(\), (\d+), (\d+)\)\)',source)
    if len(farmers)!=4 or len(wanderers)!=4:raise ValueError('Review changed FD farmer/wandering-trader source trades')
    rows=[]
    def cost(target,count):
        stack=item_definition(addon,target);components=stack['components']
        return {'id':stack['id'],'count':count,'components':{key:components[key] for key in ['minecraft:item_model','minecraft:item_name']}}
    for level,name,count,uses,xp in farmers:
        name=name.lower();target=canonical('farmersdelight:'+name,aliases);identifier=f'{NS}:farmer/{name}'
        row={'kind':'farmer','item':target,'source_count':int(count),'source_level':int(level),'status':'implemented','trade':identifier}
        if target in ['cnk:tomato','cnk:rice']:
            identifier=target;original=read_json(ROOT/f'.cache/compiled-cnk/data-pack/data/cnk/villager_trade/{target.split(":")[1]}.json')
            definition=dict(original,wants=cost(target,original['wants']['count']))
            row.update(status='retained_cnk',trade=identifier,level=1)
        else:
            definition={'wants':cost(target,int(count)),'gives':{'id':'minecraft:emerald','count':1},'max_uses':int(uses),'xp':int(xp),'reputation_discount':.05}
            addon.tag('minecraft','villager_trade',f'farmer/level_{level}',[identifier]);row['level']=int(level)
        namespace,path=identifier.split(':');addon.json(f'data/{namespace}/villager_trade/{path}.json',definition)
        rows.append(dict(row,cost_count=definition['wants']['count'],max_uses=definition['max_uses'],xp=definition['xp'],reputation_discount=definition['reputation_discount']))
    for name,uses,xp in wanderers:
        name=name.lower();target=canonical('farmersdelight:'+name,aliases);identifier=f'{NS}:wandering_trader/{name}'
        stack=item_definition(addon,target);stack['count']=1
        definition={'wants':{'id':'minecraft:emerald','count':1},'gives':stack,'max_uses':int(uses),'xp':int(xp),'reputation_discount':.05}
        addon.json(f'data/{NS}/villager_trade/wandering_trader/{name}.json',definition)
        addon.tag('minecraft','villager_trade','wandering_trader/common',[identifier])
        rows.append({'kind':'wandering_trader','item':target,'trade':identifier,'cost_count':1,'max_uses':int(uses),'xp':int(xp),'reputation_discount':.05,'status':'implemented'})
    addon.changes.append({'path':f'data/{NS}/villager_trade/*','kind':'source_villager_trades',
        'source':'FD VillagerEvents farmer/wanderer lists and BasicItemListing helpers; original CNK rice/tomato offers and native 26.3 villager_trade tags.',
        'detail':'Append novice onion purchases (26 for one emerald, 16 uses, 2 XP) and apprentice cabbage purchases (16 for one emerald, 16 uses, 5 XP). Wandering traders may sell one cabbage seed, tomato seed, rice or onion for one emerald, one use and 12 XP, matching the source helper arguments; all use 0.05 reputation discount. Retain the canonical CNK tomato/rice novice offers, 12 crops for one emerald, 16 uses and 2 XP, instead of duplicate FD 26/20-crop offers. Append to existing native pools without replacing vanilla or CNK entries; preserve native random selection, restocking and discounts. No new book text/art.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/TradeIngredients.java','kind':'canonical_trade_input_compatibility',
        'source':'Native TradeCost component predicates; original CNK rice offer hard-codes obsolete medium composting, while canonical rice now uses source FD low composting.',
        'detail':'Match known farmer crop costs by canonical carrier, item model and item name instead of mutable food/lore/compost data. New trade definitions and existing farmer offers use the same rule; normalize old costs on merchant open without changing prices, uses, demand, discounts, XP, outputs or other trades. Custom player names and extra item data remain accepted; unrelated crops/carriers are rejected. Merchant cost previews retain original item names/models.'})
    return {'offers':rows,'implemented':6,'retained_cnk':2,'selection':'Append to native randomized pools; existing saved offers remain intact.'}
