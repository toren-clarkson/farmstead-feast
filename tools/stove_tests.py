"""Exercise every skillet route through CNK's actual stove hopper tick."""
from catalog import ROOT, NS, read_json
from skillet import cooking_time
from ingredients import ingredient_pattern


def stove_commands():
    commands, checks = [], []
    stove = '@e[type=minecraft:item_display,tag=ff.stove_test,limit=1]'
    def check(condition, label):
        checks.append(label)
        commands.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    commands += ['setblock 12 65 12 minecraft:air', 'setblock 12 65 12 minecraft:hopper[facing=down]',
        'summon minecraft:item_display 12.5 65 12.5 {Tags:["ff.stove_test","cnk.cooking_pot","cnk.stove"]}']
    for index, route in enumerate(read_json(ROOT/'reports/food-integrations.json')['pan']['recipes']):
        name = str(index)
        ingredient = route['inputs'][0]
        namespace, item = ingredient.split(':')
        commands += ['kill @e[type=minecraft:item]', 'data merge block 12 65 12 {Items:[]}']
        if namespace == 'minecraft':
            commands.append(f'item replace block 12 65 12 container.2 with {ingredient} 2')
        else:
            commands += [f'loot replace block 12 65 12 container.2 loot {namespace}:food/{item}',
                         'item modify block 12 65 12 container.2 {type:"minecraft:set_count",count:2}']
        commands += [f'scoreboard players set {stove} cnk.cook_cooldown 0',
            f'scoreboard players set {stove} cnk.cook_time 0',
            'scoreboard players set $cooking_pot_lock cnk.dummy 0',
            f'execute as {stove} at @s run function cnk:cooking_pot/tick']
        check(f'score {stove} cnk.cook_time matches 1', 'stove_'+name+'_starts_original_hopper_tick')
        check('data block 12 65 12 Items[{Slot:2b,count:2}]', 'stove_'+name+'_retains_input_until_done')
        commands += [f'scoreboard players set {stove} cnk.cook_time {cooking_time(route["original_ticks"])//2-1}',
            f'execute as {stove} at @s run function cnk:cooking_pot/tick']
        output = route['output']
        ns, item = output.split(':')
        condition='entity @e[type=minecraft:item,nbt={Item:{count:'+str(route['count'])+','+ingredient_pattern(output)[1:-1]+'}}]'
        check(condition, 'stove_'+name+'_canonical_output_and_yield')
        check('data block 12 65 12 Items[{Slot:2b,count:1}]', 'stove_'+name+'_consumes_only_one_stacked_unit')
        if route['source'].startswith('barbequesdelight:'):
            label='stove_'+name+'_retains_skewer_stick_in_food';checks.append(label)
            commands.append('execute if entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:stick"}}] run say FF_TEST_FAIL '+label)
    # Test the actual new check on each excluded variant, using a valid recipe.
    for tag in ['cnk.cooking_pot','cnk.panless_stove','cnk.fizz_oven']:
        commands += [f'tag {stove} remove cnk.stove', f'tag {stove} add {tag}']
        if tag != 'cnk.cooking_pot':
            commands.append(f'tag {stove} add cnk.stove')
        commands += ['scoreboard players set $cooking_pot_lock cnk.dummy 0',
            f'execute as {stove} at @s run function {NS}:stove/check']
        check('score $cooking_pot_lock cnk.dummy matches 0', 'skillet_routes_exclude_'+tag.replace('.','_'))
        commands.append(f'tag {stove} remove {tag}')
    commands += [f'kill {stove}', 'setblock 12 65 12 minecraft:air']
    return checks, commands
