"""Exercise every imported assembly through the real CNK insert/stir/finish flow."""

from catalog import ROOT, NS, read_json
from ingredients import ingredient_pattern


def assembly_commands():
    checks, commands = [], []
    send = commands.append
    def check(condition, label):
        checks.append(label)
        send(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    def absent(condition, label):
        checks.append(label)
        send(f'execute if {condition} run say FF_TEST_FAIL {label}')
    parent = '@e[type=minecraft:item_display,tag=ff.test_mix,limit=1]'
    helper = '@e[type=minecraft:item_display,tag=ff.mix_input,limit=1]'
    send('summon minecraft:item_display 10.5 66 10.5 {Tags:["ff.mix_input"]}')
    loot_root = ROOT / '.cache/compiled-cnk/data-pack/data/cnk/loot_table'
    from advancements import Predicates
    from catalog import inventory
    mapper = Predicates(inventory()['merges'], set())
    base = {name: path.as_posix().split('/data/cnk/loot_table/')[-1].removesuffix('.json') for name,path in mapper.base_loot.items()}
    def fixture(items):
        send(f'execute as {parent} on passengers run kill @s')
        send(f'kill {parent}')
        send('kill @e[type=minecraft:item]')
        send('summon minecraft:item_display 10.5 65.5 10.5 {Tags:["ff.test_mix","cnk.mixing_bowl"],item:{id:"minecraft:barrier",count:1,components:{"minecraft:custom_data":{cnk:{}}}}}')
        send(f'scoreboard players set {parent} cnk.item_count 0')
        send(f'scoreboard players set {parent} cnk.mix_time 0')
        for item in items:
            namespace, name = item.split(':', 1)
            if namespace == 'minecraft':
                send(f'item replace entity {helper} contents with {item} 1')
            else:
                loot = 'cnk:' + base[name] if namespace == 'cnk' else NS + ':food/' + name
                send(f'loot replace entity {helper} contents loot {loot}')
            send(f'data modify storage cnk:temp mixing_bowl.input set from entity {helper} item')
            send(f'execute as {parent} at @s run function cnk:mixing_bowl/repeat/insert')
    def start():
        send(f'execute as {parent} at @s run function cnk:mixing_bowl/mix/main')
    def finish():
        for _ in range(10):
            send(f'execute as {parent} at @s run function cnk:mixing_bowl/mix/process')
    def output(item, count):
        pattern = ingredient_pattern(item)
        # Raw item entities always carry the real vanilla carrier; canonical
        # custom data provides the stable identity for extension/base foods.
        return 'entity @e[type=minecraft:item,nbt={Item:{count:' + str(count) + ',' + pattern[1:-1] + '}}]'
    report = read_json(ROOT / 'reports/food-integrations.json')
    rows = report['assembly']['implemented'] + [dict(r, accepted_ingredients=r['ingredient_groups']) for r in report['trails_tales']['recipes'] if r['station']=='mixing_bowl']
    rows += [dict(r,accepted_ingredients=r['ingredient_groups']) for r in report['moredelight']['recipes']+report['ends_delight']['recipes'] if r.get('mixing_alternative')]
    for row in rows:
        items = [next((item for item in group if item == 'cnk:milk_bottle'), group[0]) for group in row['accepted_ingredients']]
        fixture(items)
        start()
        key = row['source_recipe'].split(':')[1].replace('/', '_')
        check('entity @e[tag=ff.test_mix,tag=cnk.mixing]', key + '_starts_in_existing_bowl')
        finish()
        check(output(row['canonical_output'], row['quantity']), key + '_source_output_and_yield')
        check(f'score {parent} cnk.item_count matches 0', key + '_consumes_reserved_units')
    fixture(['minecraft:bread', 'cnk:fried_egg'])
    start()
    absent('entity @e[tag=ff.test_mix,tag=cnk.mixing]', 'egg_sandwich_rejects_one_egg')
    fixture(['minecraft:bread', 'minecraft:egg', 'minecraft:egg'])
    start()
    absent('entity @e[tag=ff.test_mix,tag=cnk.mixing]', 'egg_sandwich_rejects_raw_eggs')
    fixture(['minecraft:wheat', 'minecraft:wheat', 'minecraft:honey_bottle'])
    start()
    finish()
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:glass_bottle",count:1}}]', 'honey_cookie_returns_ingredient_bottle')
    fixture([NS + ':cooked_rice', NS + ':cooked_rice', 'minecraft:carrot', 'minecraft:dried_kelp', 'minecraft:dried_kelp', 'minecraft:dried_kelp'])
    start()
    finish()
    send('scoreboard players set $ff_bowls ff.test 0')
    send('execute as @e[type=minecraft:item,nbt={Item:{id:"minecraft:bowl"}}] store result score @s ff.test run data get entity @s Item.count')
    send('execute as @e[type=minecraft:item,nbt={Item:{id:"minecraft:bowl"}}] run scoreboard players operation $ff_bowls ff.test += @s ff.test')
    check('score $ff_bowls ff.test matches 2', 'kelp_roll_returns_both_rice_bowls')
    fixture(['minecraft:bread', 'cnk:fried_egg', 'cnk:fried_egg'])
    start()
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_1] run kill @s')
    finish()
    absent(output(NS + ':egg_sandwich', 1), 'assembly_revalidates_before_output')
    fixture(['minecraft:bread', 'cnk:fried_egg', 'cnk:fried_egg'])
    start()
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_item] run kill @s')
    finish()
    absent(output(NS + ':egg_sandwich', 1), 'empty_bowl_cannot_reuse_cached_inputs')
    # Test brand migration on actual item stacks without a connected client.
    send(f'loot replace entity {helper} contents loot {NS}:food/ham')
    check(f'data entity {helper} item.components."minecraft:custom_data".{NS}{{brand_version:"1"}}', 'fresh_items_match_migrated_stack_metadata')
    check(f'data entity {helper} item.components."minecraft:lore"[{{translate:"{NS}.tooltip"}}]', 'new_items_use_farmstead_feast_source_line')
    send(f'item modify entity {helper} contents {{type:"minecraft:set_lore",mode:"replace_all",lore:[{{translate:"cnk.tooltip"}},{{text:"Keep this note"}}]}}')
    send(f'data remove entity {helper} item.components."minecraft:custom_data".{NS}.brand_version')
    send(f'item modify entity {helper} contents {NS}:brand_existing')
    send(f'item modify entity {helper} contents {NS}:brand_existing')
    check(f'data entity {helper} item.components."minecraft:lore"[{{translate:"{NS}.tooltip"}}]', 'old_extension_item_badge_is_migrated')
    send(f'execute store result score $ff_lore_count ff.test run data get entity {helper} item.components."minecraft:lore"')
    check('score $ff_lore_count ff.test matches 2', 'branding_is_idempotent_and_keeps_other_lore')
    check(f'data entity {helper} item.components."minecraft:custom_data".{NS}{{id:"ham",brand_version:"1"}}', 'branding_keeps_item_identity')
    send(f'loot replace entity {helper} contents loot cnk:food/tomato')
    send(f'item modify entity {helper} contents {NS}:brand_existing')
    check(f'data entity {helper} item.components."minecraft:lore"[{{translate:"cnk.tooltip"}}]', 'base_item_branding_is_preserved')
    send(f'loot replace entity {helper} contents loot cnk:zzz_secret/pan')
    send(f'item modify entity {helper} contents {{type:"minecraft:set_lore",mode:"replace_all",lore:[{{translate:"cnk.tooltip"}}]}}')
    send(f'data remove entity {helper} item.components."minecraft:custom_data".{NS}.brand_version')
    send(f'item modify entity {helper} contents {NS}:brand_existing')
    check(f'data entity {helper} item.components."minecraft:lore"[{{translate:"{NS}.tooltip"}}]', 'enhanced_pan_uses_farmstead_badge')
    for level, chance in [(0,50),(1,60),(3,80)]:
        send(f'scoreboard players set $ff_looting cnk.dummy {level}')
        send(f'function {NS}:harvest/pig_chance')
        check(f'score $ff_ham_chance cnk.dummy matches {chance}', 'ham_looting_probability_' + str(level))
    for source, result in [('ham','porkchop'),('smoked_ham','cooked_porkchop')]:
        send('kill @e[type=minecraft:item]')
        send('summon minecraft:item_display 10.5 66 10.5 {Tags:["ff.ham_cut"]}')
        cut = '@e[type=minecraft:item_display,tag=ff.ham_cut,limit=1]'
        send(f'loot replace entity {cut} contents loot {NS}:food/{source}')
        send(f'execute as {cut} at @s run function cnk:cutting_board/cut/main')
        check(f'entity @e[type=minecraft:item,nbt={{Item:{{id:"minecraft:{result}",count:2}}}}]', source + '_cuts_into_two_matching_prepared_porkchops')
        check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:bone",count:1}}]', source + '_cutting_preserves_bone_byproduct')
    send('data modify storage cnk:temp cookbook.current_page.ingredients set value [{units:3}]')
    send('data modify storage cnk:temp cookbook.ingredient set value {id:"item.minecraft.wheat",flag:"item.minecraft.wheat",font:"cnk.book:icons",position:1}')
    send('function cnk:cookbook/builder/resolve_ingredient with storage cnk:temp cookbook.ingredient')
    check('score $ff_book_units cnk.dummy matches 3', 'book_hover_reads_source_ingredient_quantity')
    check('data storage cnk:temp cookbook.ingredient.output', 'book_quantity_component_macro_builds_successfully')
    fixture(['minecraft:bread']*8+['minecraft:diamond_axe'])
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_9] run item modify entity @s contents {{type:"minecraft:set_components",components:{{"minecraft:damage":123,"minecraft:custom_name":{{text:"Reserved axe"}},"minecraft:enchantments":{{"minecraft:efficiency":5}}}}}}')
    send(f'execute as {parent} at @s run function cnk:mixing_bowl/hit/on_display')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:diamond_axe",count:1,components:{"minecraft:damage":123,"minecraft:enchantments":{"minecraft:efficiency":5}}}}]', 'nine_slot_bowl_returns_named_damaged_enchanted_tool')
    check('data entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:diamond_axe"}},limit=1] Item.components."minecraft:custom_name"', 'bowl_tool_custom_name_is_preserved')
    for _ in range(8):send(f'execute as {parent} at @s run function cnk:mixing_bowl/hit/on_display')
    absent(f'data entity {parent} Passengers[{{Tags:["cnk.mixing_bowl_item"]}}]', 'nine_slot_bowl_removes_every_reserved_item')
    check(f'score {parent} cnk.item_count matches 0', 'nine_slot_bowl_count_returns_to_zero')
    fixture(['minecraft:bread','minecraft:diamond_axe'])
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_1] run tag @s add cnk.mixing_bowl_5')
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_2] run tag @s add cnk.mixing_bowl_6')
    send(f'execute as {parent} on passengers run tag @s remove cnk.mixing_bowl_1')
    send(f'execute as {parent} on passengers run tag @s remove cnk.mixing_bowl_2')
    send(f'scoreboard players set {parent} cnk.item_count -7')
    send(f'execute as {parent} at @s run function cnk:mixing_bowl/hit/on_display')
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:diamond_axe",count:1}}]', 'legacy_stuck_bowl_reindexes_and_returns_axe')
    check(f'score {parent} cnk.item_count matches 1', 'legacy_stuck_bowl_repairs_negative_counter')
    send(f'execute as {parent} at @s run function cnk:mixing_bowl/hit/on_display')
    send(f'scoreboard players set {parent} cnk.hit_count 3')
    send(f'execute as {parent} at @s run function cnk:mixing_bowl/break/check')
    absent(f'entity {parent}', 'recovered_bowl_can_be_broken_normally')
    fixture(['minecraft:carrot']*12)
    send('summon minecraft:item_display 10.5 65.5 10.5 {Tags:["ff.test_spoon","cnk.mixing_bowl_spoon"],item:{id:"minecraft:wooden_shovel",count:1},transformation:{scale:[0.7f,0.7f,0.7f],translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f]}}')
    check('data entity @e[tag=ff.test_spoon,limit=1] transformation{scale:[0.7f,0.7f,0.7f]}', 'bowl_spoon_fixture_has_original_scale')
    send(f'ride @e[tag=ff.test_spoon,limit=1] mount {parent}')
    send(f'execute as {parent} at @s run function {NS}:assembly/recount_bowl')
    check(f'score {parent} cnk.item_count matches 12', 'legacy_oversized_untagged_bowl_items_are_counted')
    send(f'execute as {parent} on passengers if entity @s[tag=cnk.mixing_bowl_item] unless data entity @s transformation{{scale:[0.4f,0.4f,0.4f]}} run say FF_TEST_FAIL legacy_bowl_item_scale_is_repaired')
    checks.append('legacy_bowl_item_scale_is_repaired')
    for _ in range(12):send(f'execute as {parent} at @s run function cnk:mixing_bowl/hit/on_display')
    absent(f'data entity {parent} Passengers[{{Tags:["cnk.mixing_bowl_item"]}}]', 'overfull_legacy_bowl_returns_every_item')
    check(f'score {parent} cnk.item_count matches 0', 'overfull_legacy_bowl_recovers_to_empty')
    check('data entity @e[tag=ff.test_spoon,limit=1] transformation{scale:[0.7f,0.7f,0.7f]}', 'bowl_recovery_preserves_spoon_pose')
    send('scoreboard players set $ff_returned ff.test 0')
    send('execute as @e[type=minecraft:item,nbt={Item:{id:"minecraft:carrot"}}] store result score @s ff.test run data get entity @s Item.count')
    send('execute as @e[type=minecraft:item,nbt={Item:{id:"minecraft:carrot"}}] run scoreboard players operation $ff_returned ff.test += @s ff.test')
    check('score $ff_returned ff.test matches 12', 'legacy_bowl_recovery_returns_exact_reserved_quantity')
    send('kill @e[type=minecraft:item]')
    send(f'loot replace entity {helper} contents loot cnk:zzz_secret/pan')
    absent(f'data entity {helper} item.components."minecraft:custom_data".{NS}.explosive_pan', 'ordinary_pan_loot_cannot_launder_explosive_challenge')
    send('setblock 10 66 10 minecraft:barrel')
    send('item replace block 10 66 10 container.0 with minecraft:tnt 1')
    send('data modify storage cnk:temp cooking_pot.Items set from block 10 66 10 Items')
    send(f'execute as {helper} at @s run function cnk:recipes/cooking_pot/pan')
    check('entity @e[type=minecraft:item,nbt={Item:{components:{"minecraft:custom_data":{farmstead_feast:{explosive_pan:1b}}}}}]', 'original_explosive_stove_recipe_marks_only_its_pan_output')
    absent('items block 10 66 10 container.* minecraft:tnt', 'explosive_pan_source_route_consumes_tnt')
    return checks, commands
