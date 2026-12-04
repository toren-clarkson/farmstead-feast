"""Native recipes where Java ingredients can identify every source input exactly."""
from copy import deepcopy
import hashlib
from catalog import CNK, NS, ROOT, canonical, generated_resources, read_json


def prototype(addon, target):
    ns,name = target.split(':')
    if ns=='minecraft':
        return {'id':target,'count':1}
    root = addon.dp if ns==NS or (addon.dp/f'data/{ns}/loot_table/food/{name}.json').exists() else ROOT/'.cache/compiled-cnk/data-pack'
    path=root/f'data/{ns}/loot_table/food/{name}.json'
    if ns==NS and not path.exists():path=root/f'data/{ns}/loot_table/materials/{name}.json'
    if ns==NS and not path.exists():path=root/f'data/{ns}/loot_table/seeds/{name}.json'
    data = read_json(path)
    entry = data['pools'][0]['entries'][0]
    components = deepcopy(next(m['components'] for m in entry['modifier'] if isinstance(m,dict) and m.get('type')=='minecraft:set_components'))
    # Native results must carry the same tooltip modifiers as the real loot item.
    for modifier in entry.get('modifier',[]):
        if isinstance(modifier,str) and modifier in ['cnk:tooltip',f'{NS}:tooltip']:
            lore=deepcopy(read_json(CNK/'cnk/data/cnk/item_modifier/tooltip.json')['lore'])
            if modifier==f'{NS}:tooltip':
                for line in lore:
                    if line.get('translate')=='cnk.tooltip':line['translate']=f'{NS}.tooltip'
            components.setdefault('minecraft:lore',[]).extend(lore)
        elif isinstance(modifier,dict) and modifier.get('type')=='minecraft:set_lore':
            if modifier.get('mode')=='append':components.setdefault('minecraft:lore',[]).extend(deepcopy(modifier['lore']))
            elif modifier.get('mode')=='replace_all':components['minecraft:lore']=deepcopy(modifier['lore'])
            else:raise ValueError('Unsupported prototype lore mode: '+str(modifier.get('mode')))
    if 'minecraft:lore' not in components:
        components['minecraft:lore']=deepcopy(read_json(CNK/'cnk/data/cnk/item_modifier/tooltip.json')['lore'])
    if ns==NS:
        for line in components['minecraft:lore']:
            if line.get('translate')=='cnk.tooltip':
                line['translate']=f'{NS}.tooltip'
    return {'id':entry['name'],'count':1,'components':components}


def native_unlock(addon, identifier, target_id):
    for _,path in sorted(generated_resources('advancement').items()):
        source=read_json(path)
        if identifier not in source.get('rewards',{}).get('recipes',[]):
            continue
        source=deepcopy(source)
        source['rewards']['recipes']=[target_id]
        for criterion in source['criteria'].values():
            if criterion['trigger']=='minecraft:recipe_unlocked':
                criterion['conditions']={'recipes':[target_id]}
        addon.json(f'data/{NS}/advancement/recipes/native/{identifier.split(":")[1]}.json',source)
        return source
    raise ValueError('Missing original recipe unlock: '+identifier)


def native_food(addon,aliases,resolver,book,available):
    active=[]
    names=['honey_cookie','nether_salad','sweet_berry_cookie','wheat_dough_from_egg']
    recipes=generated_resources('recipe')
    for name in names:
        identifier='farmersdelight:'+name
        source=read_json(recipes[identifier])
        groups=[resolver.resolve(v) for v in source['ingredients']]
        if any(not v.startswith('minecraft:') for g in groups for v in g):
            raise ValueError('Native recipe would collapse custom item identities: '+identifier)
        result=prototype(addon,canonical(source['result']['id'],aliases))
        result['count']=source['result'].get('count',1)
        output_id=f'{NS}:native/{name}'
        addon.json(f'data/{NS}/recipe/native/{name}.json',{'type':source['type'],'category':source['category'],'group':NS+':'+canonical(source['result']['id'],aliases).replace(':','/'),
            'ingredients':[sorted(g)[0] if len(g)==1 else sorted(g) for g in groups],'result':result})
        unlock=native_unlock(addon,identifier,output_id)
        book.register('native/'+name,canonical(source['result']['id'],aliases),groups,'crafting_table','desserts' if 'cookie' in name else 'light',result['count'],compress=True)
        active.append({'source_recipe':identifier,'recipe':output_id,'canonical_output':canonical(source['result']['id'],aliases),
            'quantity':result['count'],'source_criteria':unlock['criteria'],'requirements':unlock['requirements']})
    for name in ['fried_egg','fried_egg_from_smoking','fried_egg_from_campfire_cooking']:
        identifier='farmersdelight:'+name
        source=read_json(recipes[identifier])
        target=canonical(source['result']['id'],aliases)
        result=prototype(addon,target)
        result['count']=source['result']['count']
        suffix={'minecraft:smelting':'smelt','minecraft:smoking':'smoke','minecraft:campfire_cooking':'campfire'}[source['type']]
        output_id=f'cnk:fried_egg/{suffix}'
        base=read_json(CNK/f'cnk/data/cnk/recipe/fried_egg/{suffix}.json')
        serialized_time=source['cookingtime']*(2 if source['type']=='minecraft:smoking' else 1)
        addon.json(f'data/cnk/recipe/fried_egg/{suffix}.json',dict(source,ingredient=base['ingredient'],result=result,cookingtime=serialized_time))
        addon.bridges.append({'path':f'data/cnk/recipe/fried_egg/{suffix}.json',
            'base_sha256':hashlib.sha256((CNK/f'cnk/data/cnk/recipe/fried_egg/{suffix}.json').read_bytes()).hexdigest(),
            'replacement':'Preserve canonical CNK output, native recipe ID and existing egg variants. Use actual FD duration and XP; account for the target smoker speed multiplier.'})
        unlock=native_unlock(addon,identifier,output_id)
        station={'minecraft:smelting':'furnace','minecraft:smoking':'smoker','minecraft:campfire_cooking':'campfire'}[source['type']]
        book.register('native/'+name,target,[frozenset(base['ingredient'])],station,'staple',result['count'])
        active.append({'source_recipe':identifier,'recipe':output_id,'canonical_output':target,'station':station,
            'quantity':result['count'],'cooking_ticks':source['cookingtime'],'experience':source['experience'],
            'serialized_cooking_ticks':serialized_time,'accepted_ingredients':base['ingredient'],
            'adaptation':'Retain the existing canonical CNK egg and its native recipe IDs and egg variants. Adjust serialized smoker time for Minecraft 26.3 speed multiplier 2 so actual duration remains FD 100 ticks; campfire uses FD 600 ticks.',
            'source_criteria':unlock['criteria'],'requirements':unlock['requirements']})
    return {'implemented':active,'limitation':'Other native heating recipes use distinct CNK/custom ingredients on the same poisonous-potato carrier. Vanilla Ingredient cannot match their components. They remain pending; no broad carrier recipe or substitute pot cooking is emitted.'}
