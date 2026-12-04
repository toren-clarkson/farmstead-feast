"""Batch FD food assembly through CNK's existing Mixing Bowl and book."""

from __future__ import annotations

import hashlib
import json
from collections import Counter

from catalog import CNK, NS, canonical, generated_resources, read_json
from ingredients import ingredient_pattern


def bridge(addon, relative, content, reason):
    source = CNK / 'cnk/data/cnk/function' / relative
    target = addon.dp / 'data/cnk/function' / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.rstrip() + '\n', encoding='utf-8')
    addon.bridges.append({'path': 'data/cnk/function/' + relative,
                          'base_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'replacement': reason})


def extend_bowl(addon):
    addon.function('assembly/recount_bowl', ['scoreboard players set $ff_bowl_count cnk.dummy 0',
        f'execute on passengers if entity @s[type=minecraft:item_display,tag=!cnk.mixing_bowl_spoon] if data entity @s item.id run function {NS}:assembly/index_item',
        'scoreboard players operation @s cnk.item_count = $ff_bowl_count cnk.dummy'])
    addon.function('assembly/index_item', ['scoreboard players add $ff_bowl_count cnk.dummy 1',
        'scoreboard players operation @s cnk.item_count = $ff_bowl_count cnk.dummy',
        'execute unless entity @s[tag=cnk.mixing_bowl_item] run data modify entity @s transformation.translation set value [0f,-0.4f,0f]',
        'data modify entity @s transformation.scale set value [0.4f,0.4f,0.4f]',
        'tag @s add cnk.mixing_bowl_item',
        *[f'tag @s remove cnk.mixing_bowl_{i}' for i in range(1,10)],
        *[f'execute if score $ff_bowl_count cnk.dummy matches {i} run tag @s add cnk.mixing_bowl_{i}' for i in range(1,10)]])
    for relative in ['mixing_bowl/hit/on_display.mcfunction','mixing_bowl/interact/on_display.mcfunction']:
        source=(CNK/'cnk/data/cnk/function'/relative).read_text(encoding='utf-8')
        bridge(addon,relative,f'execute unless entity @s[tag=cnk.mixing] run function {NS}:assembly/recount_bowl\n'+source,
               'Reconcile reserved item count and ordering before using the bowl; recover legacy slots 5..9 without dropping or rewriting their items.')
    relative='mixing_bowl/hit/remove_last.mcfunction'
    source='\n'.join(['scoreboard players operation $ff_bowl_last cnk.dummy = @s cnk.item_count',
        'execute on passengers if entity @s[type=minecraft:item_display,tag=cnk.mixing_bowl_item] if score @s cnk.item_count = $ff_bowl_last cnk.dummy at @s run function cnk:mixing_bowl/item/remove',
        'scoreboard players remove @s cnk.item_count 1'])
    bridge(addon,relative,source,'Remove the actual last indexed passenger, including legacy overfull bowls, using the original lossless item-return function.')
    relative = 'mixing_bowl/item/main.mcfunction'
    source = (CNK / 'cnk/data/cnk/function' / relative).read_text(encoding='utf-8')
    bridge(addon, relative, source.replace('matches 4..', 'matches 9..'), 'Allow nine ingredient units; stir with an empty hand or when full.')
    relative = 'mixing_bowl/item/place.mcfunction'
    source = (CNK / 'cnk/data/cnk/function' / relative).read_text(encoding='utf-8')
    anchor = 'execute if score $hand_place cnk.dummy matches 1 run item replace'
    extra = []
    for number in range(5, 10):
        x, z = ((number - 5) % 3 - 1) * 0.11, ((number - 5) // 3) * 0.14 - 0.07
        extra.append(f'execute if score $global cnk.item_count matches {number} run data merge entity @s ' + json.dumps({'Tags': ['cnk.mixing_bowl_item', f'cnk.mixing_bowl_{number}'], 'transformation': {'translation': [x, -0.38, z], 'scale': [0.4, 0.4, 0.4], 'left_rotation': [0, 0.7, 0, 1], 'right_rotation': [-1, 0, 0, 1]}, 'interpolation_duration': 6, 'teleport_duration': 6}))
    source = source.replace(anchor, '\n'.join(extra) + '\n\n' + anchor)
    source += '\n# Each display reserves one unit, regardless of the held stack size.\ndata modify entity @s item.count set value 1\n'
    bridge(addon, relative, source, 'Keep original four ingredient positions and add five positions inside the same bowl; normalize the reserved unit count.')
    # The original repeat implementation unrolls four entries. Extend every
    # stage, including availability checks, so a larger repeat cannot duplicate.
    root = CNK / 'cnk/data/cnk/function/mixing_bowl/repeat'
    for suffix, limit in [('compress/main.mcfunction', '$bowl_item_count'), ('check/main.mcfunction', '$compress_item_count'), ('remove/main.mcfunction', '$compress_item_count')]:
        relative = 'mixing_bowl/repeat/' + suffix
        source = (root / suffix).read_text(encoding='utf-8')
        marker = f'execute unless score {limit} cnk.dummy matches 4..'
        fourth = source[source.index(marker):]
        additions = []
        for number in range(5, 10):
            additions.append(fourth.replace('matches 4..', f'matches {number}..').replace('[3]', f'[{number-1}]').replace('compress_index set value 3', f'compress_index set value {number-1}'))
        bridge(addon, relative, source + '\n' + '\n'.join(additions), 'Extend recipe repeat compression, inventory checks and removal to nine units.')
    relative = 'mixing_bowl/repeat/main.mcfunction'
    source = (root / 'main.mcfunction').read_text(encoding='utf-8')
    end = '\nfunction cnk:mixing_bowl/mix/main'
    extra = []
    for number in range(5, 10):
        extra.extend([f'execute unless score $bowl_item_count cnk.dummy matches {number}.. run return run function cnk:mixing_bowl/mix/main', f'data modify storage cnk:temp mixing_bowl.input set from storage cnk:temp mixing_bowl.last_recipe[{number-1}]', 'function cnk:mixing_bowl/repeat/insert'])
    source = source.rsplit(end, 1)[0] + '\n' + '\n'.join(extra) + end
    bridge(addon, relative, source, 'Reinsert all reserved recipe units before repeating a larger recipe.')
    remainder_functions(addon)
    addon.changes.append({'path':'data/cnk/function/mixing_bowl/hit/remove_last.mcfunction','kind':'shared_nine_slot_bowl_recovery',
        'source':'CNK mixing-bowl item insertion/removal and observed saved bowl with slots 5/6 and a negative count.',
        'detail':'Extend removal to slots 5..9 and reconcile actual passenger order/count before interaction. Recover existing stuck bowls while preserving every reserved item and its components, including tools. No new player-facing prose or art.'})
    addon.changes.append({'path':f'data/{NS}/function/assembly/recount_bowl.mcfunction','kind':'legacy_untagged_bowl_recovery',
        'source':'Original CNK bowl passengers and insertion pose, observed oversized ingredient report and reproduced overfull/untagged passengers.',
        'detail':'Reclaim filled ingredient displays missing their tags, restore source 0.4 scale and place unposed items inside the bowl. Exclude the spoon. Index all actual passengers for lossless last-item removal even beyond nine legacy entries; normal insertion still caps at nine.'})


def compile_mix(addon, recipe_id, groups, output, count):
    groups = sorted(groups, key=lambda g: (len(g), sorted(g)))
    width = len(groups)
    if not 1 <= width <= 9 or any(not group for group in groups):
        raise ValueError('Assembly must use one to nine nonempty ingredient groups')
    prefix = 'recipes/assembly/' + recipe_id
    types = sorted(set().union(*groups))
    match = [f'execute unless score $mixing_bowl_item_count cnk.dummy matches {width} run return 0',
             *[f'data modify storage {NS}:temp assembly.slot_{slot} set from storage cnk:temp mixing_bowl.Items[{slot}]' for slot in range(width)],
             'scoreboard players set $ff_mix_match cnk.dummy 0']
    for slot in range(width):
        match += [f'scoreboard players set $ff_ma{slot} cnk.dummy 1', f'scoreboard players set $ff_mk{slot} cnk.dummy 0']
        for kind, item in enumerate(types, 1):
            match.append(f'execute if data storage {NS}:temp assembly.slot_{slot}{ingredient_pattern(item)} run scoreboard players set $ff_mk{slot} cnk.dummy {kind}')
            if item == 'cnk:milk_bottle':
                match.append(f'execute if data storage {NS}:temp assembly.slot_{slot}.components."minecraft:custom_data".cnk.pail{{liquid:"milk"}} run scoreboard players set $ff_mk{slot} cnk.dummy {kind}')
        match.append(f'execute if score $ff_mk{slot} cnk.dummy matches 0 run return 0')
        for unit, group in enumerate(groups):
            match.append(f'scoreboard players set $ff_mg{unit}s{slot} cnk.dummy 0')
            for item in group:
                match.append(f'execute if score $ff_mk{slot} cnk.dummy matches {types.index(item)+1} run scoreboard players set $ff_mg{unit}s{slot} cnk.dummy 1')
    for group, required in Counter(tuple(sorted(g)) for g in groups).items():
        unit = next(i for i,g in enumerate(groups) if tuple(sorted(g)) == group)
        match.append('scoreboard players set $ff_mix_candidates cnk.dummy 0')
        match += [f'execute if score $ff_mg{unit}s{slot} cnk.dummy matches 1 run scoreboard players add $ff_mix_candidates cnk.dummy 1' for slot in range(width)]
        match.append(f'execute unless score $ff_mix_candidates cnk.dummy matches {required}.. run return 0')
    match += [f'function {NS}:{prefix}/step_0', 'return run scoreboard players get $ff_mix_match cnk.dummy']
    addon.function(prefix + '/match', match)
    for depth in range(width):
        lines = []
        for slot in range(width):
            lines.append(f'execute if score $ff_mix_match cnk.dummy matches 0 if score $ff_ma{slot} cnk.dummy matches 1 if score $ff_mg{depth}s{slot} cnk.dummy matches 1 run function {NS}:{prefix}/step_{depth}_slot_{slot}')
            addon.function(f'{prefix}/step_{depth}_slot_{slot}', [f'scoreboard players set $ff_ma{slot} cnk.dummy 0', f'function {NS}:{prefix}/step_{depth+1}', f'execute if score $ff_mix_match cnk.dummy matches 0 run scoreboard players set $ff_ma{slot} cnk.dummy 1'])
        addon.function(f'{prefix}/step_{depth}', lines)
    addon.function(f'{prefix}/step_{width}', ['scoreboard players set $ff_mix_match cnk.dummy 1', 'return 1'])
    addon.function(prefix + '/check', ['execute if entity @s[tag=cnk.mixing] run return fail', f'execute if function {NS}:{prefix}/match if function cnk:mixing_bowl/mix/lock run return run data modify entity @s item.components."minecraft:custom_data".cnk.mix_callback set value "{NS}:{prefix}/finish"'])
    namespace, name = output.split(':', 1)
    loot = namespace + ':food/' + name
    addon.json(f'data/{NS}/loot_table/assembly/{recipe_id}.json', {'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:loot_table', 'value': loot, 'modifier': [{'type': 'minecraft:set_count', 'count': count}]}]}]})
    addon.function(prefix + '/finish', ['data remove storage cnk:temp mixing_bowl.Items', 'function cnk:mixing_bowl/mix/get_items', 'scoreboard players operation @s cnk.item_count = $mixing_bowl_item_count cnk.dummy', f'execute unless function {NS}:{prefix}/match run return fail', f'execute on passengers if entity @s[tag=cnk.mixing_bowl_item,type=minecraft:item_display] run function {NS}:assembly/remainder', f'loot spawn ~ ~-0.3 ~ loot {NS}:assembly/{recipe_id}', 'function cnk:mixing_bowl/mix/clean_up'])
    addon.tag('cnk', 'function', 'addons/recipes/mixing_bowl', [f'{NS}:{prefix}/check'])


def remainder_functions(addon):
    addon.function('assembly/remainder', [
        f'execute if data entity @s item.components."minecraft:custom_data".cnk.pail run return run function {NS}:assembly/pail',
        f'data remove storage {NS}:temp assembly.remainder',
        f'data modify storage {NS}:temp assembly.remainder set from entity @s item.components."minecraft:use_remainder"',
        *[f'execute if items entity @s contents minecraft:{item} run data modify storage {NS}:temp assembly.remainder set value {{id:"minecraft:{container}",count:1}}' for item, container in [('milk_bucket','bucket'), ('water_bucket','bucket'), ('honey_bottle','glass_bottle')]],
        f'execute if items entity @s contents *[minecraft:custom_data~{{cnk:{{ingredient:{{type:"milk_bottle"}}}}}}] run data modify storage {NS}:temp assembly.remainder set value {{id:"minecraft:glass_bottle",count:1}}',
        f'execute if data storage {NS}:temp assembly.remainder unless data storage {NS}:temp assembly.remainder.count run data modify storage {NS}:temp assembly.remainder.count set value 1',
        f'execute if data storage {NS}:temp assembly.remainder run function {NS}:assembly/drop_remainder with storage {NS}:temp assembly',
    ])
    addon.function('assembly/drop_remainder', '$summon minecraft:item ~ ~-0.3 ~ {Item:$(remainder),PickupDelay:0}')
    addon.function('assembly/pail', [
        f'data modify storage {NS}:temp assembly.remainder set from entity @s item',
        'execute store result score $ff_pail cnk.dummy run data get entity @s item.components."minecraft:custom_data".cnk.pail.quantity',
        'scoreboard players remove $ff_pail cnk.dummy 1',
        'execute if score $ff_pail cnk.dummy matches ..0 run return run loot spawn ~ ~-0.3 ~ loot cnk:tools/pail',
        f'execute store result storage {NS}:temp assembly.remainder.components."minecraft:custom_data".cnk.pail.quantity int 1 run scoreboard players get $ff_pail cnk.dummy',
        f'execute store result storage {NS}:temp assembly.remaining int 1 run scoreboard players get $ff_pail cnk.dummy',
        f'function {NS}:assembly/pail_lore with storage {NS}:temp assembly',
        f'function {NS}:assembly/drop_remainder with storage {NS}:temp assembly',
    ])
    addon.function('assembly/pail_lore', '$data modify storage farmstead_feast:temp assembly.remainder.components."minecraft:lore"[0] set value {translate:"tooltip.cnk.pail.quantity",with:["$(remaining)","32"],color:"gray",italic:false}')


def import_assembly(addon, aliases, resolver, book, available, metadata):
    extend_bowl(addon)
    quantity_tooltips(addon)
    active, pending = [], []
    for identifier, path in sorted(generated_resources('recipe').items()):
        source = read_json(path)
        output = source.get('result', {})
        if source['type'] not in {'minecraft:crafting_shaped', 'minecraft:crafting_shapeless'} or not isinstance(output, dict):
            continue
        original = output.get('id', '')
        item = original.split(':')[-1]
        from feast_states import FEASTS,PIES
        extra_food = item in {'apple_pie', 'apple_pie_from_slices', 'sweet_berry_cheesecake', 'milk_bottle'} or item in FEASTS or item in PIES
        if not original.startswith('farmersdelight:') or (item not in metadata and not extra_food):
            continue
        try:
            if metadata.get(item, {}).get('special_consumer'):
                raise ValueError('Special consumer behavior remains required')
            raw = source.get('ingredients')
            if raw is None:
                raw = [source['key'][symbol] for line in source['pattern'] for symbol in line if symbol != ' ']
            groups = [resolver.resolve(value) for value in raw]
            if any(v.startswith(NS + ':') and v.split(':')[1] not in available for group in groups for v in group):
                raise ValueError('Requires an unimplemented storage block or ingredient')
            target = canonical(original, aliases)
            # Validate the book before emitting any runtime recipe.
            for group in groups:
                book.group(group)
            book.entry(target)
            recipe_id = identifier.split(':', 1)[1]
            count = output.get('count', 1)
            compile_mix(addon, recipe_id, groups, target, count)
            book.register('assembly/' + recipe_id, target, groups, 'mixing_bowl', 'desserts' if 'cookie' in item else 'staple' if item in {'pie_crust', 'wheat_dough', 'cabbage'} else 'light', count, compress=True)
            active.append({'source_recipe': identifier, 'source_type': source['type'], 'canonical_output': target, 'quantity': count,
                           'accepted_ingredients': [sorted(g) for g in groups], 'ingredient_units': len(groups),
                           'adaptation': 'Use the existing CNK Mixing Bowl for food assembly; keep source ingredients, quantities, cooked preparation states and remainders.'})
        except (KeyError, ValueError) as error:
            pending.append({'source_recipe': identifier, 'reason': str(error)})
    return {'implemented': active, 'pending': pending}


def quantity_tooltips(addon):
    relative = 'cookbook/builder/resolve_ingredient.mcfunction'
    source = (CNK / 'cnk/data/cnk/function' / relative).read_text(encoding='utf-8')
    prefix = ['data modify storage cnk:temp cookbook.ingredient.units set value 1']
    for number in range(1, 8):
        prefix.append(f'execute if data storage cnk:temp cookbook.ingredient{{position:{number}}} run data modify storage cnk:temp cookbook.ingredient.units set from storage cnk:temp cookbook.current_page.ingredients[{number-1}].units')
    prefix += ['execute store result score $ff_book_units cnk.dummy run data get storage cnk:temp cookbook.ingredient.units',
               f'execute if score $ff_book_units cnk.dummy matches 2.. run return run function {NS}:cookbook/quantity_ingredient with storage cnk:temp cookbook.ingredient']
    bridge(addon, relative, '\n'.join(prefix) + '\n' + source, 'Keep original ingredient rendering; add a source quantity to hover text only for compressed repeated ingredients.')
    variant = source.replace("{'translate':$(flag)}", "{'translate':$(flag)},{'text':' x$(units)'}")
    addon.function('cookbook/quantity_ingredient', variant)
    addon.changes.append({'path': f'data/{NS}/function/cookbook/quantity_ingredient.mcfunction', 'kind': 'derived_quantity_tooltip',
                          'source': 'Crop & Kettle original ingredient hover component and Farmer\'s Delight ingredient counts',
                          'detail': 'Repeated identical inputs share one existing icon, with xN in its hover text. Preserve the original page layout, discovery flags and hyperlink.'})
