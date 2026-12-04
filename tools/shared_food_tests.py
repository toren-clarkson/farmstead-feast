"""Shared dishes use source ingredients without broad CNK recipes claiming them."""
from catalog import NS,ROOT,read_json


def shared_food_commands():
    checks,commands=[],[]
    pot='@e[type=minecraft:item_display,tag=ff.shared_pot,limit=1]'
    def check(condition,label):
        checks.append(label);commands.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    commands += ['setblock 15 65 15 minecraft:air','setblock 15 65 15 minecraft:hopper[facing=down]',
        'summon minecraft:item_display 15.5 65 15.5 {Tags:["ff.shared_pot","cnk.cooking_pot"]}']
    for row in read_json(ROOT/'reports/food-integrations.json')['shared_food']['implemented']:
        name=row['canonical_output'].split(':')[1]
        # Prefer distinct slots, then stack genuinely identical ingredients.
        values={}
        for group in row['accepted_ingredients']:
            item=sorted(group,key=lambda v:(0 if v.startswith('minecraft:') else 1,v))[0]
            values[item]=values.get(item,0)+1
        commands += ['kill @e[type=minecraft:item]','data merge block 15 65 15 {Items:[]}',
            f'scoreboard players set {pot} cnk.cook_cooldown 0',f'scoreboard players set {pot} cnk.cook_time {row["cooking_ticks"]//2-1}']
        for slot,(item,count) in enumerate(values.items()):
            ns,value=item.split(':')
            if ns=='minecraft':commands.append(f'item replace block 15 65 15 container.{slot} with {item} {count}')
            else:commands += [f'loot replace block 15 65 15 container.{slot} loot {ns}:food/{value}',f'item modify block 15 65 15 container.{slot} {{type:"minecraft:set_count",count:{count}}}']
        commands.append(f'execute as {pot} at @s run function cnk:cooking_pot/tick')
        check(f'entity @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:item_model":"cnk:{name}"}}}}}}]', 'shared_'+name+'_keeps_canonical_identity')
        check(f'entity @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:use_remainder":{{id:"{row["serving_container"]}"}}}}}}}}]', 'shared_'+name+'_returns_charged_container')
        check('block 15 65 15 minecraft:hopper', 'shared_'+name+'_retains_station')
        check('data block 15 65 15 {Items:[]}', 'shared_'+name+'_consumes_exact_source_units')
    # A repeated apple requirement cannot borrow a single apple twice.
    commands += ['kill @e[type=minecraft:item]','data merge block 15 65 15 {Items:[]}',
        'item replace block 15 65 15 container.0 with minecraft:apple 1',
        'item replace block 15 65 15 container.1 with minecraft:sugar 1',
        'item replace block 15 65 15 container.2 with minecraft:glass_bottle 1',
        f'scoreboard players set {pot} cnk.cook_cooldown 0',
        'data modify storage cnk:temp cooking_pot.Items set from block 15 65 15 Items',
        'scoreboard players set $cooking_pot_lock cnk.dummy 0',
        f'execute as {pot} at @s run function {NS}:shared_food/check']
    check('score $cooking_pot_lock cnk.dummy matches 0','shared_cider_rejects_insufficient_apples')
    check('data block 15 65 15 Items[{Slot:0b,count:1}]','shared_cider_shortage_preserves_input')
    commands += [f'kill {pot}','setblock 15 65 15 minecraft:air']
    return checks,commands
