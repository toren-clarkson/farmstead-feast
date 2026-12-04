"""Extend existing generic categories without collapsing multiple new identities."""

import hashlib

from catalog import CNK, NS, read_json
from ingredients import ingredient_pattern


GROUPS = {'vegetable': [NS+':'+name for name in ['onion','pumpkin_slice','cabbage','cabbage_leaf','pitcher_taro','diced_potatoes','chorus_succulent','cucumber','ghost_pepper','peanut','bellpepper','broccoli','cauliflower','cauliflower_floret','garlic','garlic_clove','sweet_potato','turnip','zucchini','zucchini_slice','dandelion_leaf','chinese_cabbage','chinese_cabbage_leaf','greenonion','eggplant','garlic_chive','fennel']]+['minecraft:shelf_mushroom'],
          'meat':[NS+':'+name for name in ['ham','hoglin_loin','strider_slice','ground_strider','shulker_meat','shulker_meat_slice','dragon_leg','raw_dragon_meat','raw_dragon_meat_cuts','raw_ender_mite_meat','enderman_gristle']],'mushroom':['minecraft:shelf_mushroom'],
          'fruit':[NS+':lantern_fruit',NS+':golden_lantern_fruit',NS+':gearo_berry'],'milk':[NS+':nut_milk_bottle']}


def generic_ingredients(addon):
    for category, names in GROUPS.items():
        path = CNK / f'cnk/data/cnk/advancement/cookbook/any_{category}/item.json'
        if not path.exists():continue
        definition = read_json(path)
        for key in names:
            namespace,name=key.split(':',1)
            predicate={'items':key} if namespace=='minecraft' else {'predicates':{'minecraft:custom_data':{NS:{'id':name}}}}
            definition['criteria'][key] = {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [predicate]}}
            definition['requirements'][0].append(key)
        addon.json(f'data/cnk/advancement/cookbook/any_{category}/item.json', definition)
        addon.bridges.append({'path': f'data/cnk/advancement/cookbook/any_{category}/item.json', 'base_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'replacement': 'Append new ingredient criteria to the original OR requirement; preserve the base rewards and discovery flag.'})
    for category,names in GROUPS.items():
        additions=[]
        for item in names:
            if not item.startswith('minecraft:'):continue
            additions += ['data remove storage cnk:temp cooking_pot.slot',
                f'data modify storage cnk:temp cooking_pot.slot set from storage cnk:temp cooking_pot.Items[{ingredient_pattern(item)}].Slot',
                'execute if data storage cnk:temp cooking_pot.slot run function cnk:recipes/remove with storage cnk:temp cooking_pot']
        if additions:addon.bridge(f'recipes/remove_generic/{category}.mcfunction','\n'.join(additions))
    for station, directory in [('cooking_pot', 'crafting'), ('mixing_bowl', 'mix')]:
        for category, names in GROUPS.items():
            relative = f'{station}/{directory}/generic/{category}.mcfunction'
            source = CNK / 'cnk/data/cnk/function' / relative
            if not source.exists():
                continue
            content = source.read_text(encoding='utf-8')
            line = next(line for line in content.splitlines() if f'generic:["{category}"]' in line)
            code = [f'data remove storage {NS}:temp generic_items', f'data modify storage {NS}:temp generic_items set from storage cnk:temp {station}.Items']
            for name in names:
                pattern = ingredient_pattern(name)
                code += [f'execute if data storage cnk:temp {station}.Items[{pattern}] run scoreboard players add ${category}_count cnk.dummy 1',
                         f'data remove storage {NS}:temp generic_items[{pattern}]']
            # Preserve the original extension convention for third-party ingredients.
            code.append(line.replace(f'storage cnk:temp {station}.Items', f'storage {NS}:temp generic_items'))
            destination = addon.dp / 'data/cnk/function' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content.replace(line, '\n'.join(code)), encoding='utf-8')
            addon.bridges.append({'path': 'data/cnk/function/' + relative,
                                  'base_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                                  'replacement': 'Count each new canonical ingredient identity once; retain base membership.'})
    addon.bridge('recipes/remove_generic/milk.mcfunction',f'execute if data storage cnk:temp cooking_pot.Items[{ingredient_pattern(NS+":nut_milk_bottle")}] run loot spawn ~ ~0.25 ~ loot cnk:other/glass_bottle')
    addon.changes.append({'path':'data/cnk/function/cooking_pot/crafting/generic/mushroom.mcfunction','kind':'vanilla_26_3_shelf_mushroom',
        'source':'Minecraft Java Edition 26.3 official release notes; native minecraft:shelf_mushroom item; CNK mushroom/vegetable generic counters and discovery criteria.',
        'detail':'Accept Shelf Mushroom in Any Mushroom and the existing mushroom-as-vegetable convention across FD ingredient tags, CNK pot/mixing categories and Camp Oven compatibility recipes. Preserve original category rewards, distinct-identity counting, exact-color mushroom requirements and multiset consumption. No new textures or player-facing prose.'})
