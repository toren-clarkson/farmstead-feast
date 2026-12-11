"""Repair CNK basin callbacks and Spirited wine serialization without replacing brewing."""
from catalog import CNK,NS,read_json,write_json

def brewery(addon):
    root=CNK/'cnk/data/cnk/function'
    callbacks={}
    summon=addon.dp/'data/cnk/function/booze/summon.mcfunction';summon.parent.mkdir(parents=True,exist_ok=True)
    summon.write_text((root/'booze/summon.mcfunction').read_text(encoding='utf-8').replace('summon minecraft:villager','return run summon minecraft:villager',1),encoding='utf-8')
    import re
    for p in (root/'recipes/distiller').rglob('*.mcfunction'):
        for name in re.findall(r'distiller.callback set value "cnk:([^"]+)"',p.read_text(encoding='utf-8')):
            path=root/(name+'.mcfunction')
            if not path.exists():path=path.with_name('main.mcfunction')
            code=path.read_text(encoding='utf-8')
            if name=='drinks/booze_wine/main':
                code='scoreboard players set $ff_booze_delivery cnk.dummy 0\n'+code.replace('function cnk:booze/summon','execute store result score $ff_booze_delivery cnk.dummy run function cnk:booze/summon')+f'\nexecute if score $ff_booze_delivery cnk.dummy matches 1.. run advancement grant @s only {NS}:main/culinary_extravaganza cnk:booze_wine\nreturn run scoreboard players get $ff_booze_delivery cnk.dummy\n'
            else:
                if not code.lstrip().startswith('$loot '):raise ValueError('Unsupported brewing callback '+name)
                code=code.replace('$loot ','$return run loot ',1)
            target=addon.dp/'data/cnk/function'/(name+'.mcfunction');target.parent.mkdir(parents=True,exist_ok=True);target.write_text(code,encoding='utf-8');callbacks[name]='cnk:food/'+name.split('/')[1]
    legacy=addon.dp/'data/cnk/function/drinks/ginger_beer/give.mcfunction'
    legacy.parent.mkdir(parents=True,exist_ok=True)
    legacy.write_text('return run function cnk:drinks/ginger_beer/main with storage cnk:temp basin\n',encoding='utf-8')
    main=(root/'basin/empty/main.mcfunction').read_text(encoding='utf-8')
    consume=main[:main.index('# store inventory state')].strip()
    remainder=main[main.index('# store inventory state'):]
    remainder=remainder.replace('# callback','# callback\nscoreboard players set $ff_basin_delivery cnk.dummy 0')
    remainder=remainder.replace('function cnk:basin/empty/macro with entity @s item.components."minecraft:custom_data".cnk.basin', 'execute store result score $ff_basin_delivery cnk.dummy run function cnk:basin/empty/macro with entity @s item.components."minecraft:custom_data".cnk.basin\nexecute unless score $ff_basin_delivery cnk.dummy matches 1.. run return fail\n'+consume)
    target=addon.dp/'data/cnk/function/basin/empty/main.mcfunction';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(remainder,encoding='utf-8')
    macro=(root/'basin/empty/macro.mcfunction').read_text(encoding='utf-8').replace('$execute ','$return run execute ',1)
    (target.parent/'macro.mcfunction').write_text(macro,encoding='utf-8')
    path=addon.dp/'data/cnk/function/wine_rack/interact/sprite/stamp.mcfunction';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text((root/'wine_rack/interact/sprite/stamp.mcfunction').read_text(encoding='utf-8').replace('color:9447257','color:"#'+format(9447257,'06x')+'"'),encoding='utf-8')
    path=path.with_name('age.mcfunction');code=(root/'wine_rack/interact/sprite/age.mcfunction').read_text(encoding='utf-8')
    code=code.replace('function cnk:wine_rack/interact/sprite/visual',f'function {NS}:brewery/refresh_date\nfunction cnk:wine_rack/interact/sprite/visual');path.write_text(code,encoding='utf-8')
    addon.function('brewery/refresh_date',[
        'execute store result score @s cnk.wine_time run data get storage cnk:temp wine_rack.current_item.components."minecraft:custom_data".cnk.wine.time',
        'function cnk:time/delta',
        'data modify storage cnk:temp time.day set compute default integer cnk:time/get_day',
        'data modify storage cnk:temp time.year set compute default integer cnk:time/get_year',
        'summon minecraft:item_display ~ ~ ~ {Tags:["farmstead_feast.wine_lore_temp"],view_range:0}',
        'data modify entity @n[type=minecraft:item_display,tag=farmstead_feast.wine_lore_temp] item set from storage cnk:temp wine_rack.current_item',
        'item modify entity @n[type=minecraft:item_display,tag=farmstead_feast.wine_lore_temp] contents farmstead_feast:brewery/age_lore',
        'data modify storage cnk:temp wine_rack.current_item set from entity @n[type=minecraft:item_display,tag=farmstead_feast.wine_lore_temp] item',
        'kill @n[type=minecraft:item_display,tag=farmstead_feast.wine_lore_temp]'])
    base=read_json(root.parent/'item_modifier/wine_age/set_lore.json')
    base['lore'][0]={'translate':'item.cnk.calendar.delta.format.base','with':[{'translate':'item.cnk.calendar.delta.format.both_plural','with':[{'storage':'cnk:temp','nbt':'time.year','plain':True},{'storage':'cnk:temp','nbt':'time.day','plain':True}]}],'color':'blue','italic':False}
    addon.json(f'data/{NS}/item_modifier/brewery/age_lore.json',base)
    for filename in ['en_us.json','en_gb.json']:
        path=addon.rp/f'assets/{NS}/lang/{filename}';lang=read_json(path) if path.exists() else {}
        source=CNK/f'cnk/assets/cnk/lang/{filename}'
        if source.exists():
            value=read_json(source).get('item.cnk.calendar.delta.format.day_plural')
            if value:lang['item.cnk.calendar.delta.format.day_plural']=value.replace('%1$s days','%2$s days')
        write_json(path,lang)
    addon.changes.append({'path':'tools/brewery.py','kind':'cnk_brewery_and_spirited_repairs','source':'CNK distiller callback declarations, existing Ginger Beer main function, basin extraction, wine timestamp and calendar/date lore.','detail':'Supply the missing Ginger Beer give callback; verify delivery before consuming basin liquid/bottle for every brewing output. Return explicit delivered counts. Encode Spirited color as the equivalent hex string and show positive elapsed-age lore after timestamp backdating; preserve all wine components and native ageing effects. Correct English calendar day placeholder without new prose.'})
    return {'callbacks':callbacks,'atomic_collection':True,'spirited_color':'#'+format(9447257,'06x'),'lore':'elapsed_age_after_spirit_backdating'}
