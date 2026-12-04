"""Compile capacity-aware cooking-pot recipes into the base station hooks."""

from __future__ import annotations

from catalog import CNK, NS
from ingredients import ingredient_pattern


def compile_pot(addon, recipe_id, groups, output, quantity=1, cooking_ticks=200, serving_container=None, stove_only=False):
    if not groups:
        raise ValueError("A recipe must contain ingredients")
    if any(not group for group in groups):
        raise ValueError("A recipe has an empty ingredient domain")
    if len(groups) > 9:
        raise ValueError("Recipe exceeds the source crafting grid capacity")
    groups = sorted(groups, key=lambda group: (len(group), sorted(group)))
    types = sorted(set().union(*groups))
    prefix = f"recipes/pot/{recipe_id}"
    check = ["execute if score $cooking_pot_lock cnk.dummy matches 1 run return fail", "scoreboard players set $ff_match cnk.dummy 0", 'data modify storage farmstead_feast:temp recipe.slots set value [' + ','.join('0' for _ in groups) + ']']
    width = 6 if serving_container else 5
    if serving_container:
        selector = f'@e[type=minecraft:item,distance=..0.9,nbt={{Item:{ingredient_pattern(serving_container)}}},sort=nearest,limit=1]'
        check += [f'data remove storage cnk:temp cooking_pot.Items[{{Slot:5b}}]',
                  'tag @e[type=minecraft:item,tag=ff.serving_container,distance=..1] remove ff.serving_container',
                  f'tag {selector} add ff.serving_container',
                  f'execute if entity {selector} run data modify storage cnk:temp cooking_pot.Items append from entity {selector} Item',
                  f'execute if entity {selector} run data modify storage cnk:temp cooking_pot.Items[-1].Slot set value 5b']
    for slot in range(width):
        check += [f"scoreboard players set $ff_c{slot} cnk.dummy 0", f"execute if data storage cnk:temp cooking_pot.Items[{{Slot:{slot}b}}] store result score $ff_c{slot} cnk.dummy run data get storage cnk:temp cooking_pot.Items[{{Slot:{slot}b}}].count", f"scoreboard players operation $ff_i{slot} cnk.dummy = $ff_c{slot} cnk.dummy", f"scoreboard players set $ff_k{slot} cnk.dummy 0"]
        for index, item in enumerate(types, 1):
            pattern = ingredient_pattern(item)[1:-1]
            check.append(f"execute if data storage cnk:temp cooking_pot.Items[{{Slot:{slot}b,{pattern}}}] run scoreboard players set $ff_k{slot} cnk.dummy {index}")
            if item == "cnk:milk_bottle":
                check.append(f'execute if data storage cnk:temp cooking_pot.Items[{{Slot:{slot}b,components:{{"minecraft:custom_data":{{cnk:{{pail:{{liquid:"milk"}}}}}}}}}}] run scoreboard players set $ff_k{slot} cnk.dummy {index}')
                check.append(f'execute if data storage cnk:temp cooking_pot.Items[{{Slot:{slot}b,components:{{"minecraft:custom_data":{{cnk:{{pail:{{liquid:"milk"}}}}}}}}}}] store result score $ff_c{slot} cnk.dummy run data get storage cnk:temp cooking_pot.Items[{{Slot:{slot}b}}].components."minecraft:custom_data".cnk.pail.quantity')
                check.append(f'scoreboard players operation $ff_i{slot} cnk.dummy = $ff_c{slot} cnk.dummy')
        check.append(f"execute if score $ff_c{slot} cnk.dummy matches 1.. if score $ff_k{slot} cnk.dummy matches 0 run return fail")
        for unit, group in enumerate(groups):
            check.append(f"scoreboard players set $ff_g{unit}s{slot} cnk.dummy 0")
            for item in sorted(group):
                check.append(f"execute if score $ff_k{slot} cnk.dummy matches {types.index(item) + 1} run scoreboard players set $ff_g{unit}s{slot} cnk.dummy 1")
    lock = (CNK / 'cnk/data/cnk/function/cooking_pot/crafting/lock.mcfunction').read_text(encoding='utf-8')
    lock_name = f'recipes/pot/lock_{cooking_ticks}'
    addon.function(lock_name, lock.replace('matches 50..', f'matches {max(0, (cooking_ticks + 1) // 2 - 1)}..'))
    check += [f"function {NS}:{prefix}/step_0", f"execute if score $ff_match cnk.dummy matches 1 if function {NS}:{lock_name} run return run function {NS}:{prefix}/cook"]
    check = [line.replace('storage cnk:temp cooking_pot.Items', f'storage {NS}:temp recipe.inputs') for line in check]
    check.insert(1, f'data modify storage {NS}:temp recipe.inputs set from storage cnk:temp cooking_pot.Items')
    if stove_only:
        check.insert(0, 'execute unless entity @s[tag=cnk.stove,tag=!cnk.panless_stove,tag=!cnk.fizz_oven] run return fail')
    addon.function(prefix + "/check", check)
    # Hook only into possible unique-type counts; the matcher rejects excess
    # identities even when they are allowed by a broad ingredient category.
    covers = {frozenset()}
    for group in groups:
        choices = {used | {item} for used in covers for item in group}
        covers = {used for used in choices if not any(other < used for other in choices)}
    minimum = min(map(len, covers))
    if serving_container:
        minimum = max(1, minimum - 1)
    for unique in ([] if stove_only else range(minimum, min(5, len(groups)) + 1)):
        addon.tag("cnk", "function", f"addons/recipes/cooking_pot/{unique}", [f"{NS}:{prefix}/check"])
    for depth, _ in enumerate(groups):
        node = []
        for slot in range(width):
            node.append(f"execute if score $ff_match cnk.dummy matches 0 if score $ff_c{slot} cnk.dummy matches 1.. if score $ff_g{depth}s{slot} cnk.dummy matches 1 run function {NS}:{prefix}/step_{depth}_slot_{slot}")
            addon.function(f"{prefix}/step_{depth}_slot_{slot}", [f"scoreboard players remove $ff_c{slot} cnk.dummy 1", f"data modify storage {NS}:temp recipe.slots[{depth}] set value {slot}", f"function {NS}:{prefix}/step_{depth + 1}", f"execute if score $ff_match cnk.dummy matches 0 run scoreboard players add $ff_c{slot} cnk.dummy 1"])
        addon.function(f"{prefix}/step_{depth}", node)
    leaf = []
    for slot in range(width):
        leaf.append("scoreboard players set $ff_covered cnk.dummy 0")
        for used in range(width):
            leaf.append(f"execute if score $ff_c{used} cnk.dummy < $ff_i{used} cnk.dummy if score $ff_k{slot} cnk.dummy = $ff_k{used} cnk.dummy run scoreboard players set $ff_covered cnk.dummy 1")
        leaf.append(f"execute if score $ff_i{slot} cnk.dummy matches 1.. if score $ff_covered cnk.dummy matches 0 run return fail")
    leaf += ["scoreboard players set $ff_match cnk.dummy 1", "return 1"]
    addon.function(f"{prefix}/step_{len(groups)}", leaf)
    cook = []
    for unit in range(len(groups)):
        cook += [f"data modify storage {NS}:temp recipe.current.slot set from storage {NS}:temp recipe.slots[{unit}]", (f"function cnk:recipes/remove with storage {NS}:temp recipe.current" if stove_only else f"function {NS}:recipes/consume_slot with storage {NS}:temp recipe.current")]
    cook += [f"loot spawn ~ ~0.25 ~ loot {output}"] if quantity == 1 else [f"scoreboard players set $count cnk.dummy {quantity}", f"loot spawn ~ ~0.25 ~ loot {NS}:quantities/{recipe_id}"]
    if quantity != 1:
        addon.json(f"data/{NS}/loot_table/quantities/{recipe_id}.json", {"pools": [{"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": output, "modifier": [{"type": "minecraft:set_count", "count": quantity}]}]}]})
    cook += ["function cnk:cooking_pot/effects/finish_cooking"]
    addon.function(prefix + "/cook", cook)


def shared_consumption(addon):
    addon.function("recipes/consume_slot", [
        'execute if data storage farmstead_feast:temp recipe.current{slot:5} run return run function farmstead_feast:recipes/consume_serving',
        '$data modify storage cnk:temp cooking_pot.slot set value $(slot)',
        '$execute at @s if items block ~ ~ ~ container.$(slot) *[minecraft:custom_data~{cnk:{pail:{}}}] run return run function farmstead_feast:recipes/consume_pail',
        'data remove storage farmstead_feast:temp remainder',
        '$execute at @s run data modify storage farmstead_feast:temp remainder set from block ~ ~ ~ Items[{Slot:$(slot)b}].components."minecraft:use_remainder"',
        '$execute at @s if items block ~ ~ ~ container.$(slot) minecraft:milk_bucket run data modify storage farmstead_feast:temp remainder set value {id:"minecraft:bucket",count:1}',
        '$execute at @s if items block ~ ~ ~ container.$(slot) minecraft:water_bucket run data modify storage farmstead_feast:temp remainder set value {id:"minecraft:bucket",count:1}',
        '$execute at @s if items block ~ ~ ~ container.$(slot) minecraft:honey_bottle run data modify storage farmstead_feast:temp remainder set value {id:"minecraft:glass_bottle",count:1}',
        '$execute at @s if items block ~ ~ ~ container.$(slot) *[minecraft:custom_data~{cnk:{ingredient:{type:"milk_bottle"}}}] run data modify storage farmstead_feast:temp remainder set value {id:"minecraft:glass_bottle",count:1}',
        'execute if data storage farmstead_feast:temp remainder unless data storage farmstead_feast:temp remainder.count run data modify storage farmstead_feast:temp remainder.count set value 1',
        'function cnk:recipes/remove with storage cnk:temp cooking_pot',
        'execute if data storage farmstead_feast:temp remainder.id run function farmstead_feast:recipes/remainder with storage farmstead_feast:temp remainder',
    ])
    addon.function("recipes/consume_pail", ["execute at @s run data modify storage cnk:temp data set from block ~ ~ ~ Items", "function cnk:data_sanitiser/main", "data modify storage cnk:temp cooking_pot.Items set from storage cnk:temp data", "function cnk:recipes/remove_pail with storage cnk:temp cooking_pot"])
    addon.function("recipes/remainder", '$loot spawn ~ ~0.25 ~ loot {pools:[{rolls:1,entries:[{type:"minecraft:item",name:"$(id)",modifier:[{type:"minecraft:set_count",count:$(count)}]}]}]}')
    addon.function('recipes/consume_serving', [
        'execute store result score $ff_serving_count cnk.dummy run data get entity @n[type=minecraft:item,tag=ff.serving_container,distance=..1] Item.count',
        'scoreboard players remove $ff_serving_count cnk.dummy 1',
        'execute if score $ff_serving_count cnk.dummy matches 1.. store result entity @n[type=minecraft:item,tag=ff.serving_container,distance=..1] Item.count int 1 run scoreboard players get $ff_serving_count cnk.dummy',
        'execute if score $ff_serving_count cnk.dummy matches 0 run kill @n[type=minecraft:item,tag=ff.serving_container,distance=..1]',
        'tag @e[type=minecraft:item,tag=ff.serving_container,distance=..1] remove ff.serving_container',
    ])
