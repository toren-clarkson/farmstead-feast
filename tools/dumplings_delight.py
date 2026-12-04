"""Dumplings Delight cooking content on existing FSF systems."""
from copy import deepcopy
import json,re,shutil,hashlib
from catalog import ROOT,CNK,FD,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients,ingredient_pattern
from food_content import add_discovery
from png_image import Raster,Image
SOURCE=ROOT/'full repos/Dumplings-Delight-1.20.1'
JAVA=SOURCE/'src/main/java/com/tyxcnjiu/main/dumplingsdelight'
ASSETS=SOURCE/'src/main/resources/assets/dumplings_delight'
DATA=SOURCE/'src/main/resources/data'
GENERATED=SOURCE/'src/main/resources'
PREFIX='dumplings_delight:'
ALIASES=inventory()['merges']
MERGES={'garlic':NS+':garlic','garlic_clove':NS+':garlic_clove','vinegar':NS+':vinegar_bottle'}
RENAMES={}
VEGETABLES={'chinese_cabbage','chinese_cabbage_leaf','greenonion','eggplant','garlic_chive','fennel'}
CROPS={'chinese_cabbage':('chinese_cabbage_seeds',7),'greenonion':('greenonion',7),'eggplant':('eggplant_seeds',7),'garlic_chive':('garlic_chive_seeds',7),'fennel':('fennel_seeds',7)}
BLOCKS={'chinese_cabbage':'chinese_cabbages'}
FEASTS={'dumpling_medley':True}
source_json=read_json

def registered():return re.findall(r'ITEMS.register\("([a-z_]+)"',(JAVA/'registry/ItemRegistry.java').read_text(encoding='utf-8'))
def names():return sorted(set(registered())-set(MERGES)-{n for n in registered() if n.endswith('_crate')})
def available_names():return names()
def target(v):return MERGES.get(v.split(':')[1],NS+':'+v.split(':')[1]) if v.startswith(PREFIX) else canonical(v,ALIASES)
def recipe_sources():return {PREFIX+p.relative_to(DATA/'dumplings_delight/recipes').as_posix().removesuffix('.json'):(p,read_json(p)) for p in sorted((DATA/'dumplings_delight/recipes').rglob('*.json'))}
def section(name):return 'feasts' if name=='dumpling_medley' else 'hearty' if name.endswith('_wonton') else 'light' if name.endswith('_dumpling') else 'staple'
class Resolver(Ingredients):
    def __init__(self):
        super().__init__(ALIASES)
        for namespace in ['forge','dumplings_delight']:
            for p in (DATA/namespace/'tags/items').rglob('*.json'):self.tags[namespace+':'+p.relative_to(DATA/namespace/'tags/items').as_posix().removesuffix('.json')]=p
    def tag(self,key,trail=()):
        common={'forge:grain/rice':'c:crops/rice','forge:crops/rice':'c:crops/rice','forge:crops/cabbage':'c:crops/cabbage','forge:vegetables/cabbage':'c:crops/cabbage','forge:crops/onion':'c:crops/onion','forge:vegetables/onion':'c:crops/onion','forge:crops/tomato':'c:crops/tomato','forge:vegetables/tomato':'c:crops/tomato','forge:tomatoes':'c:crops/tomato','forge:raw_pork':'c:foods/raw_pork','forge:raw_chicken':'c:foods/raw_chicken','forge:raw_mutton':'c:foods/raw_mutton','forge:raw_beef':'c:foods/raw_beef','forge:raw_fishes/cod':'c:foods/raw_cod','forge:raw_fishes/salmon':'c:foods/raw_salmon'}
        if key in common:return super().tag(common[key],trail)
        return {v for v in super().tag(key,trail) if v.split(':')[0] in ['minecraft','farmersdelight','dumplings_delight','farmstead_feast','cnk']}
    def resolve(self,value):return frozenset(target(v) for v in self.original(value))

def metadata():
    source=(JAVA/'item/FoodList.java').read_text(encoding='utf-8');foods={}
    effects={'REGENERATION':'regeneration','POISON':'poison','WATER_BREATHING':'water_breathing','JUMP':'jump_boost'}
    for key,body in re.findall(r'FoodProperties (\w+)\s*=\s*(.*?);',source,re.S):
        n=int(re.search(r'nutrition\((\d+)\)',body)[1]);sat=float(re.search(r'saturationMod\(([\d.]+)[fF]?\)',body)[1]);actions=[]
        for effect,ticks,amp,chance in re.findall(r'MobEffects\.(\w+),\s*([\d*]+),\s*(\d+)\),\s*([\d.]+)[fF]?',body):
            duration=1
            for factor in ticks.split('*'):duration*=int(factor)
            actions.append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effects[effect],'duration':duration,'amplifier':int(amp)}],'probability':float(chance)})
        foods[key]={'food':{'nutrition':n,'saturation':round(2*n*sat,6),'can_always_eat':'.alwaysEat()' in body},'consumable':{'consume_seconds':1.6,**({'on_consume_effects':actions} if actions else {})}}
    result={}
    for name,body in re.findall(r'ITEMS.register\("([a-z_]+)"\s*,(.*?);',(JAVA/'registry/ItemRegistry.java').read_text(encoding='utf-8'),re.S):
        food=re.search(r'FoodList\.(\w+)',body);row=deepcopy(foods[food[1]]) if food else {};row.update(consumer={},max_stack=16 if 'stacksTo(16)' in body else 1 if 'stacksTo(1)' in body else 64,remainder='minecraft:bowl' if 'craftRemainder(Items.BOWL)' in body else 'minecraft:glass_bottle' if 'craftRemainder(Items.GLASS_BOTTLE)' in body else None);result[name]=row
    return result

def model(addon,identifier):
    if identifier.startswith('farmersdelight:'):
        from source_assets import model as fd_model
        fd_model(addon,identifier);return identifier.replace('farmersdelight:',NS+':')
    if not identifier.startswith(PREFIX):return identifier
    relative=identifier.split(':')[1];assert '..' not in relative
    path=ASSETS/f'models/{relative}.json'
    if not path.exists():path=GENERATED/f'assets/dumplings_delight/models/{relative}.json'
    value=source_json(path)
    if 'parent' in value:value['parent']=model(addon,value['parent'])
    # Source lasagna pan seams reference an undefined sprite; reuse their pan-side texture.
    if relative.startswith('block/lasagna_pan_'):value['textures']['missing']='#4'
    for key,v in value.get('textures',{}).items():
        if v.startswith(PREFIX):
            texture=v.split(':')[1];directory,filename=texture.split('/',1);sprite=f'{directory}/dumplings/{filename}'
            destination=addon.rp/f'assets/{NS}/textures/{sprite}.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{texture}.png',destination);value['textures'][key]=NS+':'+sprite
        elif v.startswith('farmersdelight:'):
            from source_assets import copy_texture
            value['textures'][key]=copy_texture(addon,'farmersdelight:block/tray' if v=='farmersdelight:block/tray_top' else v)
    addon.json(f'assets/{NS}/models/dumplings/{relative}.json',value,asset=True);return NS+':dumplings/'+relative

def install(addon,book,report):
    from assembly import compile_mix
    from paper_recipes import unlock,item_definition
    from advancements import Predicates
    from camp_oven import register_page,prototype
    from recipe_compiler import compile_pot
    item_names=names();info=metadata();consumers={}
    languages={p.name:source_json(p) for p in (ASSETS/'lang').glob('*.json')}
    built={n:read_json(addon.rp/f'assets/{NS}/lang/{n}') if (addon.rp/f'assets/{NS}/lang/{n}').exists() else {} for n in languages}
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    for index,name in enumerate(item_names):
        row=info[name];carrier='minecraft:poisonous_potato'
        components={'minecraft:item_name':{'translate':f'item.{NS}.{RENAMES.get(name,name)}'},'minecraft:item_model':target(PREFIX+name),'minecraft:max_stack_size':row['max_stack'],'minecraft:custom_data':{NS:{'id':RENAMES.get(name,name)},'cnk':{'ingredient':{'type':NS+'.'+RENAMES.get(name,name)}},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if 'food' in row:components.update({'minecraft:food':row['food'],'minecraft:consumable':row['consumable']})
        if row.get('consumable',{}).get('on_consume_effects'):
            from barbeques_delight import effect_lore
            components['minecraft:lore']=effect_lore({'effects':row['consumable']['on_consume_effects']})
        if 'food' not in row:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
        if row['remainder']:
            remainder={'id':row['remainder'],'count':1} if row['remainder'].startswith('minecraft:') else item_definition(addon,row['remainder'])
            components['minecraft:use_remainder']=remainder
        if row['consumer']:consumers[target(PREFIX+name)]=row['consumer']
        if row['consumer'].get('nourishment_ticks'):
            seconds=row['consumer']['nourishment_ticks']//20;components['minecraft:lore']=[{'text':'','extra':[{'translate':f'effect.{NS}.nourishment'},{'text':f' ({seconds//60}:{seconds%60:02d})'}],'color':'blue','italic':False}]
        generic='vegetable' if name in VEGETABLES else None
        if generic:components['minecraft:custom_data']['cnk']['ingredient']['generic']=[generic]
        if name in FEASTS:
            carrier='minecraft:player_head';components.update({k:v for k,v in prototype()['components'].items() if k in ['minecraft:profile','minecraft:tooltip_display','!minecraft:equippable']});components['minecraft:custom_data'][NS]['feast']=name
        if name in {v[0] for v in CROPS.values()}:
            seed=read_json(CNK/'cnk/data/cnk/loot_table/seeds/lettuce_seeds.json')['pools'][0]['entries'][0]['modifier'][0]['components']
            components['minecraft:use_effects']=seed['minecraft:use_effects']
            if 'food' not in row:
                components.update({k:seed[k] for k in ['minecraft:consumable','minecraft:food']});components.pop('!minecraft:food',None)
            else:
                # CNK starts seed targeting through item use, including at full hunger.
                components['minecraft:food']['can_always_eat']=True
            components.pop('!minecraft:consumable',None);components['minecraft:custom_data']['cnk']['seed']=True
        addon.json(f'data/{NS}/loot_table/food/{RENAMES.get(name,name)}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        converted=model(addon,PREFIX+'item/'+name)
        addon.json(f'assets/{NS}/items/{RENAMES.get(name,name)}.json',{'model':{'type':'minecraft:model','model':converted}},asset=True)
        # Source block items use their actual inventory model; choose a texture only for the tiny book icon.
        path=ASSETS/f'textures/item/{name}.png'
        if not path.exists():
            textures=source_json(ASSETS/f'models/item/{name}.json').get('textures',{})
            path=ASSETS/f'textures/{next(iter(textures.values())).split(":")[1]}.png' if textures else next((ASSETS/'textures/block').glob(name+'*.png'))
        image=Raster.open(path);Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{RENAMES.get(name,name)}.png')
        char=chr(0xee00+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{RENAMES.get(name,name)}.png','height':16,'ascent':15,'chars':[char]})
        for filename,lang in languages.items():
            label=lang.get('item.dumplings_delight.'+name,lang.get('block.dumplings_delight.'+name))
            if label:built[filename][f'item.{NS}.{RENAMES.get(name,name)}']=label
        for crop in CROPS:
            label=languages['en_us.json'].get('block.dumplings_delight.'+BLOCKS.get(crop,crop),languages['en_us.json'].get('item.dumplings_delight.'+crop))
            if label:built['en_us.json'][f'block.{NS}.{crop}s']=label
        built['en_us.json'][f'book.item.{NS}.{RENAMES.get(name,name)}']=char;add_discovery(addon,target(PREFIX+name),carrier=carrier)
    for n,lang in built.items():write_json(addon.rp/f'assets/{NS}/lang/{n}',lang)
    write_json(font_path,font);book.added_icons.update(built['en_us.json']);book.food_filter.food.update(target(PREFIX+n) for n in item_names)
    resolver=Resolver();mapper=Predicates(ALIASES,set(report['food_definitions'])|set(available_names()));recipes=[];excluded=[]
    valid=set(item_names)|set(MERGES)
    def supported(value):
        if isinstance(value,str):return not ':' in value or value.split(':')[0] in ['minecraft','farmersdelight','dumplings_delight'] and (not value.startswith(PREFIX) or value.split(':')[1] in valid)
        if isinstance(value,list):return all(supported(v) for v in value)
        if isinstance(value,dict):return (not 'tag' in value or value['tag'].split(':')[0] in ['forge','minecraft','farmersdelight','dumplings_delight']) and all(supported(v) for k,v in value.items() if k!='tag')
        return True
    for identifier,(path,source) in recipe_sources().items():
        kind=source['type'];result=source.get('output',source.get('result'));first=result[0] if isinstance(result,list) else result
        original=first if isinstance(first,str) else first.get('item') if first else None
        if identifier in {PREFIX+'vinegar',PREFIX+'garlic_clove'} or source.get('conditions') or not original or not supported(original) or not supported({k:v for k,v in source.items() if k not in ['type','tool']}) or original=='minecraft:slime_block':
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'canonical_existing_route' if identifier in {PREFIX+'vinegar',PREFIX+'garlic_clove'} else 'optional_decoration_compat_or_unregistered'});continue
        raw=source.get('ingredients')
        if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
        if any(v.startswith(PREFIX) and v.split(':')[1] not in valid for value in raw for v in resolver.original(value)):
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'optional_non_cooking_ingredient'});continue
        groups=[resolver.resolve(v) for v in raw];assert all(groups),identifier
        output=target(original);count=first.get('count',1) if isinstance(first,dict) else source.get('count',1);rid='dumplings_delight/'+identifier.split(':')[1];category=section(original.split(':')[1])
        row={'source_recipe':identifier,'source_file':path.relative_to(SOURCE).as_posix(),'canonical_output':output,'ingredient_groups':[sorted(v) for v in groups],'quantity':count,'book_recipe':rid,'provenance':'source_after_canonical_mapping'}
        if kind=='farmersdelight:cooking':
            container=source.get('container',{}).get('item');container=target(container) if container else None
            row.update(station='camp_oven',cooking_ticks=source['cookingtime'],experience=source.get('experience',0),serving_container=container,distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy());register_page(addon,book,rid,output,groups,container,count,category)
            compile_pot(addon,rid,groups+([{container}] if container else []),(NS if output.startswith(NS+':') else 'cnk')+':food/'+output.split(':')[1],count,row['cooking_ticks'],serving_container=container)
        elif kind=='farmersdelight:cutting':
            row.update(station='cutting_board',tool=source['tool'],outputs=[{'item':target(v['item']),'count':v.get('count',1),'chance':v.get('chance',1)} for v in result]);pools=[]
            for part in row['outputs']:
                item=part['item'];entry={'type':'minecraft:item','name':item} if item.startswith('minecraft:') else {'type':'minecraft:loot_table','value':('cnk:food/'+item.split(':')[1]) if item.startswith('cnk:') else NS+':food/'+item.split(':')[1]}
                if item==NS+':straw':entry['value']=NS+':materials/straw'
                entry['modifier']=[{'type':'minecraft:set_count','count':part['count']}];pool={'rolls':1,'entries':[entry]}
                if part['chance']<1:pool['condition']={'type':'minecraft:random_chance','chance':part['chance']}
                pools.append(pool)
            addon.json(f'data/{NS}/loot_table/recipe_drops/{rid}.json',{'pools':pools});addon.function(f'recipes/{rid}/cut',[f'loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{rid}','function cnk:cutting_board/cut/finish'])
            addon.function(f'recipes/{rid}/check',[f'execute if data storage cnk:temp cutting_board.item{ingredient_pattern(v)} run return run function {NS}:recipes/{rid}/cut' for v in sorted(groups[0])]);addon.tag('cnk','function','addons/recipes/cutting_board',[f'{NS}:recipes/{rid}/check']);book.register(rid,output,groups,'cutting_board',category,count)
        else:
            station={'minecraft:smelting':'furnace','minecraft:smoking':'smoker','minecraft:campfire_cooking':'campfire'}.get(kind,'crafting_table');row.update(station=station,recipe=NS+':paper/'+rid,type=kind,cooking_ticks=source.get('cookingtime'),experience=source.get('experience',0))
            if 'pattern' in source:row.update(pattern=source['pattern'],keys={k:sorted(resolver.resolve(v)) for k,v in source['key'].items()})
            criteria={f'input_{i}':{'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(v)[0]]}} for i,v in enumerate(sorted(groups[0]))};criteria['has_the_recipe']={'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':row['recipe']}}
            row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source={'criteria':criteria,'requirements':[list(criteria)]});row['keep_water']=identifier.endswith('sweet_potato_dough_from_water');report['paper_recipes']['implemented'].append(row.copy())
            if station=='crafting_table' and not row['keep_water'] and output.startswith(NS+':') and ('food' in info.get(original.split(':')[1],{}) or original.split(':')[1] in FEASTS):
                compile_mix(addon,rid,groups,output,count);book.register('assembly/'+rid,output,groups,'mixing_bowl',category,count,compress=True)
            if station=='campfire':
                page='pan/'+identifier.replace(':','/');book.register(page,output,groups,'pan',category,count);report['pan']['book']['pending']=[v for v in report['pan']['book']['pending'] if v['source_recipe']!=identifier];report['pan']['book']['pages'].append(page)
        recipes.append(row)
    report['dumplings_delight']={'available':available_names(),'recipes':recipes,'consumers':consumers,'excluded_recipes':excluded,'items':[{'source':PREFIX+n,'target':target(PREFIX+n) if n in valid else None,'status':'merged' if n in MERGES else 'implemented' if n in valid else 'omitted_storage_decoration'} for n in registered()]}
    crops(addon);feasts(addon,report)
    report['food_definitions']=sorted(set(report['food_definitions'])|set(available_names()));report['summary']['food_definitions']=len(report['food_definitions']);report['summary']['dumplings_delight_recipes']=len(recipes)
    write_json(ROOT/'reports/dumplings-delight-source.json',{'source':str(SOURCE.relative_to(ROOT)),'files':{p.relative_to(SOURCE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCE.rglob('*') if p.is_file()}})
    notice=(SOURCE/'LICENSE').read_text(encoding='utf-8')
    for pack in [addon.dp,addon.rp]:
        path=pack/'licenses/DumplingsDelight-LICENSE';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(notice,encoding='utf-8')
    addon.changes.append({'path':'tools/dumplings_delight.py','kind':'dumplings_delight_cooking_port','source':str(SOURCE.relative_to(ROOT)),'detail':'Reuse source item pixels/translations, existing cooking/cutting/mixing/native recipes, crops and served feast. Reuse Veggies garlic/clove and Vintage vinegar. Omit crates, invalid unregistered celery/compatibility recipes and optional Garlic bonus effect. Existing vinegar and garlic-cutting acquisition replaces their duplicate source recipes.'})


def loot(value,crop=None):
    if isinstance(value,list):return [loot(v,crop) for v in value]
    if not isinstance(value,dict):return value
    if value.get('condition')=='minecraft:match_tool':return {'type':'minecraft:match_tool','predicate':{'items':'minecraft:shears'}}
    if value.get('condition')=='minecraft:block_state_property':
        return {'type':'minecraft:entity_scores','entity':'this','scores':{'cnk.age':{'min':int(value['properties']['age'])}}}
    if crop and value.get('function')=='minecraft:apply_bonus':
        if value['formula']=='minecraft:uniform_bonus_count':
            return {'type':'minecraft:set_count','count':{'type':'minecraft:uniform','min':0,'max':{'type':'minecraft:score','target':{'type':'minecraft:fixed','name':'$ff_crop_fortune'},'score':'cnk.dummy','scale':value['parameters']['bonusMultiplier']}},'add':True}
        assert value['formula']=='minecraft:binomial_with_bonus_count',value
        return {'type':'minecraft:set_count','count':{'type':'minecraft:binomial','n':{'type':'minecraft:score','target':{'type':'minecraft:fixed','name':'$ff_veggie_trials'},'score':'cnk.dummy','fallback':value['parameters']['extra']},'p':value['parameters']['probability']},'add':True}
    result={({'functions':'modifier','condition':'type','function':'type'}.get(k,k)):loot(v,crop) for k,v in value.items() if k!='conditions'}
    if 'conditions' in value:
        terms=loot(value['conditions'],crop);result['condition']=terms[0] if len(terms)==1 else {'type':'minecraft:all_of','terms':terms}
    if value.get('type')=='minecraft:item' and value['name'].startswith(PREFIX):
        result.pop('name');result.update(type='minecraft:loot_table',value=NS+':food/'+target(value['name']).split(':')[1])
    return result


def crops(addon):
    for name,(seed,maximum) in CROPS.items():
        for function in ['place','setup','tick','replace']:
            text=(addon.dp/f'data/{NS}/function/crops/onion/{function}.mcfunction').read_text(encoding='utf-8').replace('onion',name).replace('cnk.max_age 7',f'cnk.max_age {maximum}')
            addon.function(f'crops/{name}/{function}',text)
        original=source_json(DATA/f'dumplings_delight/loot_tables/blocks/{BLOCKS.get(name,name)}.json')
        extras=re.findall(r'"extra": (\d+)',json.dumps(original));extra=int(extras[0]) if extras else 3
        assert len(set(extras))<=1,(name,extras)
        addon.json(f'data/{NS}/loot_table/crops/{name}.json',loot(original,name))
        addon.function(f'crops/{name}/break',[f'function {NS}:crops/fortune/prepare','scoreboard players operation $ff_veggie_trials cnk.dummy = $ff_crop_trials cnk.dummy',f'scoreboard players {"add" if extra>=3 else "remove"} $ff_veggie_trials cnk.dummy {abs(extra-3)}',f'loot spawn ~ ~0.5 ~ loot {NS}:crops/{name}','function cnk:crops/break/pumpkin'])
        hooks={'plant':f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"{seed}"}}}}] run return run function {NS}:crops/{name}/place','tick':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/tick','break':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/break','harvest':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/replace'}
        for hook,code in hooks.items():addon.function(f'crops/{name}_hooks/{hook}',code)
        for tag,hook in [('place_seed','plant'),('crops/base_pumpkin','tick'),('hit_crop','break'),('interact_crop','harvest'),('use_scythe','harvest')]:addon.tag('cnk','function','addons/'+tag,[f'{NS}:crops/{name}_hooks/{hook}'])
        addon.bridge('cleanup/crop/base_pumpkin.mcfunction',f'function {NS}:crops/{name}_hooks/break');addon.bridge('bone_meal_crop/switch.mcfunction',f'function {NS}:crops/{name}_hooks/tick')
        definition=read_json(CNK/'cnk/assets/cnk/items/lettuce_crop.json');definition['model']['cases'][0]['model']['model']=model(addon,PREFIX+'item/'+seed);definition['model']['fallback']['entries']=[]
        for age,row in source_json(ASSETS/f'blockstates/{BLOCKS.get(name,name)}.json')['variants'].items():definition['model']['fallback']['entries'].append({'threshold':int(age.split('=')[1]),'model':{'type':'minecraft:model','model':model(addon,row['model'])}})
        addon.json(f'assets/{NS}/items/{name}_crop.json',definition,asset=True)



def feasts(addon,report):
    variants=read_json(ASSETS/'blockstates/dumpling_medley.json')['variants'];states={}
    for left in range(8):
        states[str(left)]={}
        for face in ['north','east','south','west']:
            key=next(k for k in variants if f'facing={face}' in k and f'servings={left}' in k);value=variants[key]
            identifier=f'dumplings/feasts/dumpling_medley/{left}/{face}'
            addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,value['model'])}},asset=True);states[str(left)][face]={'model':NS+':'+identifier,'yaw':value.get('y',0)}
    food=[]
    for n,sat in [(8,.9)]*2+[(6,.7)]*3+[(5,.7)]*2:
        food.append({'id':'minecraft:bread','count':1,'components':{'minecraft:food':{'nutrition':n,'saturation':round(2*n*sat,6)},'minecraft:consumable':{'consume_seconds':1.6,'on_consume_effects':[{'type':'minecraft:apply_effects','effects':[{'id':'minecraft:regeneration','duration':50,'amplifier':0}]}]}}})
    report['feasts']['definitions'].append({'source':'dumpling_medley','item':NS+':dumpling_medley','pie':False,'servings':[NS+':dumplings']*7,'containers':[None]*7,'leftovers':True,'models':states,'drops':{str(i):[NS+':dumpling_medley'] if i==7 else ['minecraft:bowl'] for i in range(8)},'sneak_place':False,'direct_food':food})

def acquisition(addon,report):
    from copy import deepcopy
    baseline=read_json(ROOT/'config/vanilla-structure-loot.json')['tables']
    rows=[]
    for p in sorted((DATA/'dumplings_delight/loot_modifiers').glob('add_loot_*.json')):
        source=read_json(p);native=source['conditions'][0]['loot_table_id'];table=source['lootTable'];identifier=NS+':dumplings/'+table.split(':')[1]
        addon.json('data/'+NS+'/loot_table/'+identifier.split(':')[1]+'.json',loot(read_json(DATA/('dumplings_delight/loot_tables/'+table.split(':')[1]+'.json'))))
        relative='data/minecraft/loot_table/'+native.split(':')[1]+'.json';path=addon.dp/relative
        value=read_json(path) if path.exists() else deepcopy(baseline[native]['table'])
        value['pools'].append({'rolls':1,'entries':[{'type':'minecraft:loot_table','value':identifier}]});addon.json(relative,value)
        rows.append({'source_modifier':PREFIX+p.stem,'source_table':table,'vanilla_table':native,'addon_table':identifier})
    report['structure_loot']['implemented'].extend(rows)
    # Preserve vanilla squid ink, then append the source's 50% calamari pool.
    source=read_json(DATA/'minecraft/loot_tables/entities/squid.json');value=loot(source)
    def modern(node):
        if isinstance(node,list):return [modern(v) for v in node]
        if not isinstance(node,dict):return node
        result={k:modern(v) for k,v in node.items()}
        if result.get('type')=='minecraft:looting_enchant':result.update(type='minecraft:enchanted_count_increase',enchantment='minecraft:looting')
        return result
    addon.json('data/minecraft/loot_table/entities/squid.json',modern(value))
    report['dumplings_delight']['structure_loot_tables']=len(rows)

def compost_chances():
    source=(JAVA/'event/ModEventBusEvents.java').read_text(encoding='utf-8');registered_names=registered();result={}
    for java,chance in re.findall(r'COMPOSTABLES.put\(ItemRegistry\.(\w+)\.get\(\),\s*([\d.]+)[fF]',source):
        name=next(n for n in registered_names if n.replace('_','').lower()==java.lower())
        result[target(PREFIX+name)]=float(chance)
    # Preserve the already canonical Veggies garlic probabilities.
    return {k:v for k,v in result.items() if k not in MERGES.values()}
