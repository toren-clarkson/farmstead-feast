"""FD's budding/fruiting/rope tomato, using the canonical CNK seed and crop hooks."""
from catalog import CNK,FD,NS,read_json
from source_assets import model
from wild_plants import convert_loot

def tomatoes(addon):
    variants={name:read_json(FD/f'src/generated/resources/assets/farmersdelight/blockstates/{name}.json')['variants'] for name in ['budding_tomatoes','tomatoes','tomatoes_on_rope']}
    for hanging in [False,True]:
        entries=[]
        for age in range(8):
            crop='tomatoes_on_rope' if hanging else 'budding_tomatoes' if age<4 else 'tomatoes'
            key=f'age={max(age-4,0) if hanging else age if age<4 else age-4}'+(',ropelogged=false' if crop=='tomatoes' else '')
            source=variants[crop][key]['model'];model(addon,source)
            wrapper=f'tomato_{"rope" if hanging else "root"}_stage{age}'
            addon.json(f'assets/{NS}/models/block/{wrapper}.json',{'parent':source.replace('farmersdelight:',NS+':'),'display':{'ground':{'rotation':[0,0,0],'translation':[0,8,0],'scale':[1,1,1]}}},asset=True)
            entries.append({'threshold':age,'model':{'type':'minecraft:model','model':f'{NS}:block/{wrapper}'}})
        path=f'assets/{NS}/items/tomato_rope_crop.json' if hanging else 'assets/cnk/items/tomato_crop.json'
        addon.json(path,{'model':{'type':'minecraft:range_dispatch','property':'minecraft:custom_model_data','index':0,'fallback':entries[0]['model'],'entries':entries}},asset=True)
    def override(name,lines):
        target=addon.dp/f'data/cnk/function/{name}.mcfunction';target.parent.mkdir(parents=True,exist_ok=True);target.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    original=(CNK/'cnk/data/cnk/function/crops/tomato/tick.mcfunction').read_text(encoding='utf-8')
    original=original.replace('function cnk:crops/tick/wheat/check',f'function {NS}:tomato/check')
    override('crops/tomato/tick',original.splitlines()+[f'execute if entity @s[tag={NS}.tomato_on_rope] run item modify entity @s contents {{"type":"minecraft:set_components","components":{{"minecraft:item_model":"{NS}:tomato_rope_crop"}}}}'])
    addon.function('tomato/check',[
        'execute unless block ~ ~ ~ minecraft:wheat run return 0',
        f'execute unless block ~ ~1 ~ minecraft:air unless function {NS}:tomato/above_allowed run return 0',
        'execute unless score $ff_tomato_native cnk.dummy matches 1 unless block ~ ~ ~ minecraft:wheat[age=0] run function cnk:crops/tick/wheat/grow',
        'return 1'])
    addon.function('tomato/above_allowed',[
        f'execute positioned ~ ~1 ~ if entity @e[type=minecraft:item_display,tag={NS}.rope_backing,distance=..0.6] run return 1',
        f'execute positioned ~ ~1 ~ if entity @e[type=minecraft:item_display,tag={NS}.tomato_on_rope,distance=..0.6] run return 1','return 0'])
    original=(CNK/'cnk/data/cnk/function/seeds/tomato/place.mcfunction').read_text(encoding='utf-8');line='execute unless block ~ ~1 ~ #cnk:air run return fail'
    if original.count(line)!=1:raise ValueError('Canonical tomato seed placement changed')
    override('seeds/tomato/place',original.replace(line,'').splitlines())
    original=(CNK/'cnk/data/cnk/function/bone_meal_crop/switch.mcfunction').read_text(encoding='utf-8')
    # Keep addon hooks already appended by the cabbage/onion integration.
    target=addon.dp/'data/cnk/function/bone_meal_crop/switch.mcfunction'
    if target.exists():original=target.read_text(encoding='utf-8')
    addon.json(f'data/{NS}/predicate/tomato_sneaking.json',{'type':'minecraft:entity_properties','entity':'this','predicate':{'flags':{'is_sneaking':True}}})
    override('bone_meal_crop/switch',[
        f'execute if entity @s[tag=cnk.tomato_crop] if score @s cnk.age matches 7.. unless entity @p[tag=cnk.bonemeal_crop,distance=..20,predicate={NS}:tomato_sneaking] run return run function cnk:bone_meal_crop/interact',
        f'execute if entity @s[tag=cnk.tomato_crop] run return run function {NS}:tomato/bonemeal']+original.splitlines())
    hanging=f'@n[type=minecraft:item_display,tag={NS}.tomato_on_rope,distance=..0.6]'
    rope=f'@e[type=minecraft:item_display,tag={NS}.rope_backing,distance=..0.6]'
    addon.function('tomato/can_bonemeal',[
        'execute if score @s cnk.age matches ..6 run return 1',
        f'execute positioned ~ ~1 ~ if entity {rope} run return 1',
        f'execute positioned ~ ~1 ~ as {hanging} if score @s cnk.age matches ..6 run return 1',
        f'execute positioned ~ ~1 ~ if entity {hanging} positioned ~ ~1 ~ if entity {rope} run return 1',
        f'execute positioned ~ ~1 ~ if entity {hanging} positioned ~ ~1 ~ as {hanging} if score @s cnk.age matches ..6 run return 1','return 0'])
    addon.function('tomato/bonemeal',[
        f'execute unless function {NS}:tomato/can_bonemeal run return run scoreboard players set $bonemeal_crop_check cnk.dummy 0',
        f'function {NS}:tomato/bonemeal_worker',
        'playsound minecraft:item.bone_meal.use block @a ~ ~ ~ 1 1',
        'execute as @p[tag=cnk.bonemeal_crop,distance=..20] run function cnk:bone_meal_crop/on_player',
        'function cnk:bone_meal_crop/particle/main','return 1'])
    addon.function('tomato/bonemeal_worker',[
        f'execute if score @s cnk.age matches ..3 run return run function {NS}:tomato/bonemeal_seedling',
        'execute store result score $ff_tomato_age cnk.dummy run random value 1..2',
        'scoreboard players operation $ff_tomato_age cnk.dummy += @s cnk.age',
        f'execute if score $ff_tomato_age cnk.dummy matches ..7 run return run function {NS}:tomato/bonemeal_fruit',
        f'execute positioned ~ ~1 ~ if entity {rope} run return run tag @s add {NS}.tomato_climb',
        f'execute positioned ~ ~1 ~ as {hanging} at @s run return run function {NS}:tomato/bonemeal_worker','return 0'])
    addon.function('tomato/bonemeal_seedling',[
        'execute store result score $ff_tomato_age cnk.dummy run random value 1..4',
        'scoreboard players operation @s cnk.age += $ff_tomato_age cnk.dummy',
        'execute if score @s cnk.age matches 8.. run scoreboard players set @s cnk.age 7',
        'function cnk:crops/tomato/tick','return 1'])
    addon.function('tomato/bonemeal_fruit',[
        'scoreboard players operation @s cnk.age = $ff_tomato_age cnk.dummy',
        f'execute if predicate {{type:"minecraft:random_chance",chance:0.3}} run tag @s add {NS}.tomato_climb',
        'function cnk:crops/tomato/tick','return 1'])
    mature={'condition':'minecraft:entity_scores','entity':'this','scores':{'cnk.age':7}}
    def entry(table,count=None):
        value={'type':'minecraft:loot_table','value':'cnk:'+table}
        if count is not None:value['modifier']=[{'type':'minecraft:set_count','count':count}]
        return value
    fruit={'rolls':1,'conditions':[mature],'entries':[entry('food/tomato',{'type':'minecraft:uniform','min':1,'max':2})]}
    rotten={'rolls':1,'conditions':[mature,{'condition':'minecraft:random_chance','chance':.05}],'entries':[entry('food/rotten_tomato')]}
    addon.json(f'data/{NS}/loot_table/tomato/harvest.json',convert_loot({'pools':[fruit,rotten]},{}))
    seed={'rolls':1,'conditions':[{'condition':'minecraft:inverted','term':{'condition':'minecraft:entity_properties','entity':'this','predicate':{'nbt':f'{{Tags:["{NS}.tomato_on_rope"]}}'}}}],'entries':[entry('seeds/tomato_seeds')]}
    bonus={'rolls':1,'conditions':[mature],'entries':[entry('food/tomato',{'type':'minecraft:uniform','min':0,'max':{'type':'minecraft:score','target':{'type':'minecraft:fixed','name':'$ff_crop_fortune'},'score':'cnk.dummy','fallback':0}})]}
    addon.json(f'data/{NS}/loot_table/tomato/break.json',convert_loot({'functions':[{'function':'minecraft:explosion_decay'}],'pools':[fruit,bonus,seed,rotten]},{}))
    # Preserve the existing callback/harvester context; only FD tomato state and loot change.
    override('crops/tomato/interact',[f'loot spawn ~ ~0.5 ~ loot {NS}:tomato/harvest','scoreboard players set @s cnk.age 4','function cnk:crops/tomato/tick',
        f'execute if entity @s[tag={NS}.tomato_on_rope] as @p[tag=cnk.interact_crop,distance=..20] run advancement grant @s only {NS}:main/harvest_ropelogged_tomato',
        f'execute if entity @s[tag={NS}.tomato_on_rope] as @p[tag=cnk.bonemeal_crop,distance=..20] run advancement grant @s only {NS}:main/harvest_ropelogged_tomato'])
    original=(CNK/'cnk/data/cnk/function/crops/tomato/break.mcfunction').read_text(encoding='utf-8')
    original=original.replace('loot spawn ~ ~0.5 ~ loot cnk:drops/crop/tomato/break',f'function {NS}:crops/fortune/prepare\nloot spawn ~ ~0.5 ~ loot {NS}:tomato/break\nscoreboard players set $ff_crop_fortune cnk.dummy 0')
    override('crops/tomato/break',original.splitlines())
    addon.function('tomato/replace_segment',[f'function {NS}:crops/fortune/prepare',f'loot spawn ~ ~0.5 ~ loot {NS}:tomato/break','scoreboard players set $ff_crop_fortune cnk.dummy 0','scoreboard players set @s cnk.age 4','function cnk:crops/tomato/tick'])
    override('crops/tomato/replace',[f'execute if entity @s[tag={NS}.tomato_on_rope] run return run function {NS}:tomato/replace_segment','function cnk:crops/tomato/break','function cnk:seeds/tomato/place'])
    addon.changes.append({'path':'assets/cnk/items/tomato_crop.json','kind':'canonical_fd_tomato_upgrade','source':'FD BuddingTomatoBlock/BuddingBushBlock/TomatoBlock/HangingTomatoBlock and their original blockstates/model/texture assets; canonical CNK tomato seed/crop score, harvest, scythe and bonemeal interfaces.','detail':'Upgrade the existing tomato plant to original FD budding/fruiting artwork and growth/harvest semantics, keeping the same tomatoes/seeds and existing 0..7 progress. Ground wrappers translate original block geometry by8pixels; existing crop pixels are replaced by exact FD source pixels, not newly painted artwork. Rope-grown segments retain canonical crop interfaces and stored original rope. Source ripe harvest1..2 tomatoes and5%rotten, one root seed and uniform Fortune break bonus; no seed from hanging segments. CNK scythe convenience remains available.'})
    return {'stages':8,'canonical_crop':'cnk:tomato_crop','canonical_food':'cnk:tomato','canonical_seed':'cnk:tomato_seeds','source_hanging_height':3}
