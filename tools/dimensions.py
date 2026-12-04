"""Discover dimension IDs and tick extension crops/stations once per dimension."""

from catalog import NS


def dimension_support(addon):
    addon.function('dimensions/load', [
        'execute unless data storage farmstead_feast:runtime dimensions run data modify storage farmstead_feast:runtime dimensions set value [{id:"minecraft:overworld"},{id:"minecraft:the_nether"},{id:"minecraft:the_end"}]',
        f'schedule function {NS}:dimensions/discover 20t replace',
        f'schedule function {NS}:dimensions/crops 50t replace',
        f'schedule function {NS}:dimensions/stations 2t replace'])
    addon.tag('minecraft', 'function', 'load', [f'{NS}:dimensions/load'])
    addon.function('dimensions/discover', [f'schedule function {NS}:dimensions/discover 20t replace',
        f'execute as @a run function {NS}:dimensions/from_player'])
    addon.function('dimensions/from_player', [
        'data remove storage farmstead_feast:temp dimension',
        'data modify storage farmstead_feast:temp dimension.id set from entity @s Dimension',
        f'execute if data storage {NS}:temp dimension.id run function {NS}:dimensions/register with storage {NS}:temp dimension'])
    addon.function('dimensions/register', [
        '$execute if data storage farmstead_feast:runtime dimensions[{id:"$(id)"}] run return 0',
        '$execute in $(id) run data modify storage farmstead_feast:runtime dimensions append value {id:"$(id)"}'])
    addon.function('dimensions/validate', '$execute in $(id) run return 1')
    for kind, interval in [('crops',50), ('stations',2)]:
        addon.function('dimensions/' + kind, [f'schedule function {NS}:dimensions/{kind} {interval}t replace',
            f'data modify storage {NS}:temp dimension_{kind} set from storage {NS}:runtime dimensions',
            f'execute if data storage {NS}:temp dimension_{kind}[0] run function {NS}:dimensions/{kind}_next'])
        addon.function('dimensions/' + kind + '_next', [
            'scoreboard players set $ff_dimension_valid cnk.dummy 0',
            f'function {NS}:dimensions/{kind}_in with storage {NS}:temp dimension_{kind}[0]',
            f'execute unless score $ff_dimension_valid cnk.dummy matches 1 run function {NS}:dimensions/remove with storage {NS}:temp dimension_{kind}[0]',
            f'data remove storage {NS}:temp dimension_{kind}[0]',
            f'execute if data storage {NS}:temp dimension_{kind}[0] run function {NS}:dimensions/{kind}_next'])
    addon.function('dimensions/remove', '$data remove storage farmstead_feast:runtime dimensions[{id:"$(id)"}]')
    # The base already ticks Overworld crops. The existing Pan dispatcher also
    # covers the Nether and End; skip those station scans to avoid double cooking.
    addon.function('dimensions/crops_in', ['$execute in $(id) run scoreboard players set $ff_dimension_valid cnk.dummy 1', f'$execute in $(id) run function {NS}:dimensions/crops_here'])
    addon.function('dimensions/crops_here', [
        'execute if dimension minecraft:overworld run return 1',
        *[f'execute as @e[type=minecraft:item_display,tag={NS}.{crop}_crop] at @s run function {NS}:crops/{crop}/tick' for crop in ['onion','cabbage']],
        'return 1'])
    addon.function('dimensions/stations_in', ['$execute in $(id) run scoreboard players set $ff_dimension_valid cnk.dummy 1', f'$execute in $(id) run function {NS}:dimensions/stations_here'])
    addon.function('dimensions/stations_here', [
        *[f'execute if dimension {name} run return 1' for name in ['minecraft:overworld','minecraft:the_nether','minecraft:the_end']],
        f'execute as @e[type=minecraft:item_display,tag={NS}.pan] at @s run function {NS}:pan/placed/tick', 'return 1'])
    return {'automatic_discovery': 'Player dimensions are registered every 20 ticks; IDs persist across reloads. Only loaded entities tick, with no force-loading.',
            'registration': 'function farmstead_feast:dimensions/register {id:"namespace:dimension"}',
            'crops': 'Added onion/cabbage crops tick every 50 ticks outside the Overworld; original Overworld dispatch remains canonical.',
            'stations': 'Placed Pan ticks every 2 ticks in custom dimensions; existing vanilla-dimension dispatchers remain canonical.',
            'scope': 'Extension crops and placed Pan only. Base CNK stations/crops and other extension mechanics retain their existing dimension behavior.'}
