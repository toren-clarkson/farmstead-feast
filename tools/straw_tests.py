"""Native mined-block loot and canonical rice Straw integration."""

from catalog import NS


def straw_commands():
    checks, commands = [], []
    send = commands.append
    actor = '@e[type=minecraft:armor_stand,tag=ff.straw_actor,limit=1]'
    crop = '@e[type=minecraft:item_display,tag=ff.straw_rice,limit=1]'
    straw = 'entity @e[type=minecraft:item,nbt={Item:{components:{"minecraft:custom_data":{' + NS + ':{id:"straw"}}}}}]'
    def check(condition, name):
        checks.append(name)
        send(f'execute unless {condition} run say FF_TEST_FAIL {name}')
    def absent(condition, name):
        checks.append(name)
        send(f'execute if {condition} run say FF_TEST_FAIL {name}')
    send('summon minecraft:armor_stand 14.5 66 4.5 {Tags:["ff.straw_actor"],NoGravity:1b,Invisible:1b}')
    send('setblock 14 64 4 minecraft:farmland')
    def mine(tool, age=7, hand='mainhand'):
        send('kill @e[type=minecraft:item]')
        send(f'setblock 14 65 4 minecraft:wheat[age={age}]')
        send(f'item replace entity {actor} weapon.mainhand with minecraft:air')
        send(f'item replace entity {actor} weapon.offhand with minecraft:air')
        if ':' in tool:
            send(f'loot replace entity {actor} weapon.{hand} loot {tool}')
        else:
            send(f'item replace entity {actor} weapon.{hand} with minecraft:{tool}')
        send(f'execute as {actor} run loot spawn 14.5 66 4.5 mine 14 65 4 {hand}')
    mine('cnk:tools/iron_knife')
    check(straw, 'mature_wheat_adds_straw_with_canonical_knife')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:wheat"}}]', 'straw_keeps_original_wheat_drop')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:wheat_seeds"}}]', 'straw_keeps_original_wheat_seed_pool')
    mine('cnk:tools/iron_knife', 0)
    absent(straw, 'immature_wheat_does_not_add_straw')
    mine('shears')
    absent(straw, 'ordinary_shears_are_not_knife_straw_harvesters')
    mine('air')
    absent(straw, 'empty_hand_does_not_add_straw')
    mine('cnk:tools/iron_scythe')
    check(straw, 'mature_wheat_accepts_existing_scythe')
    mine('cnk:tools/iron_scythe', hand='offhand')
    check(straw, 'native_loot_accepts_offhand_scythe')
    send(f'execute as {actor} store result score $ff_tool_test cnk.dummy run function {NS}:straw/is_harvester')
    check('score $ff_tool_test cnk.dummy matches 1', 'rice_actor_accepts_offhand_scythe')
    # The native CNK bulk path mines with the held tool, then replants with
    # block drops disabled. It must emit exactly one bonus per original plant.
    send(f'item replace entity {actor} weapon.offhand with minecraft:air')
    send(f'loot replace entity {actor} weapon.mainhand loot cnk:tools/iron_scythe')
    for x in range(8,11):
        for z in range(7,10):
            send(f'setblock {x} 64 {z} minecraft:farmland')
            send(f'setblock {x} 65 {z} minecraft:wheat[age=7]')
    send('kill @e[type=minecraft:item]')
    send('scoreboard players set $tile_drops cnk.dummy 1')
    send(f'execute as {actor} positioned 9.5 65 8.5 run function cnk:scythe/cut')
    send('execute store result score $ff_straw_count cnk.dummy run execute if ' + straw)
    check('score $ff_straw_count cnk.dummy matches 9', 'bulk_wheat_harvest_emits_one_straw_per_plant')
    for x in range(8,11):
        for z in range(7,10):
            check(f'block {x} 65 {z} minecraft:wheat[age=0]', f'bulk_straw_wheat_replants_{x}_{z}')
    send('gamerule block_drops true')
    # Canonical rice uses its own max age, not the FD panicle's age index.
    send('summon minecraft:item_display 13.5 66 12.5 {Tags:["ff.straw_rice"]}')
    send(f'scoreboard players set {crop} cnk.max_age 5')
    send(f'scoreboard players set {crop} cnk.age 5')
    send('scoreboard players set $ff_straw_tool cnk.dummy 1')
    send('kill @e[type=minecraft:item]')
    send(f'execute as {crop} at @s run function {NS}:straw/rice_with_tool')
    check(straw, 'canonical_mature_rice_emits_straw')
    send(f'scoreboard players set {crop} cnk.age 4')
    send('kill @e[type=minecraft:item]')
    send(f'execute as {crop} at @s run function {NS}:straw/rice_with_tool')
    absent(straw, 'immature_rice_emits_no_straw')
    send(f'scoreboard players set {crop} cnk.age 5')
    send('scoreboard players set $ff_straw_tool cnk.dummy 0')
    send(f'execute as {crop} at @s run function {NS}:straw/rice_with_tool')
    absent(straw, 'unqualified_rice_tool_emits_no_straw')
    send('scoreboard players set $ff_straw_tool cnk.dummy 1')
    send(f'execute as {crop} at @s run function {NS}:straw/rice')
    absent(straw, 'passive_rice_cleanup_does_not_borrow_stale_tool')
    # Execute the real native grass loot repeatedly; source chance is checked
    # exactly by the source regression, rather than asserting a random count.
    send('setblock 14 65 4 minecraft:short_grass')
    send(f'loot replace entity {actor} weapon.mainhand loot cnk:tools/iron_knife')
    for _ in range(100):
        send(f'execute as {actor} run loot spawn 14.5 66 4.5 mine 14 65 4 mainhand')
    check(straw, 'native_short_grass_can_drop_straw')
    send('kill @e[type=minecraft:item]')
    send(f'item replace entity {actor} weapon.mainhand with minecraft:shears')
    send(f'execute as {actor} run loot spawn 14.5 66 4.5 mine 14 65 4 mainhand')
    absent(straw, 'grass_shears_keep_native_drop_without_straw')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:short_grass"}}]', 'grass_shears_keep_original_block_drop')
    send(f'loot replace entity {crop} contents loot {NS}:materials/straw')
    check(f'items entity {crop} contents *[minecraft:cooking_fuel,minecraft:compostable]', 'straw_has_native_fuel_and_compost_properties')
    absent(f'items entity {crop} contents *[minecraft:consumable]', 'straw_is_not_edible')
    check(f'data entity {crop} item.components."minecraft:lore"[{{translate:"{NS}.tooltip"}}]', 'straw_uses_farmstead_feast_source_label')
    return checks, commands
