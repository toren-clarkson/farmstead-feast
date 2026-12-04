"""Real cutting-board material routes, rejected tools and book disclosure."""

from catalog import NS, ROOT, read_json


def material_commands():
    checks, commands = [], []
    send = commands.append
    display = '@e[type=minecraft:item_display,tag=ff.material_test,limit=1]'
    def check(condition, label):
        checks.append(label)
        send(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    def absent(condition, label):
        checks.append(label)
        send(f'execute if {condition} run say FF_TEST_FAIL {label}')
    def insert(item):
        if item.startswith(NS+':'):
            send(f'loot replace entity {display} contents loot {NS}:materials/{item.split(":")[1]}')
        else:
            send(f'item replace entity {display} contents with {item} 1')
    routes = read_json(ROOT / 'reports/food-integrations.json')['materials']['implemented']
    for route in routes:
        name = route['source_recipe'].split('/')[-1]
        tool = {'knife': 1, 'axe': 2, 'shovel': 3, 'hoe': 4, 'pickaxe': 5, 'shears': 6}[route['tool']]
        for correct in [False, True]:
            send('kill @e[type=minecraft:item]')
            send(f'kill {display}')
            send('summon minecraft:item_display 12.5 66 10.5 {Tags:["ff.material_test"]}')
            insert(route['accepted_ingredients'][0])
            send(f'scoreboard players set $ff_material_tool cnk.dummy {tool if correct else tool % 6 + 1}')
            function = f'{NS}:materials/cutting/nonknife'
            send(f'execute as {display} at @s run function {function}')
            if correct:
                absent(f'entity {display}', name + '_consumes_one_material')
                for index, part in enumerate(route['outputs']):
                    if part['chance'] < 1:
                        continue
                    if part['item'].startswith('minecraft:'):
                        predicate = '{Item:{id:"' + part['item'] + '",count:' + str(part['count']) + '}}'
                    elif part['item'].startswith('cnk:'):
                        predicate = '{Item:{count:'+str(part['count'])+',components:{"minecraft:item_model":"'+part['item']+'"}}}'
                    else:
                        predicate = '{Item:{count:' + str(part['count']) + ',components:{"minecraft:custom_data":{' + NS + ':{id:"' + part['item'].split(':')[1] + '"}}}}}'
                    check('entity @e[type=minecraft:item,nbt=' + predicate + ']', name + '_source_output_' + str(index))
            else:
                check(f'entity {display}', name + '_rejects_wrong_tool_without_consumption')
                absent('entity @e[type=minecraft:item]', name + '_wrong_tool_has_no_output')
        # Also check normal knife dispatch instead of just the material dispatcher.
        if tool == 1:
            send('kill @e[type=minecraft:item]')
            send('summon minecraft:item_display 12.5 66 10.5 {Tags:["ff.material_test"]}')
            insert(route['accepted_ingredients'][0])
            send(f'execute as {display} at @s run function cnk:cutting_board/cut/main')
            absent(f'entity {display}', name + '_uses_original_knife_dispatch')
        for variant in route['accepted_ingredients'][1:]:
            send('kill @e[type=minecraft:item]')
            send(f'kill {display}')
            send('summon minecraft:item_display 12.5 66 10.5 {Tags:["ff.material_test"]}')
            insert(variant)
            send(f'scoreboard players set $ff_material_tool cnk.dummy {tool}')
            send(f'execute as {display} at @s run function {NS}:materials/cutting/nonknife')
            absent(f'entity {display}', name + '_accepts_' + variant.split(':')[1])
            first = route['outputs'][0]
            if first['chance'] == 1:
                check('entity @e[type=minecraft:item,nbt={Item:{id:"' + first['item'] + '",count:' + str(first['count']) + '}}]', name + '_variant_preserves_source_yield_' + variant.split(':')[1])
    send('summon minecraft:item_display 12.5 66 10.5 {Tags:["ff.material_test"]}')
    send(f'loot replace entity {display} contents loot {NS}:materials/tree_bark')
    check(f'items entity {display} contents *[minecraft:cooking_fuel]', 'tree_bark_is_native_furnace_fuel')
    check(f'items entity {display} contents *[minecraft:compostable]', 'tree_bark_uses_native_composting')
    absent(f'items entity {display} contents *[minecraft:food]', 'tree_bark_is_not_edible')
    absent(f'items entity {display} contents *[minecraft:consumable]', 'tree_bark_does_not_keep_poisonous_potato_consumption')
    check(f'data entity {display} item.components."minecraft:lore"[{{translate:"{NS}.tooltip"}}]', 'tree_bark_has_extension_brand')
    send('data modify storage cnk:temp database.player_data set value {}')
    send('data modify storage cnk:temp cookbook.current_page set value {}')
    send('data modify storage cnk:temp cookbook.data.material_output_hover set value []')
    send(f'data modify storage {NS}:temp material.output set value {{check:"item.{NS}.tree_bark",count:1,percent:100}}')
    send(f'function {NS}:materials/book/output with storage {NS}:temp material.output')
    check('data storage cnk:temp cookbook.data.material_output_hover[{translate:"item.cnk.unknown"}]', 'material_book_hides_unknown_secondary_output')
    absent(f'data storage cnk:temp cookbook.data.material_output_hover[{{translate:"item.{NS}.tree_bark"}}]', 'material_book_does_not_leak_bark_identity')
    send(f'data modify storage cnk:temp database.player_data."item.{NS}.tree_bark" set value true')
    send(f'function {NS}:materials/book/output with storage {NS}:temp material.output')
    check(f'data storage cnk:temp cookbook.data.material_output_hover[{{translate:"item.{NS}.tree_bark"}}]', 'material_book_shows_discovered_secondary_output')
    send(f'data modify storage {NS}:temp material.output set value {{check:"item.minecraft.flint",count:1,percent:10}}')
    send(f'function {NS}:materials/book/output with storage {NS}:temp material.output')
    check('data storage cnk:temp cookbook.data.material_output_hover[{text:" (10%)"}]', 'material_book_shows_source_chance')
    # Items belonging to another datapack must not be converted as vanilla inputs.
    send('kill @e[type=minecraft:item]')
    send(f'item replace entity {display} contents with minecraft:oak_log[minecraft:custom_data={{other_pack:{{id:"special_log"}}}}]')
    send('scoreboard players set $ff_material_tool cnk.dummy 2')
    send(f'execute as {display} at @s run function {NS}:materials/cutting/nonknife')
    check(f'entity {display}', 'material_routes_protect_custom_items_from_other_packs')
    absent('entity @e[type=minecraft:item]', 'custom_log_does_not_yield_bark')
    for level, expected in [(0,10000), (1,20000), (3,40000)]:
        send(f'data modify storage {NS}:temp material.tool set value {{id:"minecraft:iron_shovel",count:1,components:{{"minecraft:enchantments":{{"minecraft:fortune":{level}}}}}}}')
        send(f'function {NS}:materials/cutting/read_fortune')
        send(f'function {NS}:materials/cutting/chance {{base:10000}}')
        check(f'score $ff_material_chance cnk.dummy matches {expected}', 'material_fortune_probability_' + str(level))
    # FD's two iron-nugget saddle outputs roll independently, rather than
    # returning either zero or two nuggets as one whole-stack chance.
    send('kill @e[type=minecraft:item]')
    send('scoreboard players set $ff_material_fortune cnk.dummy 0')
    send(f'function {NS}:materials/cutting/chance {{base:0}}')
    send(f'execute as {display} at @s run function {NS}:materials/cutting/roll {{loot:"{NS}:materials/salvaging/saddle/bonus_1"}}')
    absent('entity @e[type=minecraft:item]', 'zero_chance_salvaging_never_adds_byproduct')
    send('scoreboard players set $ff_material_fortune cnk.dummy 5')
    send(f'function {NS}:materials/cutting/chance {{base:50000}}')
    send(f'execute as {display} at @s run function {NS}:materials/cutting/roll {{loot:"{NS}:materials/salvaging/saddle/bonus_1"}}')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:iron_nugget",count:1}}]', 'saddle_bonus_roll_is_one_unit_at_guaranteed_chance')
    send('kill @e[type=minecraft:item]')
    # Each new tool selector is checked against the actual 26.3 item tags.
    for item, selector in [('iron_hoe','#minecraft:hoes'), ('iron_pickaxe','#minecraft:pickaxes'), ('shears','minecraft:shears')]:
        send(f'item replace entity {display} contents with minecraft:{item}')
        check(f'items entity {display} contents {selector}', 'native_tool_selector_' + item)
    send('kill @e[type=minecraft:item]')
    send(f'item replace entity {display} contents with minecraft:leather_helmet[minecraft:damage=35]')
    send('scoreboard players set $ff_material_tool cnk.dummy 6')
    send(f'execute as {display} at @s run function {NS}:materials/cutting/nonknife')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:leather",count:1}}]', 'damaged_leather_armor_keeps_source_salvaging_yield')
    absent(f'entity {display}', 'damaged_leather_armor_is_consumed_once')
    send('kill @e[type=minecraft:item]')
    send('summon minecraft:item_display 12.5 66 10.5 {Tags:["ff.material_test"]}')
    send(f'item replace entity {display} contents with minecraft:chest_minecart[minecraft:container=[{{slot:0,item:{{id:"minecraft:diamond",count:7}}}}]]')
    send('scoreboard players set $ff_material_tool cnk.dummy 4')
    send(f'execute as {display} at @s run function {NS}:materials/cutting/nonknife')
    check(f'entity {display}', 'salvaging_does_not_consume_stored_container_items')
    check(f'data entity {display} item.components."minecraft:container"[0].item{{id:"minecraft:diamond",count:7}}', 'salvaging_preserves_stored_container_payload')
    absent('entity @e[type=minecraft:item]', 'protected_container_has_no_salvaging_output')
    return checks, commands
