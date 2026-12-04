"""Veggies Delight source cooking content on the shared FSF runtimes."""
from copy import deepcopy
import json,re,shutil
from catalog import ROOT,CNK,FD,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients,ingredient_pattern
from food_content import add_discovery
from png_image import Raster,Image

SOURCE=ROOT/'full repos/VeggiesDelight'
JAVA=SOURCE/'src/main/java/net/mehdinoui/veggiesdelight'
ASSETS=SOURCE/'src/main/resources/assets/veggiesdelight'
DATA=SOURCE/'src/main/resources/data'
PREFIX='veggiesdelight:'
ALIASES=inventory()['merges']
RENAMES={'mashed_potatoes':'mixed_mashed_potatoes'}
MERGES={}
VEGETABLES={'bellpepper','broccoli','cauliflower','cauliflower_floret','garlic','garlic_clove','sweet_potato','turnip','zucchini','zucchini_slice','dandelion_leaf'}
CROPS={'bellpepper':('bellpepper_seeds',7),'broccoli':('broccoli_seeds',5),'cauliflower':('cauliflower_seeds',7),'garlic':('garlic_clove',5),'sweet_potato':('sweet_potato',5),'turnip':('turnip_seeds',5),'zucchini':('zucchini_seeds',7)}
WILD={'wild_bellpeppers','wild_broccoli','wild_cauliflowers','wild_garlic','wild_sweet_potatoes','wild_turnips','wild_zucchinis','mature_dandelion'}
EXTRA=set()
FEASTS={'beetroot_brownie_tray':('beetroot_brownie',4,True),'carrot_cake':('carrot_cake_slice',7,True),'sweet_potato_pie':('sweet_potato_pie_slice',4,True),'zucchini_quiche':('zucchini_quiche_slice',4,True),'vegan_pizza':('vegan_pizza_slice',4,True),'lasagna_pan':('lasagna_slice',4,False),'stuffed_bellpeppers_block':('stuffed_bellpepper',3,False)}
GENERATED=SOURCE/'src/generated/resources'

def names():return sorted(set(registered())-{n for n in registered() if n.endswith('_crate')})

def source_json(path):
    # Upstream language files contain comments; preserve slashes inside strings.
    text=path.read_text(encoding='utf-8-sig')
    text=re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',lambda m:m[0] if m[0].startswith('"') else '',text)
    return json.loads(text)

def registered():return re.findall(r'ITEMS.register\("([a-z_]+)"',(JAVA/'common/registry/ModItems.java').read_text(encoding='utf-8'))
def available_names():return [RENAMES.get(n,n) for n in names()]

def target(value):return NS+':'+RENAMES.get(value.split(':')[1],value.split(':')[1]) if value.startswith(PREFIX) else canonical(value,ALIASES)

def recipe_sources():return {PREFIX+p.relative_to(GENERATED/'data/veggiesdelight/recipes').as_posix().removesuffix('.json'):(p,source_json(p)) for p in sorted((GENERATED/'data/veggiesdelight/recipes').rglob('*.json'))}

def campfire_routes():
    return [{'source':key,'inputs':sorted(Resolver().resolve(r['ingredient'])),'output':target(r['result']),'count':1,'original_ticks':r['cookingtime']} for key,(p,r) in recipe_sources().items() if r['type']=='minecraft:campfire_cooking']
def section(name):
    if name in FEASTS:return 'desserts' if name in ['beetroot_brownie_tray','carrot_cake','sweet_potato_pie'] else 'feasts'
    if name in ['carrot_juice','dandelion_juice','turnip_water','fermented_garlic_honey','turnip_mutton_skewer','garlic_bread','garlic_stuffed_mushrooms','vegan_pizza_slice','zucchini_quiche_slice']:return 'snacks'
    if name in ['beetroot_brownie','carrot_cake_slice','sweet_potato_pie_slice','sweet_potato_cupcake','sweet_potato_pancakes']:return 'desserts'
    if name in ['broccoli_salad','cesar_salad','coleslaw','turnip_salad','chicken_fajitas_wrap','vegetables_wrap','zucchini_sandwich']:return 'light'
    if name in ['cacciatore','shakshouka','broccoli_soup','pasta_with_broccoli','steak_and_broccoli','cauliflower_soup','cauliflower_kuku','garlic_chicken_stew','garlic_baked_cod','garlic_rice_with_cauliflower','mashed_potatoes','mixed_mashed_potatoes','potato_noodles','turnip_beef_stew','turnip_cake','stuffed_zucchinis','stuffed_zucchini_boat','dandelion_and_eggs','fish_and_chips','roasted_vegetables','lasagna_slice','rice_and_vegetables','vegetarian_burger','mhadjeb','stuffed_bellpepper']:return 'hearty'
    return 'staple'

class Resolver(Ingredients):
    TAGS={'forge:bread':'c:foods/bread','forge:dough':'c:foods/dough','forge:eggs':'c:eggs','forge:salad_ingredients':'c:foods/leafy_green','forge:crops/tomato':'c:crops/tomato','forge:crops/onion':'c:crops/onion','forge:cooked_beef':'c:foods/cooked_beef','forge:cooked_pork':'c:foods/cooked_pork','forge:cooked_chicken':'c:foods/cooked_chicken','forge:cooked_mutton':'c:foods/cooked_mutton','forge:ingots/iron':'c:ingots/iron','forge:glass':'minecraft:glass_blocks','forge:mushrooms':'c:mushrooms','forge:berries':'c:foods/berry'}
    def __init__(self):
        super().__init__(ALIASES)
        for namespace in ['forge','veggiesdelight']:
            for root in [DATA,GENERATED/'data']:
                for p in (root/f'{namespace}/tags/items').rglob('*.json'):self.tags[namespace+':'+p.relative_to(root/f'{namespace}/tags/items').as_posix().removesuffix('.json')]=p
    def tag(self,key,trail=()):
        if key=='forge:milk':return {'farmersdelight:milk_bottle',NS+':nut_milk_bottle','minecraft:milk_bucket'}
        aliases={'forge:vegetables/beetroot':'c:crops/beetroot','forge:vegetables/carrot':'c:crops/carrot','forge:grain/wheat':'c:crops/wheat','forge:grain':'c:crops/grain','forge:crops/potato':'c:crops/potato','forge:crops/carrot':'c:crops/carrot','forge:crops/cabbage':'c:crops/cabbage','forge:raw_chicken':'c:foods/raw_chicken','forge:raw_beef':'c:foods/raw_beef','forge:raw_mutton':'c:foods/raw_mutton','forge:raw_pork':'c:foods/raw_pork','forge:cooked_fishes/cod':'c:foods/cooked_cod'}
        if key=='forge:pasta':return {'farmersdelight:raw_pasta'}
        if key=='forge:grain/rice':return {'farmersdelight:rice'}
        if key=='forge:cooked_bacon':return {'farmersdelight:cooked_bacon'}
        if key=='forge:raw_bacon':return {'farmersdelight:bacon'}
        if key=='forge:cooked_eggs':return {'farmersdelight:fried_egg'}
        if key=='forge:raw_fishes':return super().tag('c:foods/raw_cod',trail)|super().tag('c:foods/raw_salmon',trail)
        if key in aliases:return super().tag(aliases[key],trail)
        if key=='forge:vegetables/potato':return {'minecraft:potato',NS+':diced_potatoes'}
        if key=='forge:buckets/water':return {'minecraft:water_bucket'}
        if key in self.TAGS:return super().tag(self.TAGS[key],trail)|(super().tag(key,trail) if key in self.tags else set())
        return super().tag(key,trail)
    def resolve(self,value):return frozenset(target(v) for v in self.original(value))


def metadata():
    durations={'SHORT_DURATION':1200,'BRIEF_DURATION':600,'MEDIUM_DURATION':3600,'LONG_DURATION':6000,'EXTRA_LONG_DURATION':9600}
    effects={'DIG_SPEED':'haste','MOVEMENT_SPEED':'speed','DAMAGE_RESISTANCE':'resistance','DAMAGE_BOOST':'strength','NIGHT_VISION':'night_vision','REGENERATION':'regeneration','HEALTH_BOOST':'health_boost','HUNGER':'hunger'}
    definitions={}
    for key,body in re.findall(r'FoodProperties (\w+)\s*=\s*(.*?);',(JAVA/'common/item/ModFoods.java').read_text(encoding='utf-8'),re.S):
        n=re.search(r'\.nutrition\((\d+)\)',body);sat=re.search(r'\.saturationMod\(([\d.]+)[fF]\)',body);nutrition=int(n[1]) if n else 0
        row={'food':{'nutrition':nutrition,'saturation':round(2*nutrition*float(sat[1]),6) if sat else 0,'can_always_eat':'.alwaysEat()' in body},'consumable':{'consume_seconds':.8 if '.fast()' in body else 1.6},'consumer':{}}
        actions=[]
        for owner,effect,duration,amp,chance in re.findall(r'MobEffectInstance\((MobEffects|ModEffects)\.(\w+)(?:\.get\(\))?,\s*(\w+),\s*(\d+)\),\s*([\d.]+)[fF]',body):
            ticks=int(duration) if duration.isdigit() else durations[duration]
            if owner=='ModEffects':
                if effect=='NOURISHMENT':row['consumer']['nourishment_ticks']=ticks
                else:assert effect=='COMFORT',effect
            else:actions.append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effects[effect],'duration':ticks,'amplifier':int(amp)}],'probability':float(chance)})
        if actions:row['consumable']['on_consume_effects']=actions
        definitions[key]=row
    result={}
    for name,body in re.findall(r'ITEMS.register\("([a-z_]+)"\s*,(.*?);',(JAVA/'common/registry/ModItems.java').read_text(encoding='utf-8'),re.S):
        m=re.search(r'ModFoods\.(\w+)',body);row=deepcopy(definitions[m[1]]) if m else {'consumer':{}}
        row.update(max_stack=16 if 'bowlFoodItem' in body else 32 if 'bottleItem' in body else 1 if name=='carrot_cake' else 64,remainder='minecraft:bowl' if 'bowlFoodItem' in body else 'minecraft:glass_bottle' if 'bottleItem' in body else 'minecraft:stick' if 'stickItem' in body else None)
        if 'DrinkableItem' in body:row['consumable'].update(animation='drink',sound='minecraft:entity.generic.drink',has_consume_particles=False)
        result[name]=row
    return result


def model(addon,identifier):
    if identifier.startswith('farmersdelight:'):
        from source_assets import model as fd_model
        fd_model(addon,identifier);return identifier.replace('farmersdelight:',NS+':')
    if not identifier.startswith(PREFIX):return identifier
    relative=identifier.split(':')[1];assert '..' not in relative
    path=ASSETS/f'models/{relative}.json'
    if not path.exists():path=GENERATED/f'assets/veggiesdelight/models/{relative}.json'
    value=source_json(path)
    if 'parent' in value:value['parent']=model(addon,value['parent'])
    # Source lasagna pan seams reference an undefined sprite; reuse their pan-side texture.
    if relative.startswith('block/lasagna_pan_'):value['textures']['missing']='#4'
    for key,v in value.get('textures',{}).items():
        if v.startswith(PREFIX):
            texture=v.split(':')[1];directory,filename=texture.split('/',1);sprite=f'{directory}/veggies/{filename}'
            destination=addon.rp/f'assets/{NS}/textures/{sprite}.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{texture}.png',destination);value['textures'][key]=NS+':'+sprite
        elif v.startswith('farmersdelight:'):
            from source_assets import copy_texture
            value['textures'][key]=copy_texture(addon,v)
    addon.json(f'assets/{NS}/models/veggies/{relative}.json',value,asset=True);return NS+':veggies/'+relative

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
        else:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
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
        if name in WILD:carrier='minecraft:chiseled_bookshelf'
        addon.json(f'data/{NS}/loot_table/food/{RENAMES.get(name,name)}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        converted=model(addon,PREFIX+'item/'+name)
        addon.json(f'assets/{NS}/items/{RENAMES.get(name,name)}.json',{'model':{'type':'minecraft:model','model':converted}},asset=True)
        # Source block items use their actual inventory model; choose a texture only for the tiny book icon.
        path=ASSETS/f'textures/item/{name}.png'
        if not path.exists():
            textures=source_json((ASSETS if (ASSETS/f'models/item/{name}.json').exists() else GENERATED/'assets/veggiesdelight')/f'models/item/{name}.json').get('textures',{})
            path=ASSETS/f'textures/{next(iter(textures.values())).split(":")[1]}.png' if textures else next((ASSETS/'textures/block').glob(name+'*.png'))
        image=Raster.open(path);Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{RENAMES.get(name,name)}.png')
        char=chr(0xe100+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{RENAMES.get(name,name)}.png','height':16,'ascent':15,'chars':[char]})
        for filename,lang in languages.items():
            label=lang.get('item.veggiesdelight.'+name,lang.get('block.veggiesdelight.'+name))
            if label:built[filename][f'item.{NS}.{RENAMES.get(name,name)}']=label
        for crop in CROPS:
            label=languages['en_us.json'].get('block.veggiesdelight.'+crop+'_crop')
            if label:built['en_us.json'][f'block.{NS}.{crop}s']=label
        built['en_us.json'][f'book.item.{NS}.{RENAMES.get(name,name)}']=char;add_discovery(addon,target(PREFIX+name),carrier=carrier)
    built['en_us.json'][f'item.{NS}.mixed_mashed_potatoes']='Mixed Mashed Potatoes'
    for n,lang in built.items():write_json(addon.rp/f'assets/{NS}/lang/{n}',lang)
    write_json(font_path,font);book.added_icons.update(built['en_us.json']);book.food_filter.food.update(target(PREFIX+n) for n in item_names)
    resolver=Resolver();mapper=Predicates(ALIASES,set(report['food_definitions'])|set(available_names()));recipes=[];excluded=[]
    valid=set(item_names)
    def supported(value):
        if isinstance(value,str):return not ':' in value or value.split(':')[0] in ['minecraft','farmersdelight','veggiesdelight'] and (not value.startswith(PREFIX) or value.split(':')[1] in valid)
        if isinstance(value,list):return all(supported(v) for v in value)
        if isinstance(value,dict):return all(supported(v) for k,v in value.items() if k!='tag')
        return True
    for identifier,(path,source) in recipe_sources().items():
        if source['type']==PREFIX+'crafting_special_sweet_potato_dough':
            source=dict(source,type='minecraft:crafting_shapeless',ingredients=[{'item':PREFIX+'sweet_potato'}]*2+[{'item':'minecraft:wheat'},{'item':'minecraft:water_bucket'}],result={'item':PREFIX+'sweet_potato_dough','count':3})
        kind=source['type'];result=source.get('output',source.get('result'));first=result[0] if isinstance(result,list) else result
        original=first if isinstance(first,str) else first.get('item') if first else None
        if source.get('conditions') or not original or not supported(original) or not supported({k:v for k,v in source.items() if k not in ['type','tool']}) or original=='minecraft:slime_block':
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'optional_decoration_compat_or_non_cooking'});continue
        raw=source.get('ingredients')
        if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
        if any(v.startswith(PREFIX) and v.split(':')[1] not in valid for value in raw for v in resolver.original(value)):
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'optional_non_cooking_ingredient'});continue
        groups=[resolver.resolve(v) for v in raw];assert all(groups),identifier
        output=target(original);count=first.get('count',1) if isinstance(first,dict) else source.get('count',1);rid='veggies_delight/'+identifier.split(':')[1];category=section(original.split(':')[1])
        row={'source_recipe':identifier,'source_file':path.relative_to(SOURCE).as_posix(),'canonical_output':output,'ingredient_groups':[sorted(v) for v in groups],'quantity':count,'book_recipe':rid,'provenance':'source_after_canonical_mapping'}
        if kind=='farmersdelight:cooking':
            container=source.get('container',{}).get('item');container=target(container) if container else None
            row.update(station='camp_oven',cooking_ticks=source['cookingtime'],experience=source.get('experience',0),serving_container=container,distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy());register_page(addon,book,rid,output,groups,container,count,category)
            compile_pot(addon,rid,groups+([{container}] if container else []),NS+':food/'+output.split(':')[1],count,row['cooking_ticks'],serving_container=container)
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
    report['veggies_delight']={'available':available_names(),'recipes':recipes,'consumers':consumers,'excluded_recipes':excluded,'items':[{'source':PREFIX+n,'target':target(PREFIX+n) if n in valid else None,'status':'implemented' if n in valid else 'omitted_storage_decoration'} for n in registered()]}
    crops(addon);feasts(addon,report);wild_plants(addon,report)
    report['food_definitions']=sorted(set(report['food_definitions'])|set(available_names()));report['summary']['food_definitions']=len(report['food_definitions']);report['summary']['veggies_delight_recipes']=len(recipes)
    notice=(SOURCE/'LICENSE.txt').read_text(encoding='utf-8')
    for pack in [addon.dp,addon.rp]:
        path=pack/'licenses/VeggiesDelight-LICENSE.txt';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(notice,encoding='utf-8')
    addon.changes.append({'path':'tools/veggies_delight.py','kind':'veggies_delight_cooking_port','source':str(SOURCE.relative_to(ROOT)),'detail':'Source cooking, native craft/heating, cutting, crops, wild plants and served feasts on existing FSF stations. Omit decorative storage crates. Rename the distinct sweet-potato/potato mash to Mixed Mashed Potatoes. Source water dough retains its filled water bucket.'})


def loot(value,crop=None):
    if isinstance(value,list):return [loot(v,crop) for v in value]
    if not isinstance(value,dict):return value
    if value.get('condition')=='minecraft:match_tool':return {'type':'minecraft:match_tool','predicate':{'items':'minecraft:shears'}}
    if value.get('condition')=='minecraft:block_state_property':
        return {'type':'minecraft:entity_scores','entity':'this','scores':{'cnk.age':{'min':int(value['properties']['age'])}}}
    if crop and value.get('function')=='minecraft:apply_bonus':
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
        original=source_json(DATA/f'veggiesdelight/loot_tables/blocks/{name}_crop.json')
        extras=re.findall(r'"extra": (\d+)',json.dumps(original));extra=int(extras[0]) if extras else 3
        assert len(set(extras))<=1,(name,extras)
        addon.json(f'data/{NS}/loot_table/crops/{name}.json',loot(original,name))
        addon.function(f'crops/{name}/break',[f'function {NS}:crops/fortune/prepare','scoreboard players operation $ff_veggie_trials cnk.dummy = $ff_crop_trials cnk.dummy',f'scoreboard players {"add" if extra>=3 else "remove"} $ff_veggie_trials cnk.dummy {abs(extra-3)}',f'loot spawn ~ ~0.5 ~ loot {NS}:crops/{name}','function cnk:crops/break/pumpkin'])
        hooks={'plant':f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"{seed}"}}}}] run return run function {NS}:crops/{name}/place','tick':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/tick','break':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/break','harvest':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/replace'}
        for hook,code in hooks.items():addon.function(f'crops/{name}_hooks/{hook}',code)
        for tag,hook in [('place_seed','plant'),('crops/base_pumpkin','tick'),('hit_crop','break'),('interact_crop','harvest'),('use_scythe','harvest')]:addon.tag('cnk','function','addons/'+tag,[f'{NS}:crops/{name}_hooks/{hook}'])
        addon.bridge('cleanup/crop/base_pumpkin.mcfunction',f'function {NS}:crops/{name}_hooks/break');addon.bridge('bone_meal_crop/switch.mcfunction',f'function {NS}:crops/{name}_hooks/tick')
        addon.tag('cnk','loot_table','grass_seeds',[NS+':food/'+seed])
        definition=read_json(CNK/'cnk/assets/cnk/items/lettuce_crop.json');definition['model']['cases'][0]['model']['model']=model(addon,PREFIX+'item/'+seed);definition['model']['fallback']['entries']=[]
        for age,row in source_json(ASSETS/f'blockstates/{name}_crop.json')['variants'].items():definition['model']['fallback']['entries'].append({'threshold':int(age.split('=')[1]),'model':{'type':'minecraft:model','model':model(addon,row['model'])}})
        addon.json(f'assets/{NS}/items/{name}_crop.json',definition,asset=True)


def feasts(addon,report):
    for name,(part,count,pie) in FEASTS.items():
        variants=source_json(ASSETS/f'blockstates/{name}.json')['variants'];states={}
        for left in range(count+1):
            states[str(left)]={}
            for face in ['north','east','south','west']:
                keys=[f'bites={min(count-1,count-left)},facing={face}',f'bites={min(count-1,count-left)}',f'facing={face},servings={left}',f'servings={left},facing={face}']
                key=next((k for k in keys if k in variants),None);assert key is not None,(name,left,face,variants.keys())
                value=variants[key];identifier=f'veggies/feasts/{name}/{left}/{face}'
                addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,value['model'])}},asset=True);states[str(left)][face]={'model':NS+':'+identifier,'yaw':value.get('y',0)}
        report['feasts']['definitions'].append({'source':name,'item':NS+':'+name,'pie':pie,'servings':[NS+':'+part]*count,'containers':[None if pie else metadata()[part]['remainder']]*count,'leftovers':not pie,'models':states,'drops':{str(i):[NS+':'+name] if i==count else ['minecraft:bowl'] if i==0 and not pie else [] for i in range(count+1)},'sneak_place':False})


def wild_plants(addon,report):
    wild=report['wild_plants']
    for name in sorted(WILD):
        states={}
        for variant,row in source_json(ASSETS/f'blockstates/{name}.json')['variants'].items():
            identifier='veggies/plants/'+name+'/'+(variant.replace('=','_') or 'default');addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,row['model'])}},asset=True);states[variant]={'model':NS+':'+identifier}
        wild['states'][name]={'variants':states};report['crates']['available'].append(name)
        addon.json(f'data/{NS}/loot_table/wild_plants/{name}.json',loot(source_json(DATA/f'veggiesdelight/loot_tables/blocks/{name}.json')))
        feature='patch_'+name
        source_feature=feature.replace('sweet_potatoes','sweet_potato')
        definition=source_json(GENERATED/f'data/veggiesdelight/worldgen/configured_feature/{source_feature}.json')
        wild['configured'][feature]=json.loads(json.dumps(definition).replace(PREFIX,'farmersdelight:').replace('minecraft:grass"','minecraft:short_grass"'))
        wild['placed'][feature]=source_json(GENERATED/f'data/veggiesdelight/worldgen/placed_feature/{feature}.json')
        defaults={key:int(value) for key,value in re.findall(r'defineInRange\("chance(\w+)", (\d+)',(JAVA/'Configuration.java').read_text(encoding='utf-8'))}
        for i,step in enumerate(wild['placed'][feature]['placement']):
            if step['type']==PREFIX+'configurable_rarity_filter':
                key=''.join(word.title() for word in step['config_key'].split('_'))
                wild['placed'][feature]['placement'][i]={'type':'minecraft:rarity_filter','chance':defaults[key]}
        rule=source_json(DATA/f'veggiesdelight/forge/biome_modifier/{name}.json');rule['allowed_biomes']=rule.get('allowed_biomes',rule.get('biomes'))
        for key in ['allowed_biomes','denied_biomes']:
            if isinstance(rule.get(key),str):rule[key]=rule[key].replace('#forge:','#c:')
        wild['modifiers'][PREFIX+name]=rule
    from wild_plants import common_biome_tags
    common_biome_tags(addon,wild['modifiers'])



def compost_chances():
    source=(JAVA/'common/event/ModComposterEvents.java').read_text(encoding='utf-8')
    return {target(PREFIX+name.lower()):float(chance) for name,chance in re.findall(r'COMPOSTABLES.put\(Mod(?:Items|Blocks)\.(\w+)\.get\(\)(?:\.asItem\(\))?,\s*([\d.]+)[fF]\)',source)}


def trades(addon,report):
    from paper_recipes import item_definition
    source=(JAVA/'common/event/ModVillagerEvents.java').read_text(encoding='utf-8')
    source=re.sub(r'//[^\n]*','',source)
    farmers=re.findall(r'new ItemStack\(ModItems\.(\w+)\.get\(\), (\d+)\),\s*new ItemStack\(Items.EMERALD, 1\),\s*(\d+),\s*(\d+),',source)
    wanderers=re.findall(r'new BasicItemListing\(1, new ItemStack\(ModItems\.(\w+)\.get\(\)\), (\d+), (\d+),',source)
    assert len(farmers)==7 and len(wanderers)==8
    for kind,entries in [('farmer',farmers),('wandering_trader',[(name,1,uses,xp) for name,uses,xp in wanderers])]:
        for name,count,uses,xp in entries:
            name=name.lower();identifier=NS+':'+kind+'/veggies_'+name;stack=item_definition(addon,target(PREFIX+name))
            if kind=='farmer':
                cost={'id':stack['id'],'count':int(count),'components':{key:stack['components'][key] for key in ['minecraft:item_model','minecraft:item_name']}};gives={'id':'minecraft:emerald','count':1}
            else:cost={'id':'minecraft:emerald','count':1};gives=stack
            addon.json(f'data/{NS}/villager_trade/{kind}/veggies_{name}.json',{'wants':cost,'gives':gives,'max_uses':int(uses),'xp':int(xp),'reputation_discount':.05})
            addon.tag('minecraft','villager_trade','farmer/level_1' if kind=='farmer' else 'wandering_trader/common',[identifier])
            report['trades']['offers'].append({'kind':kind,'item':target(PREFIX+name),'trade':identifier,'cost_count':int(count),'max_uses':int(uses),'xp':int(xp),'reputation_discount':.05,'status':'implemented','level':1,'source':'veggiesdelight'})
    report['trades']['implemented']+=15
