"""Real-command regression cases for ingredient capacity and book integration."""

from catalog import NS


def integration_commands():
    checks, commands = [], []
    send = commands.append
    def check(condition, label):
        checks.append(label)
        send(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    def absent(condition, label):
        checks.append(label)
        send(f'execute if {condition} run say FF_TEST_FAIL {label}')
    pot = '@e[type=minecraft:item_display,tag=ff.test_pot,limit=1]'
    def fixture(values):
        send('kill @e[type=minecraft:item]')
        send('data merge block 0 65 5 {Items:[]}')
        send(f'scoreboard players reset {pot} cnk.cook_cooldown')
        send(f'scoreboard players set {pot} cnk.cook_time 100')
        for slot, (item, count) in enumerate(values):
            namespace, name = item.split(':', 1)
            if namespace == 'minecraft':
                send(f'item replace block 0 65 5 container.{slot} with {item} {count}')
            else:
                send(f'loot replace block 0 65 5 container.{slot} loot {namespace}:food/{name}')
                send(f'item modify block 0 65 5 container.{slot} {{type:"minecraft:set_count",count:{count}}}')
    def cook():
        send(f'execute as {pot} at @s run function cnk:cooking_pot/tick')
    def food(name, count=None):
        return 'entity @e[type=minecraft:item,nbt={Item:{' + (f'count:{count},' if count else '') + f'components:{{"minecraft:custom_data":{{{NS}:{{id:"{name}"}}}}}}' + '}}]'

    fixture([('cnk:tomato', 1), ('minecraft:bowl', 1)])
    cook()
    absent(food('tomato_sauce'), 'sauce_rejects_one_tomato')
    check('items block 0 65 5 container.0 *[minecraft:custom_data~{cnk:{ingredient:{type:"tomato"}}}]', 'shortage_preserves_ingredients')
    fixture([('cnk:tomato', 2), ('minecraft:bowl', 1)])
    cook()
    check(food('tomato_sauce'), 'sauce_consumes_two_units_from_one_stack')
    absent('items block 0 65 5 container.* *', 'sauce_consumes_exact_inputs')
    fixture([('cnk:tomato', 1), ('cnk:tomato', 2), ('minecraft:bowl', 1)])
    cook()
    check(food('tomato_sauce'), 'sauce_accepts_split_stacks')
    send('execute store result score $remaining ff.test run data get block 0 65 5 Items[0].count')
    check('score $remaining ff.test matches 1', 'sauce_leaves_surplus_unit')
    fixture([('cnk:tomato', 2), ('minecraft:bowl', 1), ('minecraft:sugar', 1)])
    cook()
    absent(food('tomato_sauce'), 'sauce_rejects_unrelated_ingredient')

    fixture([('cnk:dough', 1), (NS + ':cabbage', 1), (NS + ':onion', 1), ('minecraft:brown_mushroom', 1)])
    cook()
    check(food('dumplings', 2), 'dumplings_mushroom_alternative_and_source_yield')
    absent('items block 0 65 5 container.* *', 'dumplings_consumes_each_required_ingredient')
    fixture([('cnk:dough',1),(NS+':cabbage',1),(NS+':onion',1),('minecraft:shelf_mushroom',1)])
    cook()
    absent(food('dumplings'),'shelf_mushroom_cannot_replace_explicit_brown_mushroom_in_dumplings')
    fixture([(NS+':cabbage',1),('minecraft:shelf_mushroom',1)])
    cook()
    check(food('cabbage_rolls'),'shelf_mushroom_cooks_fd_cabbage_rolls_in_original_pot')
    absent('items block 0 65 5 container.* *','shelf_cabbage_rolls_consume_exact_ingredients')
    fixture([('minecraft:shelf_mushroom',1),('cnk:rice',1),('cnk:stock',1)])
    cook()
    check('entity @e[type=minecraft:item,nbt={Item:{components:{"minecraft:item_model":"cnk:mushroom_risotto"}}}]','shelf_mushroom_cooks_original_cnk_risotto')
    absent('items block 0 65 5 container.* *','original_cnk_risotto_consumes_its_shelf_mushroom')
    fixture([('minecraft:shelf_mushroom',2),('cnk:rice',1),('cnk:stock',1)])
    cook()
    check('items block 0 65 5 container.0 minecraft:shelf_mushroom[count=1]','original_cnk_risotto_preserves_one_surplus_shelf_mushroom')
    fixture([('minecraft:carrot',1),('minecraft:shelf_mushroom',1),('cnk:noodles',1),('cnk:lettuce',1),('minecraft:bowl',1)])
    cook()
    absent(food('vegetable_noodles'),'one_shelf_unit_cannot_satisfy_both_vegetable_and_mushroom')
    fixture([('minecraft:carrot',1),('minecraft:shelf_mushroom',2),('cnk:noodles',1),('cnk:lettuce',1),('minecraft:bowl',1)])
    cook()
    check(food('vegetable_noodles'),'separate_shelf_units_can_fill_vegetable_and_mushroom_requirements')
    absent('items block 0 65 5 container.* *','shelf_noodles_consume_only_reserved_units')
    fixture([('cnk:dough', 1), (NS + ':cabbage', 1), (NS + ':onion', 1), ('minecraft:cooked_beef', 1)])
    cook()
    absent(food('dumplings'), 'dumplings_rejects_cooked_meat_for_raw_meat')

    fixture([('minecraft:carrot', 1), ('minecraft:brown_mushroom', 1), ('cnk:noodles', 1), ('cnk:lettuce', 1), ('minecraft:bowl', 1)])
    cook()
    # A spare mushroom/leafy green can fulfill the vegetable group, but a single
    # unit already reserved for another group must never fulfill it twice.
    absent(food('vegetable_noodles'), 'overlapping_domains_cannot_reuse_one_unit')
    fixture([('minecraft:carrot', 2), ('minecraft:brown_mushroom', 1), ('cnk:noodles', 1), ('cnk:lettuce', 1), ('minecraft:bowl', 1)])
    cook()
    check(food('vegetable_noodles'), 'six_inputs_share_five_pot_slots_with_real_quantity')
    absent('items block 0 65 5 container.* *', 'six_input_recipe_consumes_reserved_units')
    fixture([('minecraft:carrot', 1), ('minecraft:brown_mushroom', 2), ('cnk:noodles', 1), ('cnk:lettuce', 1), ('minecraft:bowl', 1)])
    cook()
    check(food('vegetable_noodles'), 'generic_vegetable_accepts_cnk_mushroom_convention')
    fixture([('minecraft:carrot', 1), ('minecraft:brown_mushroom', 1), ('cnk:noodles', 1), ('cnk:lettuce', 1), (NS + ':onion', 1)])
    send('summon minecraft:item 0.5 65.75 5.5 {Item:{id:"minecraft:bowl",count:2},PickupDelay:40}')
    cook()
    check(food('vegetable_noodles'), 'full_pot_accepts_five_distinct_ingredients_and_external_bowl')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:bowl",count:1}}]', 'external_serving_consumes_one_bowl_and_preserves_surplus')
    absent('items block 0 65 5 container.* *', 'external_serving_recipe_consumes_all_five_foods')
    absent('data storage cnk:temp cooking_pot.Items[{Slot:5b}]', 'external_serving_does_not_modify_base_cached_inventory')
    fixture([('cnk:dough', 1), (NS + ':cabbage_leaf', 1), (NS + ':onion', 1), ('minecraft:brown_mushroom', 1)])
    send(f'scoreboard players set {pot} cnk.cook_time 98')
    cook()
    absent(food('dumplings'), 'source_cooking_duration_prevents_early_output')
    cook()
    check(food('dumplings', 2), 'source_cooking_duration_finishes_after_required_ticks')
    fixture([(NS + ':onion', 2), ('minecraft:bread', 1), ('minecraft:bowl', 1)])
    send('loot replace block 0 65 5 container.3 loot cnk:tools/pail')
    send('item modify block 0 65 5 container.3 {type:"minecraft:set_custom_data",tag:{cnk:{pail:{liquid:"milk",quantity:2}}}}')
    cook()
    check(food('onion_soup'), 'shared_matcher_accepts_canonical_milk_pail')
    check('data block 0 65 5 Items[{Slot:3b}].components."minecraft:custom_data".cnk.pail{quantity:1}', 'milk_pail_reserves_and_consumes_one_real_measure')

    fixture([(NS + ':onion', 2), (NS + ':pumpkin_slice', 3), ('minecraft:carrot', 1)])
    send('data modify storage cnk:temp data set from block 0 65 5 Items')
    send('function cnk:data_sanitiser/main')
    for station, action in [('cooking_pot', 'crafting'), ('mixing_bowl', 'mix')]:
        send(f'data modify storage cnk:temp {station}.Items set from storage cnk:temp data')
        send(f'function cnk:{station}/{action}/generic/vegetable')
        check('score $vegetable_count cnk.dummy matches 3', station + '_counts_distinct_new_vegetables')
    fixture([(NS + ':ham', 1), (NS + ':beef_patty', 1)])
    send('data modify storage cnk:temp data set from block 0 65 5 Items')
    send('function cnk:data_sanitiser/main')
    send('data modify storage cnk:temp cooking_pot.Items set from storage cnk:temp data')
    send('function cnk:cooking_pot/crafting/generic/meat')
    check('score $meat_count cnk.dummy matches 1', 'raw_ham_joins_meat_without_accepting_cooked_patty')
    fixture([('minecraft:shelf_mushroom',3),('minecraft:brown_mushroom',1),('minecraft:red_mushroom',2),('minecraft:shelf_mushroom',4)])
    send('data modify storage cnk:temp cooking_pot.Items set from block 0 65 5 Items')
    send('function cnk:cooking_pot/crafting/generic/mushroom')
    check('score $mushroom_count cnk.dummy matches 3','three_mushroom_species_count_once_each_regardless_of_stack_or_duplicate_slots')

    send('kill @e[type=minecraft:item]')
    send('data modify storage cnk:temp cutting_board.item set value {components:{"minecraft:custom_data":{cnk:{ingredient:{type:"lettuce"}}}}}')
    send('scoreboard players set $cut_check cnk.dummy 0')
    send(f'function {NS}:recipes/cutting/check')
    absent('entity @e[type=minecraft:item]', 'canonical_cabbage_leaf_step_cannot_duplicate_lettuce')
    send('summon minecraft:item_display 0.5 66 5.5 {Tags:["ff.test_cut"]}')
    cut = '@e[type=minecraft:item_display,tag=ff.test_cut,limit=1]'
    send(f'item replace entity {cut} contents with minecraft:cooked_chicken')
    send(f'execute as {cut} at @s run function cnk:cutting_board/cut/main')
    check(food('cooked_chicken_cuts', 2), 'cooked_chicken_cutting_uses_source_yield')
    absent(f'entity {cut}', 'cutting_consumes_the_source_item_once')

    from catalog import ROOT, read_json
    from ingredients import ingredient_pattern
    report=read_json(ROOT/'reports/food-integrations.json')
    for row in report['trails_tales']['recipes']+report['nethers_delight']['recipes']+report['moredelight']['recipes']+report['ends_delight']['recipes']:
        if row['station'] != 'cutting_board':
            continue
        send('kill @e[type=minecraft:item]')
        send('summon minecraft:item_display 0.5 66 5.5 {Tags:["ff.test_cut"]}')
        value=row['ingredient_groups'][0][0]
        if value.startswith('minecraft:'):
            send(f'item replace entity {cut} contents with {value} 1')
        else:
            send(f'loot replace entity {cut} contents loot {value.split(":")[0]}:food/{value.split(":")[1]}')
        send('scoreboard players set $ff_material_tool cnk.dummy 7')
        send(f'execute as {cut} at @s run function '+(f'{NS}:materials/cutting/nonknife' if row.get('tool',{}).get('item')=='minecraft:nether_star' else 'cnk:cutting_board/cut/main'))
        pattern=ingredient_pattern(row['canonical_output'])
        condition='entity @e[type=minecraft:item,nbt={Item:{count:'+str(row['quantity'])+','+pattern[1:-1]+'}}]'
        check(condition, row['source_recipe'].split(':')[1].replace('/','_')+'_actual_cut_output_and_yield')
        absent(f'entity {cut}', row['source_recipe'].split(':')[1].replace('/','_')+'_cut_consumes_one_input')

    from collections import Counter
    for row in report['nethers_delight']['recipes']+report['trails_tales']['recipes']+report['moredelight']['recipes']+report['ends_delight']['recipes']:
        if row['station']!='camp_oven' or len(row['ingredient_groups'])>5:continue
        values=Counter(group[0] for group in row['ingredient_groups'])
        fixture(list(values.items()))
        send(f'scoreboard players set {pot} cnk.cook_time 1000')
        if row.get('serving_container'):
            send('summon minecraft:item 0.5 66 5.5 {Item:{id:"minecraft:bowl",count:1}}')
            if not row['serving_container'].startswith('minecraft:'):send('loot replace entity @e[type=item,limit=1,sort=nearest] contents loot '+row['serving_container'].replace(':',':food/'))
            else:send('item replace entity @e[type=item,limit=1,sort=nearest] contents with '+row['serving_container'])
        cook()
        check(food(row['canonical_output'].split(':')[1],row['quantity']),'nether_original_pot_'+row['canonical_output'].split(':')[1])
        absent('items block 0 65 5 container.* *','nether_pot_exact_consumption_'+row['canonical_output'].split(':')[1])

    send('execute store result score $lookup_before ff.test run data get storage cnk:cookbook page_lookup."item.cnk.cheesecake"')
    send(f'function {NS}:cookbook/recipes/cutting/sweet_berry_cheesecake/register')
    send('execute store result score $lookup_after ff.test run data get storage cnk:cookbook page_lookup."item.cnk.cheesecake"')
    check('score $lookup_before ff.test = $lookup_after ff.test', 'alternate_cutting_page_keeps_original_recipe_hyperlink')
    send('data modify storage cnk:temp database.player_data set value {"item.farmstead_feast.cabbage_leaf":true}')
    send('data modify storage cnk:temp cookbook.current_page.ingredients set value [{key:"item.cnk.lettuce",font:"cnk.book:icons",alternatives:[{key:"item.cnk.lettuce",font:"cnk.book:icons"},{key:"item.farmstead_feast.cabbage_leaf",font:"farmstead_feast:icons"}]}]')
    send(f'function {NS}:cookbook/groups/resolve')
    check('data storage cnk:temp cookbook.current_page.ingredients[{key:"item.farmstead_feast.cabbage_leaf",font:"farmstead_feast:icons"}]', 'book_shows_discovered_valid_alternative')
    absent('data storage cnk:temp database.player_data{"item.cnk.lettuce":true}', 'alternative_does_not_falsely_discover_another_plant')

    for enabled in ('true', 'false'):
        send(f'gamerule send_command_feedback {enabled}')
        send(f'function {NS}:cookbook/feedback/save')
        send('gamerule send_command_feedback false')
        send(f'function {NS}:cookbook/feedback/restore')
        send('execute store result score $feedback ff.test run gamerule send_command_feedback')
        check(f'score $feedback ff.test matches {1 if enabled == "true" else 0}', 'feedback_restores_previous_' + enabled)
    send('gamerule send_command_feedback true')
    return checks, commands
