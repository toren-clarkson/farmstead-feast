"""Extend CNK's Pan with FD skillet recipes, stack cooking and held cooking."""

from __future__ import annotations

import json
import math
import shutil

from catalog import CNK, FD, NS, ROOT, canonical, generated_resources, read_json, write_json
from ingredients import ingredient_pattern
from png_image import Raster


def cooking_time(original, fire_aspect=0):
    # Exact SkilletBlock.getSkilletCookingTime arithmetic (whole seconds).
    return max(60, min(original, math.floor((original // 20) * (0.2 - fire_aspect * 0.05)) * 20))


def cooking_routes(aliases, resolver, available):
    result = []
    for identifier, path in sorted(generated_resources('recipe').items()):
        recipe = read_json(path)
        if recipe['type'] != 'minecraft:campfire_cooking':
            continue
        output = recipe['result']['id']
        target = canonical(output, aliases)
        if target.startswith(NS + ':') and target.split(':')[1] not in available:
            continue
        result.append({'source': identifier, 'inputs': sorted(resolver.resolve(recipe['ingredient'])),
                       'output': target, 'count': recipe['result'].get('count', 1),
                       'original_ticks': recipe.get('cookingtime', 600)})
    # Read the actual target game's vanilla recipes, rather than guessing them.
    for entry in read_json(ROOT / 'config/vanilla-campfire-recipes.json')['recipes']:
        recipe = entry['recipe']
        ingredient = recipe['ingredient']
        inputs = [ingredient] if isinstance(ingredient, str) and not ingredient.startswith('#') else []
        if not inputs:
            continue
        output = recipe['result']
        result.append({'source': entry['id'], 'inputs': inputs,
                       'output': output['id'], 'count': output.get('count', 1),
                       'original_ticks': recipe.get('cookingtime', 600)})
    from more_delight import campfire_routes
    result.extend(campfire_routes())
    from ends_delight import campfire_routes as end_routes
    result.extend(end_routes())
    from barbeques_delight import campfire_routes as barbeque_routes
    result.extend(barbeque_routes())
    from vintage_delight import campfire_routes as vintage_routes
    result.extend(vintage_routes())
    from veggies_delight import campfire_routes as veggie_routes
    result.extend(veggie_routes())
    return result


def skillet(addon, aliases, resolver, book, available):
    routes = cooking_routes(aliases, resolver, available)
    consumable = {'consume_seconds': 2147483648, 'animation': 'block',
                  'sound': 'minecraft:intentionally_empty', 'has_consume_particles': False}
    pan = read_json(CNK / 'cnk/data/cnk/loot_table/zzz_secret/pan.json')
    components = pan['pools'][0]['entries'][0]['modifier'][0]['components']
    components['minecraft:consumable'] = consumable
    addon.json('data/cnk/loot_table/zzz_secret/pan.json', pan)
    import hashlib
    addon.bridges.append({'path': 'data/cnk/loot_table/zzz_secret/pan.json', 'base_sha256': hashlib.sha256((CNK / 'cnk/data/cnk/loot_table/zzz_secret/pan.json').read_bytes()).hexdigest(), 'replacement': 'Preserve the canonical Pan and all its properties; add the held-use component.'})
    addon.json(f'data/{NS}/item_modifier/pan_use.json', {'type': 'minecraft:set_components', 'components': {'minecraft:consumable': consumable}})
    addon.json(f'data/{NS}/recipe/pan.json', {'type': 'minecraft:crafting_shaped', 'category': 'equipment',
               'key': {'#': 'minecraft:iron_ingot', '/': 'minecraft:brick'},
               'pattern': [' ##', ' ##', '/  '],
               'result': {'id': 'minecraft:copper_sword', 'count': 1, 'components': dict(components, **{'minecraft:lore': read_json(CNK / 'cnk/data/cnk/item_modifier/tooltip.json')['lore']})}})
    addon.json(f'data/{NS}/loot_table/pan/explosive.json', {'pools':[{'rolls':1,'entries':[
        {'type':'minecraft:loot_table','value':'cnk:zzz_secret/pan','modifier':[
            {'type':'minecraft:set_custom_data','tag':{NS:{'explosive_pan':True}}}]}]}]})
    challenge=read_json(CNK/'cnk/data/cnk/advancement/visible/pan.json')
    challenge['criteria']['']['conditions']['items'][0]['predicates']['minecraft:custom_data'][NS]={'explosive_pan':True}
    addon.json('data/cnk/advancement/visible/pan.json',challenge)
    relative='recipes/cooking_pot/pan.mcfunction'
    original=(CNK/'cnk/data/cnk/function'/relative).read_text(encoding='utf-8')
    target=addon.dp/'data/cnk/function'/relative;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(original.replace('loot cnk:zzz_secret/pan',f'loot {NS}:pan/explosive'),encoding='utf-8')
    addon.bridges.append({'path':'data/cnk/function/'+relative,'base_sha256':hashlib.sha256((CNK/'cnk/data/cnk/function'/relative).read_bytes()).hexdigest(),
                          'replacement':'Keep the original explosive stove recipe and mark only its pan output for Kitchen Confidential.'})
    addon.changes.append({'path':'data/cnk/advancement/visible/pan.json','kind':'explosive_pan_challenge_provenance',
        'source':'Original CNK visible/pan inventory criterion, challenge text and recipes/cooking_pot/pan explosion route; user request.',
        'detail':'Preserve upstream challenge wording/appearance and ordinary Pan crafting. Require explosive-recipe provenance on the obtained Pan; normal crafting and place/break cannot earn the challenge. Existing completed progress is preserved.'})
    addon.json(f'data/{NS}/advancement/recipes/pan.json', {'parent': 'minecraft:recipes/root', 'criteria': {
        'has_brick': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': 'minecraft:brick'}]}},
        'has_the_recipe': {'trigger': 'minecraft:recipe_unlocked', 'conditions': {'recipes': [f'{NS}:pan']}}},
        'requirements': [['has_the_recipe', 'has_brick']], 'rewards': {'recipes': [f'{NS}:pan']}})

    for name in ['skillet_top', 'skillet_side', 'skillet_bottom']:
        path = addon.rp / f'assets/{NS}/textures/block/{name}.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FD / f'src/main/resources/assets/farmersdelight/textures/block/{name}.png', path)
    model = read_json(FD / 'src/main/resources/assets/farmersdelight/models/block/skillet.json')
    model['textures'] = {k: v.replace('farmersdelight:', NS + ':') for k, v in model['textures'].items()}
    addon.json(f'assets/{NS}/models/block/skillet.json', model, asset=True)
    tray=read_json(FD/'src/main/resources/assets/farmersdelight/models/block/skillet_tray.json')
    tray['textures']={k:v.replace('farmersdelight:',NS+':') for k,v in tray['textures'].items()}
    addon.json(f'assets/{NS}/models/block/skillet_tray.json',tray,asset=True)
    for name in ['heating_tray_top','heating_tray_side']:
        shutil.copyfile(FD/f'src/main/resources/assets/farmersdelight/textures/block/{name}.png',addon.rp/f'assets/{NS}/textures/block/{name}.png')
    addon.json(f'assets/{NS}/items/pan_block.json', {'model': {'type':'minecraft:condition','property':'minecraft:custom_model_data','index':0,'on_true':{'type':'minecraft:model','model':f'{NS}:block/skillet_tray'},'on_false':{'type':'minecraft:model','model':f'{NS}:block/skillet'}}},asset=True)
    sounds = read_json(FD / 'src/generated/resources/assets/farmersdelight/sounds.json')
    selected = {k: v for k, v in sounds.items() if k.startswith('block.skillet.')}
    for value in selected.values():
        if 'subtitle' in value:
            value['subtitle'] = value['subtitle'].replace('farmersdelight', NS)
        for sound in value['sounds']:
            name = sound if isinstance(sound, str) else sound['name']
            source_name = name.split(':', 1)[-1]
            target = addon.rp / f'assets/{NS}/sounds/{source_name}.ogg'
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(FD / f'src/main/resources/assets/farmersdelight/sounds/{source_name}.ogg', target)
            if isinstance(sound, dict):
                sound['name'] = NS + ':' + source_name
        value['sounds'] = [NS + ':' + v.split(':', 1)[-1] if isinstance(v, str) else v for v in value['sounds']]
    addon.json(f'assets/{NS}/sounds.json', selected, asset=True)
    # Keep the upstream warnings as translations, without writing new messages.
    for source in (FD / 'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source_language = read_json(source)
        target = addon.rp / f'assets/{NS}/lang/{source.name}'
        language = read_json(target) if target.exists() else {}
        language.update({k.replace('farmersdelight', NS): v for k, v in source_language.items()
                         if '.skillet.' in k or k.startswith('subtitles.skillet')})
        write_json(target, language)

    addon.tag(NS, 'block', 'heat_sources', ['minecraft:magma_block', 'minecraft:lava_cauldron', 'minecraft:lava', '#minecraft:campfires', '#minecraft:fire'])
    addon.tag(NS, 'block', 'heat_conductors', ['minecraft:hopper'])
    load = [f'scoreboard objectives add {name} dummy' for name in ['ff.pan_id', 'ff.pan_time', 'ff.pan_total', 'ff.pan_last', 'ff.pan_done']]
    load += [f'schedule function {NS}:pan/held/cleanup 1t replace', f'schedule function {NS}:pan/upgrade 20t replace']
    load += [f'schedule function {NS}:pan/dimensions 2t replace']
    addon.function('pan/load', load)
    addon.tag('minecraft', 'function', 'load', [f'{NS}:pan/load'])
    addon.function('pan/upgrade', [f'schedule function {NS}:pan/upgrade 20t replace',
        *[f'execute as @a if items entity @s {slot} *[minecraft:custom_data~{{cnk:{{pan:true}}}},!minecraft:consumable] run item modify entity @s {slot} {NS}:pan_use' for slot in ['weapon.mainhand', 'weapon.offhand']]])
    addon.function('pan/read_recipe', ['data remove storage farmstead_feast:temp pan.recipe',
        *[f'execute if data storage {NS}:temp pan.input{ingredient_pattern(item)} run return run data modify storage {NS}:temp pan.recipe set value ' + json.dumps(dict({k: v for k, v in route.items() if k != 'inputs'}, times=[cooking_time(route['original_ticks'], level) for level in range(3)]))
          for route in routes for item in route['inputs']], 'return fail'])
    addon.function('pan/time', [
        f'data modify storage {NS}:temp pan.duration set from storage {NS}:temp pan.recipe.times[0]',
        f'execute if data storage {NS}:temp pan.item.components."minecraft:enchantments"{{"minecraft:fire_aspect":1}} run data modify storage {NS}:temp pan.duration set from storage {NS}:temp pan.recipe.times[1]',
        f'execute if data storage {NS}:temp pan.item.components."minecraft:enchantments"{{"minecraft:fire_aspect":2}} run data modify storage {NS}:temp pan.duration set from storage {NS}:temp pan.recipe.times[2]',
    ])
    # Resolve each output through its canonical loot definition, preserving all components.
    for route in routes:
        name = route['source'].replace(':', '/')
        namespace, item = route['output'].split(':', 1)
        entry = {'type': 'minecraft:item', 'name': route['output']} if namespace == 'minecraft' else {'type': 'minecraft:loot_table', 'value': namespace + ':food/' + item}
        entry['modifier'] = [{'type': 'minecraft:set_count', 'count': route['count']}]
        addon.json(f'data/{NS}/loot_table/pan/{name}.json', {'pools': [{'rolls': 1, 'entries': [entry]}]})
    addon.function('pan/result', '$loot spawn ~ ~0.25 ~ loot farmstead_feast:pan/$(source_path)')
    addon.function('pan/give_result', '$loot give @a[tag=ff.pan_user,limit=1] loot farmstead_feast:pan/$(source_path)')
    addon.function('pan/drop_raw', '$summon minecraft:item ~ ~0.25 ~ {Item:$(raw),PickupDelay:0}')
    addon.function('pan/drop_item', '$summon minecraft:item ~ ~0.25 ~ {Item:$(pan),PickupDelay:0}')
    # A slash-safe path is stored directly in the recipe, avoiding string parsing in commands.
    path = addon.dp / f'data/{NS}/function/pan/read_recipe.mcfunction'
    text = path.read_text(encoding='utf-8')
    for route in routes:
        text = text.replace('"source": "' + route['source'] + '"', '"source": "' + route['source'] + '", "source_path": "' + route['source'].replace(':', '/') + '"')
    path.write_text(text, encoding='utf-8')

    placed_pan(addon)
    held_pan(addon)
    addon.changes.append({'path': 'plugin/src/main/java/io/farmsteadfeast/PanFeedback.java', 'kind': 'source_skillet_feedback', 'source': 'FD SkilletItem.onUseTick and finishUsingItem; existing block.skillet.sizzle sound.', 'detail': 'Send FD sizzle from the authoritative held session, independently of the native use-pose state, with source 1/50 chance, .4 volume and .9..1.1 pitch. Nearby players hear the original OGG events. Native pose end, orange bar and optional attack-key wobble remain separate feedback.'})
    addon.function('pan/dimensions', [f'schedule function {NS}:pan/dimensions 2t replace',
        *[f'execute in {dimension} as @e[type=minecraft:item_display,tag={NS}.pan] at @s run function {NS}:pan/placed/tick' for dimension in ['minecraft:the_nether', 'minecraft:the_end']]])
    book_report = pan_book(addon, book, routes)
    stove_report = stove_cooking(addon, routes)
    return {'canonical_item': 'cnk:pan', 'source_recipe': 'farmersdelight:skillet', 'recipes': routes,
            'implemented': ['Original crafting pattern and brick discovery', 'Placed single-stack cooking', 'Source campfire recipe inputs and outputs', 'Fire Aspect I/II cooking-time reduction', 'Direct and hopper-conducted heat', 'Held cooking with one reserved ingredient', 'Release cancellation and ingredient recovery', 'Water handling', 'Existing pan inventory upgrades'],
            'book': book_report, 'stove': stove_report,
            'adaptations': ['CNK item-display/interaction blocks and tool carrier; native BlockPlaceContext selects the clicked face and replaceable target.', 'Held progress uses a server session entity and persistent return queue for disconnect recovery.', 'CNK pan combat attributes remain canonical. Client-only FD orange bar and twelve-tick pan wobble; custom arm pose and freely rotating held ingredient remain pending.']}


def stove_cooking(addon, routes):
    """Use CNK's attached skillet and real hopper inventory, never its pot variant."""
    import hashlib
    from recipe_compiler import compile_pot
    dispatch = []
    for route in routes:
        name = 'stove/' + route['source'].replace(':', '/')
        compile_pot(addon, name, [frozenset(route['inputs'])],
                    f"{NS}:pan/{route['source'].replace(':', '/')}",
                    cooking_ticks=cooking_time(route['original_ticks']), stove_only=True)
        dispatch += [f'function {NS}:recipes/pot/{name}/check',
                     'execute if score $cooking_pot_lock cnk.dummy matches 1 run return 1']
    dispatch.append('return fail')
    addon.function('stove/check', dispatch)
    relative = 'data/cnk/function/cooking_pot/cook.mcfunction'
    source = CNK / 'cnk' / relative
    # Run before native generic meat/fish recipes, which may accept the same raw
    # ingredient. When no skillet recipe matches, all original CNK cooking stays.
    original = source.read_text(encoding='utf-8')
    prefix = [f'execute if entity @s[tag=cnk.stove,tag=!cnk.panless_stove,tag=!cnk.fizz_oven] if function {NS}:stove/check run return 1']
    target = addon.dp / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    reset = 'scoreboard players set $cooking_pot_lock cnk.dummy 0'
    if original.count(reset) != 1:
        raise ValueError('CNK cooking lock initialization changed')
    target.write_text(original.replace(reset, reset+'\n'+'\n'.join(prefix), 1), encoding='utf-8')
    addon.bridges.append({'path':relative, 'base_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'replacement':'Prepend attached-skillet-only FD cooking; retain all original CNK cooking as fallback. Pot, panless stove and oven excluded.'})
    return {'canonical_station':'cnk:stove', 'recipes':len(routes),
            'source_routes':[route['source'] for route in routes],
            'cooking_ticks':{route['source']:cooking_time(route['original_ticks']) for route in routes},
            'adaptation':'Attached CNK stove skillet cooks one unit per batch from its existing hopper. FD skillet timings and exact canonical outputs; original CNK finish animation and cooldown. Existing Pan recipe pages describe the same skillet method; no new art or player-facing text.',
            'excluded':['cnk:cooking_pot','cnk:panless_stove','cnk:fizz_oven']}


def placed_pan(addon):
    from pan_feedback_assets import assets as feedback_assets
    feedback_assets(addon)
    addon.tag(NS,'block','tray_heat_sources',['minecraft:lava','#minecraft:campfires','#minecraft:fire'])
    display = {'Tags': [f'{NS}.pan', 'cnk.block', 'smithed.block', 'smithed.entity', 'smithed.strict'],
               'item': {'id': 'minecraft:barrier', 'count': 1, 'components': {'minecraft:item_model': f'{NS}:pan_block'}},
               'Passengers': [{'id': 'minecraft:interaction', 'Tags': [f'{NS}.pan_interaction', 'smithed.entity'], 'height': -0.25, 'width': 0.9}]}
    addon.function('pan/place', [
        f'execute if entity @e[type=minecraft:item_display,tag={NS}.pan,distance=..0.6] run return fail',
        f'summon minecraft:item_display ~ ~0.5 ~ {json.dumps(display)}',
        f'data modify entity @n[type=minecraft:item_display,tag={NS}.pan] data.ff.pan set from storage {NS}:temp pan.item',
        f'data modify entity @n[type=minecraft:item_display,tag={NS}.pan] Rotation[0] set from storage {NS}:temp pan.rotation',
        f'execute if entity @s[gamemode=!creative] run item modify entity @s weapon.mainhand {{type:"minecraft:set_count",count:-1,add:true}}',
        'playsound minecraft:block.lantern.place block @a ~ ~ ~ 0.7 1',
        'scoreboard players set @s ff.pan_done 1',
    ])
    addon.function('pan/place_offhand', [
        f'execute if entity @e[type=minecraft:item_display,tag={NS}.pan,distance=..0.6] run return fail',
        f'summon minecraft:item_display ~ ~0.5 ~ {json.dumps(display)}',
        f'data modify entity @n[type=minecraft:item_display,tag={NS}.pan] data.ff.pan set from storage {NS}:temp pan.item',
        f'data modify entity @n[type=minecraft:item_display,tag={NS}.pan] Rotation[0] set from storage {NS}:temp pan.rotation',
        'execute if entity @s[gamemode=!creative] run item modify entity @s weapon.offhand {type:"minecraft:set_count",count:-1,add:true}',
        'playsound minecraft:block.lantern.place block @a ~ ~ ~ 0.7 1',
        'scoreboard players set @s ff.pan_done 1',
    ])
    addon.function('pan/placed/is_heated', [
        f'execute if block ~ ~-1 ~ #{NS}:heat_sources unless block ~ ~-1 ~ #minecraft:campfires[lit=false] run return 1',
        'execute positioned ~ ~-1 ~ if entity @e[type=minecraft:item_display,tag=cnk.stove,distance=..0.6] run return 1',
        f'execute if block ~ ~-1 ~ #{NS}:heat_conductors if block ~ ~-2 ~ #{NS}:heat_sources unless block ~ ~-2 ~ #minecraft:campfires[lit=false] run return 1',
        'return fail',
    ])
    addon.function('pan/placed/tick', [
        f'execute if block ~ ~-1 ~ #{NS}:tray_heat_sources run data modify entity @s item.components."minecraft:custom_model_data" set value {{flags:[true]}}',
        f'execute unless block ~ ~-1 ~ #{NS}:tray_heat_sources run data remove entity @s item.components."minecraft:custom_model_data"',
        f'execute unless block ~ ~ ~ #cnk:air unless block ~ ~ ~ minecraft:water run return run function {NS}:pan/placed/break',
        f'execute on passengers if entity @s[type=minecraft:interaction] if data entity @s attack run function {NS}:pan/placed/hit',
        f'execute if block ~ ~ ~ minecraft:water if data entity @s data.ff.raw run return run function {NS}:pan/placed/remove',
        'execute unless data entity @s data.ff.raw run return fail',
        f'execute if function {NS}:pan/placed/is_heated run return run function {NS}:pan/placed/cook',
        'execute if score @s ff.pan_time matches 1.. run scoreboard players remove @s ff.pan_time 4',
        'execute if score @s ff.pan_time matches ..-1 run scoreboard players set @s ff.pan_time 0',
    ])
    addon.function('pan/placed/check', f'execute if entity @s[tag={NS}.pan] run return run function {NS}:pan/placed/tick')
    addon.tag('cnk', 'function', 'addons/blocks/tick', [f'{NS}:pan/placed/check'])
    addon.function('pan/placed/cook', [
        'scoreboard players add @s ff.pan_time 2',
        f'execute if predicate {{type:"minecraft:random_chance",chance:0.05}} run playsound {NS}:block.skillet.sizzle block @a[distance=..8] ~ ~ ~ 0.4 1',
        'execute if predicate {type:"minecraft:random_chance",chance:0.2} run particle minecraft:cloud ~ ~-0.3 ~ 0.2 0.01 0.2 0.005 1',
        f'execute if score @s ff.pan_time >= @s ff.pan_total run function {NS}:pan/placed/finish',
    ])
    addon.function('pan/placed/finish', [
        f'function {NS}:pan/result with entity @s data.ff.recipe',
        'execute store result score $ff_pan_count cnk.dummy run data get entity @s data.ff.raw.count',
        'scoreboard players remove $ff_pan_count cnk.dummy 1',
        f'execute if score $ff_pan_count cnk.dummy matches ..0 run return run function {NS}:pan/placed/clear',
        'execute store result entity @s data.ff.raw.count int 1 run scoreboard players get $ff_pan_count cnk.dummy',
        f'data modify storage {NS}:temp pan.remaining set from entity @s data.ff.raw',
        f'execute on passengers if entity @s[tag=ff.pan_food] run data modify entity @s item set from storage {NS}:temp pan.remaining',
        'scoreboard players set @s ff.pan_time 0',
        f'execute if score $ff_pan_count cnk.dummy matches 0 run function {NS}:pan/placed/clear',
    ])
    addon.function('pan/placed/clear', ['data remove entity @s data.ff.raw', 'data remove entity @s data.ff.recipe',
        'execute on passengers if entity @s[tag=ff.pan_food] run kill @s'])
    addon.function('pan/placed/remove', [f'function {NS}:pan/drop_raw with entity @s data.ff', f'function {NS}:pan/placed/clear'])
    addon.function('pan/placed/take', ['execute on passengers if entity @s[tag=ff.pan_food] run item replace entity @p[tag=ff.pan_user,gamemode=!creative] weapon.mainhand from entity @s contents', f'function {NS}:pan/placed/clear'])
    addon.function('pan/placed/break', [f'execute if data entity @s data.ff.raw run function {NS}:pan/placed/remove',
        f'function {NS}:pan/drop_item with entity @s data.ff', 'execute on passengers run kill @s', 'kill @s'])
    addon.function('pan/placed/hit', ['data remove entity @s attack', f'execute on vehicle at @s run function {NS}:pan/placed/break'])

    addon.json(f'data/{NS}/advancement/pan/interact.json', {'criteria': {'requirement': {'trigger': 'minecraft:player_interacted_with_entity',
        'conditions': {'entity': {'type': 'minecraft:entity_properties', 'entity': 'this',
                                  'predicate': {'entity_type': 'minecraft:interaction', 'entity_tags': {'any_of': [f'{NS}.pan_interaction']}}}}}},
        'rewards': {'function': f'{NS}:pan/placed/interact'}})
    addon.function('pan/placed/interact', [f'advancement revoke @s only {NS}:pan/interact', 'tag @s add ff.pan_user',
        f'execute at @s as @e[type=minecraft:interaction,tag={NS}.pan_interaction,distance=..8] run function {NS}:pan/placed/on_interaction',
        'tag @s remove ff.pan_user'])
    addon.function('pan/placed/on_interaction', ['execute on target unless entity @s[tag=ff.pan_user] run return fail',
        'execute unless data entity @s interaction run return fail', 'data remove entity @s interaction',
        f'execute on vehicle at @s run function {NS}:pan/placed/insert'])
    addon.function('pan/placed/insert', [
        f'execute if data entity @s data.ff.raw unless items entity @p[tag=ff.pan_user] weapon.mainhand * run return run function {NS}:pan/placed/take',
        'execute if data entity @s data.ff.raw run return fail',
        f'execute if block ~ ~ ~ minecraft:water run return run title @p[tag=ff.pan_user] actionbar {{translate:"block.{NS}.skillet.underwater"}}',
        f'data remove storage {NS}:temp pan.input',
        f'data modify storage {NS}:temp pan.input set from entity @p[tag=ff.pan_user] SelectedItem',
        f'execute unless function {NS}:pan/read_recipe run return run title @p[tag=ff.pan_user] actionbar {{translate:"block.{NS}.skillet.invalid_item"}}',
        f'data modify entity @s data.ff.raw set from storage {NS}:temp pan.input',
        f'data modify entity @s data.ff.recipe set from storage {NS}:temp pan.recipe',
        f'data modify storage {NS}:temp pan.item set from entity @s data.ff.pan',
        f'function {NS}:pan/time',
        f'execute store result score @s ff.pan_total run data get storage {NS}:temp pan.duration',
        'scoreboard players set @s ff.pan_time 0',
        f'execute summon minecraft:item_display run function {NS}:pan/placed/food_display',
        'execute as @p[tag=ff.pan_user,gamemode=!creative] run item replace entity @s weapon.mainhand with minecraft:air',
        f'playsound {NS}:block.skillet.add_food block @a[distance=..8] ~ ~ ~ 0.8 1',
    ])
    addon.function('pan/placed/food_display', [
        'tag @s add ff.pan_food',
        f'data modify entity @s item set from storage {NS}:temp pan.input',
        'data merge entity @s {transformation:{translation:[0f,-0.4f,0f],scale:[0.5f,0.5f,0.5f],left_rotation:[-0.7071068f,0f,0f,0.7071068f],right_rotation:[0f,0f,0f,1f]}}',
        f'ride @s mount @n[type=minecraft:item_display,tag={NS}.pan]',
    ])


def held_pan(addon):
    addon.json(f'data/{NS}/advancement/pan/use.json', {'criteria': {'requirement': {'trigger': 'minecraft:using_item',
        'conditions': {'item': {'predicates': {'minecraft:custom_data': {'cnk': {'pan': True}}}}}}},
        'rewards': {'function': f'{NS}:pan/held/use'}})
    addon.function('pan/held/use', [
        f'advancement revoke @s only {NS}:pan/use',
        'scoreboard players set @s ff.pan_time -1',
        'execute if predicate {type:"minecraft:entity_properties",entity:"this",predicate:{flags:{is_sneaking:true}}} run return fail',
        'execute store result score $ff_now cnk.dummy run time query gametime',
        'execute unless score @s ff.pan_id matches 1.. run scoreboard players add $next ff.pan_id 1',
        'execute unless score @s ff.pan_id matches 1.. run scoreboard players operation @s ff.pan_id = $next ff.pan_id',
        'scoreboard players operation @s ff.pan_last = $ff_now cnk.dummy',
        'execute if score @s ff.pan_done matches 1 run return fail',
        'tag @s add ff.pan_user',
        'scoreboard players set $ff_main cnk.dummy 0',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{cnk:{pan:true}}] run scoreboard players set $ff_main cnk.dummy 1',
        f'data remove storage {NS}:temp pan.item',
        f'execute if score $ff_main cnk.dummy matches 1 run data modify storage {NS}:temp pan.item set from entity @s SelectedItem',
        f'execute if score $ff_main cnk.dummy matches 0 run data modify storage {NS}:temp pan.item set from entity @s equipment.offhand',
        f'execute unless score @s ff.pan_done matches 1 run function {NS}:pan/held/process',
        'tag @s remove ff.pan_user',
    ])
    addon.function('pan/held/place', [
        f'$data modify storage {NS}:temp pan.rotation set value $(rotation)f',
        f'data remove storage {NS}:temp pan.item',
        f'$function {NS}:pan/read_$(hand)',
        'execute store result score $ff_now cnk.dummy run time query gametime',
        'scoreboard players operation @s ff.pan_last = $ff_now cnk.dummy',
        f'$execute if data storage {NS}:temp pan.item positioned $(x) $(y) $(z) run function {NS}:pan/place_$(hand)',
    ])
    # Keep both placement entry points; the native listener supplies the exact hand and target.
    addon.function('pan/place_mainhand',f'function {NS}:pan/place')
    for hand,path in [('mainhand','SelectedItem'),('offhand','equipment.offhand')]:
        addon.function('pan/read_'+hand,f'execute if items entity @s weapon.{hand} *[minecraft:custom_data~{{cnk:{{pan:true}}}}] run data modify storage {NS}:temp pan.item set from entity @s {path}')
    addon.function('pan/held/process', [
        'scoreboard players set $ff_session cnk.dummy 0',
        f'execute as @e[type=minecraft:marker,tag=ff.pan_session] if score @s ff.pan_id = @p[tag=ff.pan_user] ff.pan_id run function {NS}:pan/held/continue',
        f'execute if score $ff_session cnk.dummy matches 0 run function {NS}:pan/held/start',
    ])
    heat = ['execute if predicate {type:"minecraft:entity_properties",entity:"this",predicate:{flags:{is_on_fire:true}}} run return 1']
    for x in range(-1, 2):
        for y in range(-1, 2):
            for z in range(-1, 2):
                heat.append(f'execute at @s if block ~{x} ~{y} ~{z} #{NS}:heat_sources run return 1')
    heat += ['execute at @s if entity @e[type=minecraft:item_display,tag=cnk.stove,distance=..2] run return 1', 'return fail']
    addon.function('pan/held/is_heated', heat)
    addon.function('pan/held/start', [
        f'execute unless function {NS}:pan/held/is_heated run return fail',
        f'execute at @s anchored eyes positioned ^ ^ ^ if block ~ ~ ~ minecraft:water run return run title @s actionbar {{translate:"item.{NS}.skillet.underwater"}}',
        f'data remove storage {NS}:temp pan.input',
        f'execute if score $ff_main cnk.dummy matches 1 run data modify storage {NS}:temp pan.input set from entity @s equipment.offhand',
        f'execute if score $ff_main cnk.dummy matches 0 run data modify storage {NS}:temp pan.input set from entity @s SelectedItem',
        f'execute unless function {NS}:pan/read_recipe run return run title @s actionbar {{translate:"item.{NS}.skillet.how_to_cook"}}',
        f'data modify storage {NS}:temp pan.input.count set value 1',
        f'function {NS}:pan/time',
        f'execute at @s summon minecraft:marker run function {NS}:pan/held/setup',
        'execute if score $ff_main cnk.dummy matches 1 run item modify entity @s weapon.offhand {type:"minecraft:set_count",count:-1,add:true}',
        'execute if score $ff_main cnk.dummy matches 0 run item modify entity @s weapon.mainhand {type:"minecraft:set_count",count:-1,add:true}',
    ])
    addon.function('pan/held/sizzle', [f'execute store result storage {NS}:temp pan.sound_pitch float 0.01 run random value 90..110',f'function {NS}:pan/held/sound with storage {NS}:temp pan'])
    addon.function('pan/held/sound', f'$playsound {NS}:block.skillet.sizzle player @a[distance=..8] ~ ~ ~ 0.4 $(sound_pitch)')
    addon.function('pan/held/setup', [
        'tag @s add ff.pan_session',
        'scoreboard players operation @s ff.pan_id = @p[tag=ff.pan_user] ff.pan_id',
        'scoreboard players operation @s ff.pan_last = $ff_now cnk.dummy',
        'scoreboard players set @s ff.pan_time 0',
        f'execute store result score @s ff.pan_total run data get storage {NS}:temp pan.duration',
        'scoreboard players operation @p[tag=ff.pan_user] ff.pan_total = @s ff.pan_total',
        'scoreboard players operation @p[tag=ff.pan_user] ff.pan_time = @s ff.pan_time',
        f'data modify entity @s data.ff.raw set from storage {NS}:temp pan.input',
        f'data modify entity @s data.ff.recipe set from storage {NS}:temp pan.recipe',
    ])
    addon.function('pan/held/continue', [
        'scoreboard players set $ff_session cnk.dummy 1',
        'tp @s @p[tag=ff.pan_user]',
        'scoreboard players operation @s ff.pan_last = $ff_now cnk.dummy',
        'scoreboard players add @s ff.pan_time 1',
        'scoreboard players operation @p[tag=ff.pan_user] ff.pan_time = @s ff.pan_time',
        f'execute if predicate {{type:"minecraft:random_chance",chance:0.02}} run function {NS}:pan/held/sizzle',
        f'execute if score @s ff.pan_time >= @s ff.pan_total run function {NS}:pan/held/finish',
    ])
    addon.function('pan/held/finish', [f'function {NS}:pan/give_result with entity @s data.ff.recipe',
        'scoreboard players set @p[tag=ff.pan_user] ff.pan_done 1', 'kill @s'])
    addon.function('pan/held/cleanup', [
        f'schedule function {NS}:pan/held/cleanup 1t replace',
        'execute store result score $ff_expire cnk.dummy run time query gametime',
        'scoreboard players remove $ff_expire cnk.dummy 1',
        'execute as @a if score @s ff.pan_last < $ff_expire cnk.dummy run scoreboard players set @s ff.pan_done 0',
        *[f'execute in {dimension} as @e[type=minecraft:marker,tag=ff.pan_session] at @s if score @s ff.pan_last < $ff_expire cnk.dummy run function {NS}:pan/held/cancel' for dimension in ['minecraft:overworld', 'minecraft:the_nether', 'minecraft:the_end']],
        f'execute as @a[scores={{ff.pan_id=1..}}] at @s run function {NS}:pan/held/return_pending',
    ])
    addon.function('pan/held/cancel', [
        f'execute store result storage {NS}:temp pan_return.owner int 1 run scoreboard players get @s ff.pan_id',
        f'data modify storage {NS}:temp pan_return.raw set from entity @s data.ff.raw',
        f'function {NS}:pan/held/enqueue with storage {NS}:temp pan_return', 'kill @s'])
    addon.function('pan/held/enqueue', [
        '$execute unless data storage farmstead_feast:pan returned."$(owner)" run data modify storage farmstead_feast:pan returned."$(owner)" set value []',
        '$data modify storage farmstead_feast:pan returned."$(owner)" append from storage farmstead_feast:temp pan_return.raw',
    ])
    addon.function('pan/held/return_pending', [
        f'execute store result storage {NS}:temp pan_return.owner int 1 run scoreboard players get @s ff.pan_id',
        f'function {NS}:pan/held/read_return with storage {NS}:temp pan_return',
    ])
    addon.function('pan/held/read_return', [
        '$execute unless data storage farmstead_feast:pan returned."$(owner)"[0] run return fail',
        '$data modify storage farmstead_feast:temp pan_return.queue set from storage farmstead_feast:pan returned."$(owner)"',
        'function farmstead_feast:pan/held/return_loop',
        '$data modify storage farmstead_feast:pan returned."$(owner)" set from storage farmstead_feast:temp pan_return.queue',
        '$execute unless data storage farmstead_feast:pan returned."$(owner)"[0] run data remove storage farmstead_feast:pan returned."$(owner)"',
    ])
    addon.function('pan/held/return_loop', [
        f'execute unless data storage {NS}:temp pan_return.queue[0].components run data modify storage {NS}:temp pan_return.queue[0].components set value {{}}',
        f'execute store success score $ff_return_success cnk.dummy run function {NS}:pan/held/give_raw with storage {NS}:temp pan_return.queue[0]',
        'execute unless score $ff_return_success cnk.dummy matches 1 run return fail',
        f'data remove storage {NS}:temp pan_return.queue[0]',
        f'execute if data storage {NS}:temp pan_return.queue[0] run function {NS}:pan/held/return_loop',
    ])
    addon.function('pan/held/give_raw', '$return run loot give @s loot {pools:[{rolls:1,entries:[{type:"minecraft:item",name:"$(id)",modifier:[{type:"minecraft:set_components",components:$(components)},{type:"minecraft:set_count",count:$(count)}]}]}]}')


def pan_book(addon, book, routes):
    from book_art import install_station_art
    station_widths = install_station_art(addon)
    path = addon.rp / f'assets/{NS}/font/icons.json'
    font = read_json(path)
    image = Raster.open(CNK / 'cnk/assets/cnk/textures/item/pan.png')
    right = max(x + 1 for y in range(16) for x in range(16) if image.pixels[(y * 16 + x) * 4 + 3])
    font['providers'] += [
        {'type': 'space', 'advances': {'\ue603': 64 - station_widths['pan'], '\ue604': 16 - right, '\ue605': 64 - station_widths['crafting_table']}},
        {'type': 'bitmap', 'file': f'{NS}:book/stations/pan.png', 'ascent': 63, 'height': 64, 'chars': ['\ue600']},
        {'type': 'bitmap', 'file': 'cnk:item/pan.png', 'ascent': 15, 'height': 16, 'chars': ['\ue601']},
        {'type': 'bitmap', 'file': f'{NS}:book/stations/crafting_table.png', 'ascent': 63, 'height': 64, 'chars': ['\ue602']},
    ]
    write_json(path, font)
    path = addon.rp / f'assets/{NS}/lang/en_us.json'
    language = read_json(path)
    language['book.cnk.pan'] = '\ue600\ue603'
    language['book.item.cnk.pan'] = '\ue601\ue604'
    language['book.cnk.crafting_table'] = '\ue602\ue605'
    write_json(path, language)
    book.added_icons.update(language)
    book.station_fonts['pan'] = f'{NS}:icons'
    book.station_fonts['crafting_table'] = f'{NS}:icons'
    book.register('pan', 'cnk:pan', [frozenset({'minecraft:iron_ingot'})] * 4 + [frozenset({'minecraft:brick'})], 'crafting_table', 'staple', 1)
    addon.json(f'data/{NS}/advancement/cookbook/pan.json', {'parent': 'cnk:cookbook/root', 'criteria': {
        'requirement': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'predicates': {'minecraft:custom_data': {'cnk': {'pan': True}}}}]}}},
        'rewards': {'function': f'{NS}:cookbook/grant/pan'}})
    addon.function('cookbook/grant/pan', ['function farmstead_feast:cookbook/database/set {flag:"item.cnk.pan"}',
        f'execute unless score $set_success cnk.dummy matches 1 run advancement revoke @s only {NS}:cookbook/pan'])
    pages, pending = [], []
    for route in routes:
        try:
            name = 'pan/' + route['source'].replace(':', '/')
            book.register(name, route['output'], [frozenset(route['inputs'])], 'pan', 'staple', route['count'])
            pages.append(name)
        except KeyError as error:
            # Vanilla routes lacking an existing ingredient icon still cook; their
            # book entry must be added along with a source icon, never fabricated.
            pending.append({'source_recipe': route['source'], 'reason': str(error)})
    return {'pages': pages, 'pending': pending}
