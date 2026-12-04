"""Vintage Delight source cooking content on the shared FSF runtimes."""
from copy import deepcopy
import json,re,shutil
from catalog import ROOT,CNK,FD,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients,ingredient_pattern
from food_content import add_discovery
from png_image import Raster,Image

SOURCE=ROOT/'full repos/VintageDelight-master'
JAVA=SOURCE/'src/main/java/net/ribs/vintagedelight'
ASSETS=SOURCE/'src/main/resources/assets/vintagedelight'
DATA=SOURCE/'src/main/resources/data'
PREFIX='vintagedelight:'
ALIASES=inventory()['merges']
MERGES={'cheese_slice':'cnk:cheese','cheese_wheel':NS+':cheese_wheel','oat_dough':'cnk:dough'}
CROPS={'cucumber':('cucumber_seeds',7),'ghost_pepper':('ghost_pepper_seeds',7),'peanut':('peanut',7),'oat':('oat_seeds',7)}
WILD={'wild_cucumbers','wild_ghost_peppers','wild_oats','wild_peanuts'}
EXTRA={'fermenting_jar'}|WILD
FEASTS={'cheese_pizza':'cheese_pizza_slice','meat_pizza':'meat_pizza_slice'}
JARS={'relish_mason_jar':'RELISH','apple_sauce_mason_jar':'APPLE_SAUCE','honey_mason_jar':'HONEY_JAR','sweet_berry_mason_jar':'SWEET_BERRY_JAM','glow_berry_mason_jar':'GLOW_BERRY_JAM','gearo_berry_mason_jar':'GEARO_BERRY_JAM','pepper_jam_mason_jar':'PEPPER_JAM','nut_mash_mason_jar':'NUT_MASH','vinegar_mason_jar':'VINEGAR_JAR'}

def source_json(path):
    # Upstream language files contain comments; preserve slashes inside strings.
    text=path.read_text(encoding='utf-8-sig')
    text=re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/',lambda m:m[0] if m[0].startswith('"') else '',text)
    return json.loads(text)

def registered():return re.findall(r'ITEMS.register\("([a-z_]+)"',(JAVA/'item/ModItems.java').read_text(encoding='utf-8'))
def available_names():return sorted((set(registered())-{n for n in registered() if 'chefs_hat' in n or 'salt_lamp' in n or n=='ghost_charcoal'}-set(MERGES))|EXTRA)
def target(value):return MERGES.get(value.split(':')[1],NS+':'+value.split(':')[1]) if value.startswith(PREFIX) else canonical(value,ALIASES)
def recipe_sources():return {PREFIX+p.relative_to(DATA/'vintagedelight/recipes').as_posix().removesuffix('.json'):(p,source_json(p)) for p in sorted((DATA/'vintagedelight/recipes').rglob('*.json'))}
def campfire_routes():
    return [{'source':key,'inputs':sorted(Resolver().resolve(r['ingredient'])),'output':target(r['result']),'count':1,'original_ticks':r['cookingtime']} for key,(p,r) in recipe_sources().items() if r['type']=='minecraft:campfire_cooking']
def section(name):
    if name in FEASTS:return 'feasts'
    if name in ['pickle_soup','oatmeal','overnight_oats','cheese_pasta','ghostly_chili','pad_thai','stuffed_burrito','cheese_burger','deluxe_burger']:return 'hearty'
    if name in ['pb_j','cucumber_salad']:return 'light'
    if name in ['oatmeal_cookie','cheese_pizza_slice','meat_pizza_slice']:return 'desserts' if name=='oatmeal_cookie' else 'snacks'
    if any(v in name for v in ['bottle','granola','roasted_peanut','mason_jar']):return 'snacks'
    return 'staple'

class Resolver(Ingredients):
    TAGS={'forge:bread':'c:foods/bread','forge:dough':'c:foods/dough','forge:eggs':'c:eggs','forge:salad_ingredients':'c:foods/leafy_green','forge:crops/tomato':'c:crops/tomato','forge:crops/onion':'c:crops/onion','forge:cooked_beef':'c:foods/cooked_beef','forge:cooked_pork':'c:foods/cooked_pork','forge:cooked_chicken':'c:foods/cooked_chicken','forge:cooked_mutton':'c:foods/cooked_mutton','forge:ingots/iron':'c:ingots/iron','forge:glass':'minecraft:glass_blocks','forge:mushrooms':'c:mushrooms','forge:berries':'c:foods/berry'}
    def __init__(self):
        super().__init__(ALIASES)
        for namespace in ['forge','vintagedelight']:
            for p in (DATA/f'{namespace}/tags/items').rglob('*.json'):self.tags[namespace+':'+p.relative_to(DATA/f'{namespace}/tags/items').as_posix().removesuffix('.json')]=p
    def tag(self,key,trail=()):
        if key=='forge:glass':return {'minecraft:glass'}
        if key=='minecraft:wooden_slabs':return {'minecraft:'+n+'_slab' for n in ['oak','spruce','birch','jungle','acacia','dark_oak','mangrove','cherry','bamboo','pale_oak','crimson','warped']}
        if key=='forge:salt':return {PREFIX+'salt_dust'}
        if key=='forge:cheese':return {'cnk:cheese'}
        if key=='forge:chilipepper':return {'cnk:chili_pepper',PREFIX+'ghost_pepper'}
        if key=='forge:cooked_fishes':return super().tag('c:foods/cooked_cod',trail)|super().tag('c:foods/cooked_salmon',trail)
        if key in self.TAGS:return super().tag(self.TAGS[key],trail)|({PREFIX+'gearo_berry'} if key=='forge:berries' else set())
        return super().tag(key,trail)
    def resolve(self,value):return frozenset(target(v) for v in self.original(value))

def metadata():
    durations={'SHORT_DURATION':1200,'BRIEF_DURATION':600,'MEDIUM_DURATION':3600,'LONG_DURATION':6000,'EXTRA_LONG_DURATION':9600}
    effects={'DIG_SPEED':'haste','MOVEMENT_SPEED':'speed','DAMAGE_RESISTANCE':'resistance','DAMAGE_BOOST':'strength','GLOWING':'glowing','REGENERATION':'regeneration','ABSORPTION':'absorption','CONFUSION':'nausea'}
    definitions={}
    for key,body in re.findall(r'FoodProperties (\w+)\s*=\s*(.*?);',(JAVA/'item/ModFoods.java').read_text(encoding='utf-8'),re.S):
        n=int(re.search(r'\.nutrition\((\d+)\)',body)[1]);sat=float(re.search(r'\.saturationMod\(([\d.]+)f\)',body)[1])
        row={'food':{'nutrition':n,'saturation':round(2*n*sat,6),'can_always_eat':'.alwaysEat()' in body},'consumable':{'consume_seconds':.8 if '.fast()' in body else 1.6},'consumer':{}}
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
    for name,body in re.findall(r'ITEMS.register\("([a-z_]+)",(.*?);',(JAVA/'item/ModItems.java').read_text(encoding='utf-8'),re.S):
        m=re.search(r'ModFoods\.(\w+)',body);key=JARS.get(name,m[1] if m else None)
        row=deepcopy(definitions[key]) if key else {'consumer':{}}
        row.update(max_stack=16 if 'bowlFoodItem' in body or name in JARS or 'drinkItem' in body else 32 if 'bottleItem' in body else 1 if name=='salt_bucket' else 64,remainder='minecraft:bowl' if 'bowlFoodItem' in body else 'minecraft:glass_bottle' if 'bottleItem' in body or 'drinkItem' in body else NS+':mason_jar' if name in JARS else 'minecraft:bucket' if name=='salt_bucket' else None)
        if name=='nut_milk_bottle':
            row['consumer']['action']='milk_one';row['consumable'].update(animation='drink',sound='minecraft:entity.generic.drink',has_consume_particles=False)
        result[name]=row
    for name in EXTRA:result[name]={'consumer':{},'max_stack':1 if name=='fermenting_jar' else 64,'remainder':None}
    return result

def model(addon,identifier):
    if identifier.startswith('farmersdelight:'):
        from source_assets import model as fd_model
        fd_model(addon,identifier);return identifier.replace('farmersdelight:',NS+':')
    if not identifier.startswith(PREFIX):return identifier
    relative=identifier.split(':')[1];assert '..' not in relative
    value=source_json(ASSETS/f'models/{relative}.json')
    if 'parent' in value:value['parent']=model(addon,value['parent'])
    for key,v in value.get('textures',{}).items():
        if v.startswith(PREFIX):
            texture=v.split(':')[1];directory,filename=texture.split('/',1);sprite=f'{directory}/vintage/{filename}'
            destination=addon.rp/f'assets/{NS}/textures/{sprite}.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{texture}.png',destination);value['textures'][key]=NS+':'+sprite
        elif v.startswith('farmersdelight:'):
            from source_assets import copy_texture
            value['textures'][key]=copy_texture(addon,v)
    addon.json(f'assets/{NS}/models/vintage/{relative}.json',value,asset=True);return NS+':vintage/'+relative

def install(addon,book,report):
    from assembly import compile_mix
    from paper_recipes import unlock,item_definition
    from advancements import Predicates
    from camp_oven import register_page,prototype
    from recipe_compiler import compile_pot
    names=available_names();info=metadata();consumers={}
    station_assets(addon,book)
    languages={p.name:source_json(p) for p in (ASSETS/'lang').glob('*.json')}
    built={n:read_json(addon.rp/f'assets/{NS}/lang/{n}') if (addon.rp/f'assets/{NS}/lang/{n}').exists() else {} for n in languages}
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    import base64
    for index,row in enumerate(read_json(ROOT/'config/vintage-delight-vanilla-icons.json')):
        path=addon.rp/f'assets/{NS}/textures/book/vintage/{row["name"]}.png';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(base64.b64decode(row['base64']))
        image=Raster.open(path);Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(path);char=chr(0xf8f0+index)
        font['providers'].append({'type':'bitmap','file':f'{NS}:book/vintage/{row["name"]}.png','height':16,'ascent':15,'chars':[char]});built['en_us.json']['book.'+row['key']]=char
    for index,name in enumerate(['mason_jar']+[n for n in names if n!='mason_jar']):
        row=info[name];carrier='minecraft:poisonous_potato'
        components={'minecraft:item_name':{'translate':f'item.{NS}.{name}'},'minecraft:item_model':NS+':'+name,'minecraft:max_stack_size':row['max_stack'],'minecraft:custom_data':{NS:{'id':name},'cnk':{'ingredient':{'type':NS+'.'+name}},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if 'food' in row:components.update({'minecraft:food':row['food'],'minecraft:consumable':row['consumable']})
        else:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
        if row['remainder']:
            remainder={'id':row['remainder'],'count':1} if row['remainder'].startswith('minecraft:') else item_definition(addon,row['remainder'])
            components['minecraft:use_remainder']=remainder
        if row['consumer']:consumers[NS+':'+name]=row['consumer']
        if row['consumer'].get('nourishment_ticks'):
            seconds=row['consumer']['nourishment_ticks']//20;components['minecraft:lore']=[{'text':'','extra':[{'translate':f'effect.{NS}.nourishment'},{'text':f' ({seconds//60}:{seconds%60:02d})'}],'color':'blue','italic':False}]
        generic={'cucumber':'vegetable','ghost_pepper':'vegetable','peanut':'vegetable','gearo_berry':'fruit','nut_milk_bottle':'milk'}.get(name)
        if generic:components['minecraft:custom_data']['cnk']['ingredient']['generic']=[generic]
        if name in FEASTS:
            carrier='minecraft:player_head';components.update({k:v for k,v in prototype()['components'].items() if k in ['minecraft:profile','minecraft:tooltip_display','!minecraft:equippable']});components['minecraft:custom_data'][NS]['feast']=name
        if name.endswith('_seeds') or name=='peanut':
            seed=read_json(CNK/'cnk/data/cnk/loot_table/seeds/lettuce_seeds.json')['pools'][0]['entries'][0]['modifier'][0]['components']
            components['minecraft:use_effects']=seed['minecraft:use_effects']
            if name.endswith('_seeds'):
                components.update({k:seed[k] for k in ['minecraft:consumable','minecraft:food']});components.pop('!minecraft:food',None)
            else:
                # CNK starts seed targeting through item use, including at full hunger.
                components['minecraft:food']['can_always_eat']=True
            components.pop('!minecraft:consumable',None);components['minecraft:custom_data']['cnk']['seed']=True
        if name in WILD or name=='gearo_berry':carrier='minecraft:chiseled_bookshelf'
        if name=='fermenting_jar':
            carrier='minecraft:player_head';components.update({k:v for k,v in prototype()['components'].items() if k in ['minecraft:profile','minecraft:tooltip_display','!minecraft:equippable']})
        addon.json(f'data/{NS}/loot_table/food/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        converted=model(addon,PREFIX+'item/'+name)
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':converted}},asset=True)
        # Source block items use their actual inventory model; choose a texture only for the tiny book icon.
        path=ASSETS/f'textures/item/{name}.png'
        if not path.exists():
            textures=source_json(ASSETS/f'models/item/{name}.json').get('textures',{})
            path=ASSETS/f'textures/{next(iter(textures.values())).split(":")[1]}.png' if textures else next((ASSETS/'textures/block').glob(name+'*.png'))
        image=Raster.open(path);Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{name}.png')
        char=chr(0xf8a0+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','height':16,'ascent':15,'chars':[char]})
        for filename,lang in languages.items():
            label=lang.get('item.vintagedelight.'+name,lang.get('block.vintagedelight.'+name))
            if label:built[filename][f'item.{NS}.{name}']=label
        for crop in CROPS:
            label=languages['en_us.json'].get('block.vintagedelight.'+crop+'_crop')
            if label:built['en_us.json'][f'block.{NS}.{crop}s']=label
        built['en_us.json'][f'book.item.{NS}.{name}']=char;add_discovery(addon,NS+':'+name,carrier=carrier)
    for n,lang in built.items():write_json(addon.rp/f'assets/{NS}/lang/{n}',lang)
    write_json(font_path,font);book.added_icons.update(built['en_us.json']);book.food_filter.food.update(NS+':'+n for n in names)
    resolver=Resolver();mapper=Predicates(ALIASES,set(report['food_definitions'])|set(names));recipes=[];excluded=[];ferments=[]
    valid=set(names)|set(MERGES)
    def supported(value):
        if isinstance(value,str):return not ':' in value or value.split(':')[0] in ['minecraft','farmersdelight','vintagedelight'] and (not value.startswith(PREFIX) or value.split(':')[1] in valid)
        if isinstance(value,list):return all(supported(v) for v in value)
        if isinstance(value,dict):return all(supported(v) for k,v in value.items() if k!='tag')
        return True
    for identifier,(path,source) in recipe_sources().items():
        kind=source['type'];result=source.get('output',source.get('result'));first=result[0] if isinstance(result,list) else result
        original=first if isinstance(first,str) else first.get('item') if first else None
        if identifier in [PREFIX+'cheese_wheel_from_slices',PREFIX+'cutting/cheese_wheel_from_cutting',PREFIX+'bread_from_smelting',PREFIX+'bread_from_smoking'] or kind.startswith(('create:','immersiveengineering:')) or source.get('conditions') or not original or not supported(original) or not supported({k:v for k,v in source.items() if k not in ['type','tool']}) or original=='minecraft:slime_block':
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'optional_decoration_compat_or_non_cooking'});continue
        raw=source.get('ingredients')
        if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
        if any(v.startswith(PREFIX) and v.split(':')[1] not in valid for value in raw for v in resolver.original(value)):
            excluded.append({'source':path.relative_to(SOURCE).as_posix(),'reason':'optional_non_cooking_ingredient'});continue
        groups=[resolver.resolve(v) for v in raw];assert all(groups),identifier
        output=target(original);count=first.get('count',1) if isinstance(first,dict) else source.get('count',1);rid='vintage_delight/'+identifier.split(':')[1];category=section(original.split(':')[1])
        row={'source_recipe':identifier,'source_file':path.relative_to(SOURCE).as_posix(),'canonical_output':output,'ingredient_groups':[sorted(v) for v in groups],'quantity':count,'book_recipe':rid,'provenance':'source_after_canonical_mapping'}
        if kind in ['farmersdelight:cooking',PREFIX+'fermenting']:
            container=source.get('container',{}).get('item');container=target(container) if container else None
            row.update(station='fermenting_jar' if kind==PREFIX+'fermenting' else 'camp_oven',cooking_ticks=source.get('processingTime',source.get('cookingtime')),experience=source.get('experience',0),serving_container=container,distinct_slots=True)
            if kind==PREFIX+'fermenting':
                row['outputs']=[{'item':output,'count':count}]+([{'item':target(source['secondaryOutput']['item']),'count':source['secondaryOutput'].get('count',1)}] if 'secondaryOutput' in source else [])
                ferments.append(row.copy());register_page(addon,book,rid,output,groups,container,count,category,station='fermenting_jar')
            else:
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
            row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source={'criteria':criteria,'requirements':[list(criteria)]});report['paper_recipes']['implemented'].append(row.copy())
            if station=='crafting_table' and output.startswith(NS+':') and ('food' in info.get(output.split(':')[1],{}) or output.split(':')[1] in FEASTS):
                compile_mix(addon,rid,groups,output,count);book.register('assembly/'+rid,output,groups,'mixing_bowl',category,count,compress=True)
            if station=='campfire':
                page='pan/'+identifier.replace(':','/');book.register(page,output,groups,'pan',category,count);report['pan']['book']['pending']=[v for v in report['pan']['book']['pending'] if v['source_recipe']!=identifier];report['pan']['book']['pages'].append(page)
        recipes.append(row)
    rid='vintage_delight/cheese_curds_to_wheel';groups=[{NS+':cheese_curds'}]*4;output=NS+':cheese_wheel'
    row={'source_recipe':NS+':'+rid,'source_file':None,'canonical_output':output,'ingredient_groups':[sorted(g) for g in groups],'quantity':1,'station':'crafting_table','type':'minecraft:crafting_shapeless','recipe':NS+':paper/'+rid,'provenance':'source_four_curd_mold_yield_on_existing_assembly'}
    criterion={'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(NS+':cheese_curds')[0]]}}
    row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source={'criteria':{'has_curds':criterion,'has_the_recipe':{'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':row['recipe']}}},'requirements':[['has_curds','has_the_recipe']]});report['paper_recipes']['implemented'].append(row.copy());recipes.append(row)
    compile_mix(addon,rid,groups,output,1);book.register('assembly/'+rid,output,groups,'mixing_bowl','staple',1,compress=True)
    report['vintage_delight']={'available':names,'recipes':recipes,'consumers':consumers,'fermenting':ferments,'excluded_recipes':excluded,'items':[{'source':PREFIX+n,'target':MERGES.get(n,NS+':'+n) if n in valid else None,'status':'merged' if n in MERGES else 'implemented' if n in valid else 'omitted_optional_non_cooking'} for n in sorted(set(registered())|EXTRA)]}
    crops(addon);feasts(addon,report);wild_plants(addon,report)
    report['food_definitions']=sorted(set(report['food_definitions'])|set(names));report['summary']['food_definitions']=len(report['food_definitions']);report['summary']['vintage_delight_recipes']=len(recipes)
    report['vintage_delight']['adaptations']=['Reuse canonical cheese slice/wheel and dough. Four curds assemble into the existing wheel, matching the source mold yield without another mold station.','Harvest oat ears then use the source cutting recipe for raw oats and straw; repairs the unreachable ear/cutting path in the supplied source. Correct cucumber seed maturity to age seven and exclude optional magic-vine peanut drops.','Preserve eleven timed fermentation recipes, including both vinegar secondary outputs and recipe containers. Omit unrelated slime-block fermentation.','Reuse CNK crop growth, bonemeal, scythes, replanting and cleanup; retain four source crop identities and five Gearo berry stages. Source patches run only in new chunks.','Portable food jars and bottle portioning retain source recipes/remainders; decorative jar stacking, salt building pieces, chef hats, magic vines and optional mod integrations are omitted. Salt remains obtainable through source water-bucket smelting; no separate evaporator is needed.','Source vanilla effects and existing Nourishment retained; optional Comfort omitted. Existing six culinary sections and automatic Culinary Extravaganza catalog updated.']
    report['vintage_delight']['blocks']=[{'source':PREFIX+n,'status':'shared_crop_runtime' if n.removesuffix('_crop') in CROPS or n=='gearo_berry_bush' else 'shared_feast' if n in FEASTS or n=='cheese_wheel' else 'implemented_station_or_acquisition' if n in EXTRA else 'omitted_optional_non_cooking_or_redundant_station'} for n in re.findall(r'(?:BLOCKS.register|registerBlock)\("([a-z_]+)"',(JAVA/'block/ModBlocks.java').read_text(encoding='utf-8'))]
    notice='Vintage Delight by Ribs.\nSupplied source: full repos/VintageDelight-master\nLicense declared in original gradle.properties: mod_license=MIT license\nThe supplied tree contains no standalone LICENSE file; original license metadata is preserved here without inventing a copyright notice.\n'
    for pack in [addon.dp,addon.rp]:
        path=pack/'licenses/VintageDelight-source-notice.txt';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(notice,encoding='utf-8')
    addon.changes.append({'path':'tools/vintage_delight.py','kind':'vintage_delight_cooking_port','source':str(SOURCE.relative_to(ROOT)),'detail':' '.join(report['vintage_delight']['adaptations'])})
    addon.changes.append({'path':'assets/farmstead_feast/textures/book/stations/fermenting_jar.png','kind':'generated_station_art','source':'Original CNK pan/board/bowl drawings and actual Vintage Delight fermenting_jar texture; artwork/source/fermenting-jar.png generated with built-in imagegen.','detail':'Prompt: single squat square glass fermentation jar, pickled vegetables and liquid, wooden lid, isometric sepia pixel ink, transparent background, no labels/fire/steam. Imported with existing nearest-neighbor 64x64 original-palette pipeline.'})

def crops(addon):
    for name,(seed,maximum) in CROPS.items():
        for function in ['place','setup','tick','replace']:
            text=(addon.dp/f'data/{NS}/function/crops/onion/{function}.mcfunction').read_text(encoding='utf-8').replace('onion',name)
            addon.function(f'crops/{name}/{function}',text)
        mature={'type':'minecraft:entity_scores','entity':'this','scores':{'cnk.age':{'min':maximum}}}
        addon.json(f'data/{NS}/predicate/{name}_mature.json',mature)
        produce='oat' if name=='oat' else name
        entry=lambda item:{'type':'minecraft:loot_table','value':NS+':food/'+item}
        trial={'type':'minecraft:score','target':{'type':'minecraft:fixed','name':'$ff_crop_trials'},'score':'cnk.dummy','fallback':3}
        bonus=entry(seed);bonus['modifier']=[{'type':'minecraft:set_count','count':{'type':'minecraft:binomial','n':trial,'p':.5714286},'add':True}]
        table={'pools':[{'rolls':1,'entries':[{'type':'minecraft:alternatives','children':[dict(entry(produce),condition=NS+':'+name+'_mature'),entry(seed)]}]},{'rolls':1,'condition':NS+':'+name+'_mature','entries':[bonus]}]}
        if name=='oat':bonus['modifier']=[{'type':'minecraft:set_count','count':{'type':'minecraft:uniform','min':1,'max':2}}]
        addon.json(f'data/{NS}/loot_table/crops/{name}.json',table)
        addon.function(f'crops/{name}/break',[f'function {NS}:crops/fortune/prepare',f'loot spawn ~ ~0.5 ~ loot {NS}:crops/{name}','function cnk:crops/break/pumpkin'])
        hooks={'plant':f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"{seed}"}}}}] run return run function {NS}:crops/{name}/place','tick':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/tick','break':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/break','harvest':f'execute if entity @s[tag={NS}.{name}_crop] run return run function {NS}:crops/{name}/replace'}
        for hook,code in hooks.items():addon.function(f'crops/{name}_hooks/{hook}',code)
        for tag,hook in [('place_seed','plant'),('crops/base_pumpkin','tick'),('hit_crop','break'),('interact_crop','harvest'),('use_scythe','harvest')]:addon.tag('cnk','function','addons/'+tag,[f'{NS}:crops/{name}_hooks/{hook}'])
        addon.bridge('cleanup/crop/base_pumpkin.mcfunction',f'function {NS}:crops/{name}_hooks/break');addon.bridge('bone_meal_crop/switch.mcfunction',f'function {NS}:crops/{name}_hooks/tick')
        addon.tag('cnk','loot_table','grass_seeds',[NS+':food/'+seed])
        definition=read_json(CNK/'cnk/assets/cnk/items/lettuce_crop.json');definition['model']['cases'][0]['model']['model']=model(addon,PREFIX+'item/'+seed);definition['model']['fallback']['entries']=[]
        for age,row in source_json(ASSETS/f'blockstates/{name}_crop.json')['variants'].items():definition['model']['fallback']['entries'].append({'threshold':int(age.split('=')[1]),'model':{'type':'minecraft:model','model':model(addon,row['model'])}})
        addon.json(f'assets/{NS}/items/{name}_crop.json',definition,asset=True)

def feasts(addon,report):
    for name,part in FEASTS.items():
        variants=source_json(ASSETS/f'blockstates/{name}.json')['variants'];states={}
        for left in range(5):
            states[str(left)]={}
            for face in ['north','east','south','west']:
                key=f'bites={min(3,4-left)},facing={face}';value=variants[key];identifier=f'vintage/feasts/{name}/{left}/{face}'
                addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,value['model'])}},asset=True);states[str(left)][face]={'model':NS+':'+identifier,'yaw':value.get('y',0)}
        report['feasts']['definitions'].append({'source':name,'item':NS+':'+name,'pie':True,'servings':[NS+':'+part]*4,'containers':[None]*4,'leftovers':False,'models':states,'drops':{str(i):[NS+':'+name] if i==4 else [] for i in range(5)},'sneak_place':False})

def wild_plants(addon,report):
    wild=report['wild_plants']
    for name in sorted(WILD|{'gearo_berry'}):
        block='gearo_berry_bush' if name=='gearo_berry' else name;states={}
        for variant,row in source_json(ASSETS/f'blockstates/{block}.json')['variants'].items():
            identifier='vintage/plants/'+name+'/'+(variant.replace('=','_') or 'default');addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,row['model'])}},asset=True);states[variant]={'model':NS+':'+identifier}
        if name=='gearo_berry':report['colonies']['states'][name]={'variants':states}
        else:wild['states'][name]={'variants':states}
        report['crates']['available'].append(name)
        if name in WILD:
            def loot(value):
                if isinstance(value,list):return [loot(v) for v in value]
                if not isinstance(value,dict):return value
                if value.get('condition')=='minecraft:match_tool':return {'type':'minecraft:match_tool','predicate':{'items':'minecraft:shears'}}
                result={({'functions':'modifier','conditions':'condition','condition':'type','function':'type'}.get(k,k)):loot(v) for k,v in value.items()}
                if 'conditions' in value:
                    terms=loot(value['conditions']);result['condition']=terms[0] if len(terms)==1 else {'type':'minecraft:all_of','terms':terms}
                if value.get('type')=='minecraft:item' and value['name'].startswith(PREFIX):result.pop('name');result.update(type='minecraft:loot_table',value=NS+':food/'+value['name'].split(':')[1])
                return result
            addon.json(f'data/{NS}/loot_table/wild_plants/{name}.json',loot(source_json(DATA/f'vintagedelight/loot_tables/blocks/{name}.json')))
    for feature in ['patch_wild_cucumbers','patch_wild_ghost_peppers','patch_wild_oats','patch_wild_peanuts','patch_gearo_berry_bush']:
        definition=source_json(DATA/f'vintagedelight/worldgen/configured_feature/{feature}.json')
        code=json.dumps(definition).replace('vintagedelight:gearo_berry_bush','farmersdelight:gearo_berry').replace(PREFIX,'farmersdelight:').replace('minecraft:grass"','minecraft:short_grass"')
        wild['configured'][feature]=json.loads(code);wild['placed'][feature]=source_json(DATA/f'vintagedelight/worldgen/placed_feature/{feature}.json')
        name=feature.removeprefix('patch_');p=DATA/f'vintagedelight/forge/biome_modifier/{name}.json'
        rule=source_json(p);rule['allowed_biomes']=rule.get('allowed_biomes',rule.get('biomes'));rule['allowed_biomes']='#c:is_wet' if rule['allowed_biomes']=='#forge:is_wet' else rule['allowed_biomes'];wild['modifiers']['vintagedelight:'+name]=rule
    from wild_plants import common_biome_tags
    common_biome_tags(addon,wild['modifiers'])

def station_assets(addon,book):
    source=ROOT/'artwork/stations/fermenting_jar.png';destination=addon.rp/f'assets/{NS}/textures/book/stations/fermenting_jar.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,destination)
    image=Raster.open(source);width=max(x+1 for y in range(64) for x in range(64) if image.pixels[(y*64+x)*4+3])
    addon.json(f'assets/{NS}/font/fermenting_jar.json',{'providers':[{'type':'space','advances':{'\ue641':49-(round(width*48/64)+1)}},{'type':'bitmap','file':f'{NS}:book/stations/fermenting_jar.png','ascent':47,'height':48,'chars':['\ue640']},{'type':'reference','id':'cnk.book:base'}]},asset=True)
    path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(path);lang['book.cnk.fermenting_jar']='\ue640\ue641';lang['block.'+NS+'.fermenting_jar']='Fermenting Jar';write_json(path,lang);book.station_fonts['fermenting_jar']=NS+':fermenting_jar'
    addon.json(f'assets/{NS}/items/fermenting_jar_block.json',{'model':{'type':'minecraft:model','model':model(addon,PREFIX+'block/fermenting_jar')}},asset=True)
    gui={'providers':[{'type':'space','advances':{'\ue800':-8,'\ue801':-169}}]}
    source=Raster.open(ASSETS/'textures/gui/fermenting_jar_gui.png')
    def copy(dst,x,y,w,h,at_x,at_y):
        for row in range(h):
            start=((y+row)*source.size[0]+x)*4;out=((at_y+row)*dst.size[0]+at_x)*4;dst.pixels[out:out+w*4]=source.pixels[start:start+w*4]
    background=Image.new('RGBA',(176,166),(198,198,198,255));copy(background,0,0,176,166,0,0)
    for y in range(16,72):
        for x in range(7,169):
            at=(y*176+x)*4;background.pixels[at:at+4]=bytes((198,198,198,255))
    for old_x,old_y,new_x,new_y in [(25,26,25,17),(43,26,43,17),(61,26,61,17),(25,44,25,35),(43,44,43,35),(61,44,61,35),(81,26,97,53),(115,44,133,53),(133,44,115,53)]:copy(background,old_x,old_y,18,18,new_x,new_y)
    copy(background,84,44,24,18,88,26)
    for progress in range(25):
        image=Raster(background.size,bytearray(background.pixels))
        if progress:
            for y in range(18):
                for x in range(progress):
                    at=((12+y)*source.size[0]+176+x)*4
                    if source.pixels[at:at+4]==bytes((255,255,255,255)):
                        dst=((26+y)*176+88+x)*4;image.pixels[dst:dst+4]=source.pixels[at:at+4]
        name=f'gui/fermenting_jar/{progress}.png';image.save(addon.rp/f'assets/{NS}/textures/{name}');gui['providers'].append({'type':'bitmap','file':f'{NS}:{name}','height':166,'ascent':13,'chars':[chr(0xe810+progress)]})
    addon.json(f'assets/{NS}/font/fermenting_jar_gui.json',gui,asset=True)
    addon.changes.append({'path':f'assets/{NS}/textures/gui/fermenting_jar','kind':'fermenting_gui_alignment','source':'Original Vintage Delight GUI static and white progress arrows.','detail':'Crop the white arrow at source y12 and alpha-compose at x88/y26 so every progress pixel overlays the static arrow. Fermentation cookbook pages preserve all six physical inputs and separate serving container using the existing six-slot layout.'})
