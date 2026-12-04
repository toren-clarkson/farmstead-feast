"""Native slot/enchantment and binomial checks, using the built crop loot."""

from copy import deepcopy
import zipfile

from catalog import NS, read_json, write_json


def install_fortune_test_loot(test_data, archive_path):
    # Force only the random probability to its endpoints in private test tables.
    # All production pools, context predicates, score providers and modifiers
    # remain the built payload's. This tests exact counts without flaky sampling.
    import json
    with zipfile.ZipFile(archive_path) as archive:
        for crop in ['onion', 'cabbage']:
            production = json.loads(archive.read(f'data/{NS}/loot_table/crops/{crop}.json'))
            for endpoint, probability in [('min', 0.0), ('max', 1.0)]:
                table = deepcopy(production)
                table['pools'][1]['entries'][0]['modifier'][0]['count']['p'] = probability
                write_json(test_data / f'loot_table/fortune/{crop}_{endpoint}.json', table)
    path = test_data / 'function/fortune/count.mcfunction'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('execute store result score $ff_crop_unit ff.test run data get entity @s Item.count\nscoreboard players operation $ff_crop_total ff.test += $ff_crop_unit ff.test\n', encoding='utf-8')


def fortune_commands():
    checks, commands = [], []
    send = commands.append
    actor = '@e[type=minecraft:armor_stand,tag=ff.fortune_actor,limit=1]'
    crop = '@e[type=minecraft:item_display,tag=ff.fortune_crop,limit=1]'
    def check(condition, label):
        checks.append(label)
        send(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    def absent(condition, label):
        checks.append(label)
        send(f'execute if {condition} run say FF_TEST_FAIL {label}')
    def equip(hand, loot, level):
        send(f'loot replace entity {actor} weapon.{hand} loot {loot}')
        if level:
            send(f'item modify entity {actor} weapon.{hand} {{type:"minecraft:set_components",components:{{"minecraft:enchantments":{{"minecraft:fortune":{level}}}}}}}')
    def read(method):
        send(f'execute as {actor} run function {NS}:crops/fortune/{method}')
    def count(item):
        send('scoreboard players set $ff_crop_total ff.test 0')
        send(f'execute as @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:custom_data":{{{NS}:{{id:"{item}"}}}}}}}}}}] run function farmstead_feast_test:fortune/count')
    send('summon minecraft:armor_stand 12.5 66 13.5 {Tags:["ff.fortune_actor"],NoGravity:1b,Invisible:1b}')
    send('summon minecraft:item_display 12.5 65 13.5 {Tags:["ff.fortune_crop"]}')
    send(f'scoreboard players set {crop} cnk.age 7')
    send(f'scoreboard players set {crop} cnk.max_age 7')
    for level in [0,1,3]:
        equip('mainhand', 'cnk:tools/iron_knife', level)
        read('from_main')
        check(f'score $ff_crop_fortune cnk.dummy matches {level}', f'crop_reads_actual_held_fortune_{level}')
        check(f'score $ff_crop_trials cnk.dummy matches {3+level}', f'crop_adds_source_binomial_trials_{level}')
        for kind, item in [('onion','onion'), ('cabbage','cabbage_seeds')]:
            for endpoint in ['min','max']:
                send('kill @e[type=minecraft:item]')
                send(f'execute as {crop} at @s run loot spawn ~ ~ ~ loot farmstead_feast_test:fortune/{kind}_{endpoint}')
                count(item)
                expected = (2 if kind == 'onion' else 1) + (level+3 if endpoint == 'max' else 0)
                check(f'score $ff_crop_total ff.test matches {expected}', f'{kind}_fortune_{level}_native_{endpoint}_count')
                if kind == 'cabbage':
                    count('cabbage')
                    check('score $ff_crop_total ff.test matches 1', f'cabbage_head_stays_one_fortune_{level}_{endpoint}')
    # A scythe in the offhand follows CNK's actual scythe priority. Left-click
    # break callbacks still use the main-hand item, even beside an offhand scythe.
    equip('mainhand', 'cnk:tools/iron_scythe', 1)
    equip('offhand', 'cnk:tools/iron_scythe', 3)
    read('from_scythe')
    check('score $ff_crop_fortune cnk.dummy matches 1', 'two_scythes_use_mainhand_priority')
    send(f'item replace entity {actor} weapon.mainhand with minecraft:air')
    read('from_scythe')
    check('score $ff_crop_fortune cnk.dummy matches 3', 'offhand_scythe_provides_crop_fortune')
    equip('mainhand', 'cnk:tools/iron_knife', 1)
    read('from_main')
    check('score $ff_crop_fortune cnk.dummy matches 1', 'left_click_break_uses_mainhand_beside_offhand_scythe')
    read('from_interaction')
    check('score $ff_crop_fortune cnk.dummy matches 3', 'right_click_bulk_harvest_uses_offhand_scythe')
    send(f'scoreboard players set {crop} cnk.age 0')
    for kind, item in [('onion','onion'), ('cabbage','cabbage_seeds')]:
        send('kill @e[type=minecraft:item]')
        send(f'execute as {crop} at @s run loot spawn ~ ~ ~ loot farmstead_feast_test:fortune/{kind}_max')
        count(item)
        check('score $ff_crop_total ff.test matches 1', kind + '_immature_drop_does_not_gain_fortune')
    count('cabbage')
    check('score $ff_crop_total ff.test matches 0', 'immature_cabbage_does_not_drop_a_head')
    send(f'item replace entity {actor} weapon.mainhand with minecraft:air')
    read('from_main')
    check('score $ff_crop_fortune cnk.dummy matches 0', 'empty_hand_cannot_reuse_cached_enchantment')
    check('score $ff_crop_trials cnk.dummy matches 3', 'empty_hand_restores_base_trial_count')
    send('scoreboard players set $ff_crop_trials cnk.dummy 6')
    send('scoreboard players set $ff_crop_fortune cnk.dummy 3')
    send(f'execute as {crop} at @s run function {NS}:crops/fortune/prepare')
    check('score $ff_crop_fortune cnk.dummy matches 0', 'passive_cleanup_cannot_reuse_other_players_fortune')
    check('score $ff_crop_trials cnk.dummy matches 3', 'no_active_harvester_resets_binomial_provider')
    # Verify the unmodified random production tables also obey their true ranges.
    equip('mainhand', 'cnk:tools/iron_knife', 3)
    read('from_main')
    send(f'scoreboard players set {crop} cnk.age 7')
    for kind, item, low, high in [('onion','onion',2,8), ('cabbage','cabbage_seeds',1,7)]:
        send('kill @e[type=minecraft:item]')
        send(f'execute as {crop} at @s run loot spawn ~ ~ ~ loot {NS}:crops/{kind}')
        count(item)
        check(f'score $ff_crop_total ff.test matches {low}..{high}', kind + '_production_loot_has_source_fortune_range')
    # The actual break callback resets its shared provider before returning.
    send(f'execute as {crop} at @s run function {NS}:crops/onion/break')
    check('score $ff_crop_trials cnk.dummy matches 3', 'crop_break_restores_trial_provider_after_drops')
    return checks, commands
