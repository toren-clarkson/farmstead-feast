"""Native crafting, fuel, cooking progress, results and recipe XP bookkeeping."""
from catalog import NS,ROOT,read_json


def install_native_food_tests(test_data):
    checks,setup=[],['fill 0 64 7 11 64 13 minecraft:stone']
    early,mid,late=[],[],[]
    def check(lines,condition,label):
        checks.append(label);lines.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    setup += ['summon minecraft:armor_stand 13 65 9 {Tags:["ff.legacy_egg_test"]}',
        f'item replace entity @e[tag=ff.legacy_egg_test,limit=1] weapon.mainhand with minecraft:poisonous_potato[minecraft:custom_name="Lunch",minecraft:item_model="farmstead_feast:fried_egg",minecraft:custom_data={{{NS}:{{id:"fried_egg"}}}}] 2',
        f'item modify entity @e[tag=ff.legacy_egg_test,limit=1] weapon.mainhand {NS}:legacy_egg']
    check(early,'items entity @e[tag=ff.legacy_egg_test,limit=1] weapon.mainhand minecraft:baked_potato[minecraft:item_model="cnk:fried_egg",minecraft:custom_name="Lunch"]','legacy_egg_migration_keeps_custom_name_and_canonical_carrier')
    check(early,'items entity @e[tag=ff.legacy_egg_test,limit=1] weapon.mainhand *[minecraft:custom_data~{cnk:{ingredient:{type:"fried_egg"}}}]','legacy_egg_migration_uses_canonical_ingredient')
    for index,row in enumerate(read_json(ROOT/'reports/food-integrations.json')['native_food']['implemented']):
        name=row['source_recipe'].split(':')[1]
        if 'station' in row:continue
        recipe=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/native/{name}.json')
        x=index*3
        setup += [f'setblock {x} 66 11 minecraft:air',f'setblock {x} 65 11 minecraft:air',f'setblock {x} 65 11 minecraft:crafter']
        setup += [f'setblock {x} 65 10 minecraft:air',f'setblock {x} 65 10 minecraft:barrel']
        for slot,value in enumerate(recipe['ingredients']):
            item=value if isinstance(value,str) else value[0]
            setup.append(f'item replace block {x} 65 11 container.{slot} with {item} 1')
        setup.append(f'setblock {x} 66 11 minecraft:redstone_block')
        result=recipe['result'];model=result['components']['minecraft:item_model']
        check(early,f'data block {x} 65 10 Items[{{count:{result["count"]},components:{{"minecraft:item_model":"{model}"}}}}]', 'native_'+name+'_crafts_source_yield')
        if name=='honey_cookie':
            early += ['scoreboard players set $honey_remainder ff.test 0',
                f'execute if items block {x} 65 11 container.* minecraft:glass_bottle run scoreboard players set $honey_remainder ff.test 1',
                f'execute if items block {x} 65 10 container.* minecraft:glass_bottle run scoreboard players set $honey_remainder ff.test 1',
                f'execute if entity @e[type=minecraft:item,x={x-2},y=64,z=8,dx=4,dy=3,dz=5,nbt={{Item:{{id:"minecraft:glass_bottle"}}}}] run scoreboard players set $honey_remainder ff.test 1']
            check(early,'score $honey_remainder ff.test matches 1','native_honey_cookie_returns_bottle')
    for x,station,total in [(0,'furnace',200),(3,'smoker',100)]:
        setup += [f'setblock {x} 65 9 minecraft:air',f'setblock {x} 65 9 minecraft:{station}',
            f'item replace block {x} 65 9 container.0 with minecraft:egg 2',
            f'item replace block {x} 65 9 container.1 with minecraft:coal 1']
        check(early,f'data block {x} 65 9 {{cooking_total_time:{total}}}','native_'+station+'_source_duration')
        check(early,f'block {x} 65 9 minecraft:{station}[lit=true]','native_'+station+'_consumes_fuel_and_lights')
        check(early,f'data block {x} 65 9 Items[{{Slot:0b,count:2}}]','native_'+station+'_no_early_consumption')
        if station=='furnace':
            check(mid,f'data block {x} 65 9 Items[{{Slot:0b,count:2}}]','native_furnace_does_not_use_smoker_duration')
        else:
            check(mid,f'data block {x} 65 9 Items[{{Slot:2b,count:1}}].components{{"minecraft:item_model":"cnk:fried_egg"}}','native_smoker_first_output_at_source_duration')
        check(late,f'data block {x} 65 9 Items[{{Slot:2b,count:{1 if station=="furnace" else 2}}}].components{{"minecraft:item_model":"cnk:fried_egg"}}','native_'+station+'_canonical_output')
        recipe='smelt' if station=='furnace' else 'smoke'
        check(late,f'data block {x} 65 9 RecipesUsed{{"cnk:fried_egg/{recipe}":{1 if station=="furnace" else 2}}}','native_'+station+'_tracks_recipe_for_source_xp')
    setup += ['setblock 6 65 9 minecraft:air','setblock 6 65 9 minecraft:campfire[lit=true]',
        'data merge block 6 65 9 {Items:[{Slot:0b,id:"minecraft:egg",count:1}],CookingTimes:[I;0,0,0,0],CookingTotalTimes:[I;600,0,0,0]}',
        'setblock 9 65 9 minecraft:air','setblock 9 65 9 minecraft:campfire[lit=false]',
        'data merge block 9 65 9 {Items:[{Slot:0b,id:"minecraft:egg",count:1}],CookingTimes:[I;0,0,0,0],CookingTotalTimes:[I;600,0,0,0]}']
    check(late,'data block 6 65 9 Items[{Slot:0b,id:"minecraft:egg"}]','native_campfire_retains_food_before_600_ticks')
    final=[]
    check(final,'entity @e[type=minecraft:item,x=4,y=64,z=7,dx=4,dy=4,dz=4,nbt={Item:{components:{"minecraft:item_model":"cnk:fried_egg"}}}]','native_campfire_completes_with_canonical_egg')
    check(final,'data block 6 65 9 {Items:[]}','native_campfire_consumes_egg_once')
    check(final,'data block 9 65 9 Items[{Slot:0b,id:"minecraft:egg"}]','native_unlit_campfire_does_not_cook')
    final.append('say FF_TEST_COMPLETE')
    for name,delay,lines in [('early',20,early),('mid',110,mid),('late',210,late),('final',620,final)]:
        p=test_data/f'function/native_food/{name}.mcfunction';p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text('\n'.join(lines)+'\n')
        setup.append(f'schedule function farmstead_feast_test:native_food/{name} {delay}t replace')
    return checks,setup
