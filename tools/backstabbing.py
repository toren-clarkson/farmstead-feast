"""Original Backstabbing definition; Paper supplies its component-aware condition."""
from catalog import FD,NS,read_json,write_json

def backstabbing(addon):
    definition=read_json(FD/'src/generated/resources/data/farmersdelight/enchantment/backstabbing.json')
    definition['description']['translate']=f'enchantment.{NS}.backstabbing'
    definition['supported_items']=['minecraft:'+material+'_sword' for material in ['wooden','stone','iron','golden','diamond','netherite']]
    definition['effects']={}
    addon.json(f'data/{NS}/enchantment/backstabbing.json',definition)
    addon.tag('minecraft','enchantment','non_treasure',[NS+':backstabbing'])
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source=read_json(path);key='enchantment.farmersdelight.backstabbing'
        if key in source:
            target=addon.rp/f'assets/{NS}/lang/{path.name}';data=read_json(target) if target.exists() else {};data[key.replace('farmersdelight',NS)]=source[key];write_json(target,data)
    addon.changes.append({'path':f'data/{NS}/enchantment/backstabbing.json','kind':'source_enchantment','source':'FD generated Backstabbing definition and BackstabbingEnchantment.java','detail':'Retain source levels, weight, enchantment costs, anvil cost, translations and non-treasure acquisition. Paper filters table candidates by canonical CNK knife components and applies the original normalized-position cone and 1.4/1.6/1.8 multipliers; native vanilla carrier IDs alone cannot distinguish a knife from a sword.'})
