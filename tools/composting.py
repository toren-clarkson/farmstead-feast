"""Apply FD compost chances to canonical items, using native 26.3 providers."""
from catalog import FD,NS,ROOT,canonical,read_json,write_json

LAYERS={.1:NS+':compostable/very_low',.3:'minecraft:compostable/low',.5:'minecraft:compostable/low_medium',.65:'minecraft:compostable/medium',.85:'minecraft:compostable/medium_high',1.0:'minecraft:compostable/always_add_one'}


def composting(addon,aliases):
    source=read_json(FD/'src/generated/resources/data/neoforge/data_maps/item/compostables.json')['values']
    chances={canonical(item,aliases):row['chance'] for item,row in source.items()}
    from veggies_delight import compost_chances
    chances.update(compost_chances())
    from dumplings_delight import compost_chances as dumpling_chances
    chances.update(dumpling_chances())
    addon.json(f'data/{NS}/context_int_provider/compostable/very_low.json',{'type':'minecraft:number_dispatcher','cases':[{'condition':{'type':'minecraft:match_block','blocks':'minecraft:composter','state':{'level':'0'}},'value':1}],'default':{'type':'minecraft:weighted_list','distribution':[{'data':1,'weight':10},{'data':0,'weight':90}]}})
    implemented=set()
    def update(node):
        if isinstance(node,dict):
            components=node.get('components',{})
            data=components.get('minecraft:custom_data',{}) if isinstance(components,dict) else {}
            kind=data.get(NS,{}).get('id')
            target=NS+':'+kind if kind else 'cnk:'+data.get('cnk',{}).get('ingredient',{}).get('type','')
            if target in chances and (node.get('type')=='minecraft:set_components' or 'id' in node):
                components.pop('!minecraft:compostable',None)
                components['minecraft:compostable']={'layers':LAYERS[chances[target]]}
                implemented.add(target)
            for value in node.values():update(value)
        elif isinstance(node,list):
            for value in node:update(value)
    # Override only matching canonical loot/results, including nested CNK paths.
    for folder in ['loot_table','recipe']:
        base=ROOT/'.cache/compiled-cnk/data-pack/data/cnk'/folder
        for path in sorted(base.rglob('*.json')):
            relative=path.relative_to(ROOT/'.cache/compiled-cnk/data-pack');destination=addon.dp/relative
            data=read_json(destination if destination.exists() else path);before=str(data);update(data)
            if str(data)!=before:write_json(destination,data)
    for path in sorted(addon.dp.rglob('*.json')):
        data=read_json(path);before=str(data);update(data)
        if str(data)!=before:write_json(path,data)
    filters=[];criteria={}
    for index,target in enumerate(sorted(implemented)):
        namespace,name=target.split(':')
        selector={NS:{'id':name}} if namespace==NS else {'cnk':{'ingredient':{'type':name}}}
        component={'layers':LAYERS[chances[target]]}
        filters.append({'type':'minecraft:filtered','item_filter':{'predicates':{'minecraft:custom_data':selector}},'on_pass':{
            'type':'minecraft:filtered','item_filter':{'components':{'minecraft:compostable':component}},'on_fail':{
                'type':'minecraft:set_components','components':{'minecraft:compostable':component}}}})
        criteria[str(index)]={'trigger':'minecraft:inventory_changed','conditions':{'items':[{'predicates':{'minecraft:custom_data':selector}}]}}
    addon.json(f'data/{NS}/item_modifier/composting/refresh.json',{'type':'minecraft:sequence','functions':filters})
    addon.json(f'data/{NS}/advancement/composting/refresh.json',{'criteria':criteria,'requirements':[list(criteria)],'rewards':{'function':f'{NS}:composting/refresh'}})
    addon.function('composting/refresh',[
        *[f'item modify entity @s {slots} {NS}:composting/refresh' for slots in ['hotbar.*','inventory.*','weapon.offhand','armor.head']],
        f'advancement revoke @s only {NS}:composting/refresh'])
    addon.function('composting/load',f'execute as @a run function {NS}:composting/refresh')
    addon.tag('minecraft','function','load',[f'{NS}:composting/load'])
    addon.changes.append({'path':f'data/{NS}/item_modifier/composting/refresh.json','kind':'source_composting',
        'source':'FD generated NeoForge item/compostables data map; native Minecraft 26.3 compostable context providers.',
        'detail':'Apply exact source chances to implemented canonical foods, crops, seeds and materials, including original CNK loot and native recipe results. Native composters preserve the guaranteed first layer, hopper input, bone-meal output and native consumption. Give native composter use priority over whole-feast placement unless sneaking. Refresh old inventory copies on load/inventory changes without changing names, counts, lore, meals or other components. Deferred plants/colonies remain pending; no new book text/art.'})
    return {'implemented':{target:chances[target] for target in sorted(implemented)},
        'pending':[item for item in source if canonical(item,aliases) not in implemented],
        'providers':{str(chance):name for chance,name in LAYERS.items()}}
