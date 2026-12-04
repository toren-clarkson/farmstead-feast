"""Source Nether's Delight cooking content on the existing CNK/FSF systems."""
from copy import deepcopy
import re
import shutil
from catalog import ROOT,NS,read_json,write_json
from food_content import add_discovery
from ingredients import ingredient_pattern
from png_image import Raster,Image

SOURCE=ROOT/'full repos/NethersDelight_Forge'
ASSETS=SOURCE/'src/main/resources/assets/nethersdelight'
JAVA=SOURCE/'src/main/java/umpaz/nethersdelight'
PREFIX='nethersdelight:'
MERGES={'blackstone_stove':'cnk:stove','blackstone_furnace':'minecraft:furnace',
        'nether_brick_smoker':'minecraft:smoker','blackstone_blast_furnace':'minecraft:blast_furnace',
        **{metal+'_machete':'cnk:'+metal+'_knife' for metal in ['iron','diamond','netherite','golden']}}
OMITTED={'crimson_fungus_colony','warped_fungus_colony','soul_compost','rich_soul_soil',
         'mimicarnation','hoglin_trophy','propelplant_torch'}


def registered():
    return re.findall(r'ITEMS.register\("([a-z_]+)"',(JAVA/'common/registry/NDItems.java').read_text())


def model(addon,identifier):
    if not identifier.startswith(PREFIX):return identifier
    name=identifier.split(':',1)[1]
    if '..' in name or name.startswith('/'):raise ValueError('Invalid source asset identifier: '+identifier)
    data=read_json(ASSETS/f'models/{name}.json')
    if 'parent' in data:data['parent']=model(addon,data['parent'])
    for key,value in data.get('textures',{}).items():
        if not value.startswith(PREFIX):continue
        relative=value.split(':',1)[1]
        if '..' in relative or relative.startswith('/'):raise ValueError('Invalid source texture: '+value)
        dest=addon.rp/f'assets/{NS}/textures/{relative}.png';dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ASSETS/f'textures/{relative}.png',dest)
        data['textures'][key]=NS+':'+relative
    addon.json(f'assets/{NS}/models/{name}.json',data,asset=True)
    return NS+':'+name


def metadata():
    result={}
    text=(JAVA/'common/utility/NDFoods.java').read_text()
    effects={'FIRE_RESISTANCE':'fire_resistance','BLINDNESS':'blindness','CONFUSION':'nausea','POISON':'poison'}
    for name,body in re.findall(r'FoodProperties (\w+) = (.*?);',text,re.S):
        n=int(re.search(r'\.nutrition\((\d+)\)',body)[1]);sat=float(re.search(r'\.saturationMod\(([\d.]+)f\)',body)[1])
        food={'nutrition':n,'saturation':round(2*n*sat,6),'can_always_eat':False}
        consume={'consume_seconds':.8 if '.fast()' in body else 1.6}
        actions=[];consumer={'nourishment_ticks':0}
        for vanilla,custom,ticks,amp,chance in re.findall(r'MobEffectInstance\((?:MobEffects\.(\w+)|ModEffects\.(\w+)\.get\(\)), (\d+), (\d+)\), ([\d.]+)F',body):
            if vanilla:actions.append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effects[vanilla],'duration':int(ticks),'amplifier':int(amp)}],'probability':float(chance)})
            elif custom=='NOURISHMENT':consumer['nourishment_ticks']=int(ticks)
        if actions:consume['on_consume_effects']=actions
        result[name.lower()]={'food':food,'consumable':consume,'consumer':consumer}
    result['magma_gelatin']['consumer']['fire_ticks']=1200
    return result


def install(addon,book,report):
    names=sorted(set(registered())-set(MERGES)-OMITTED);foods=metadata();consumers={}
    lang_path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(lang_path)
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    import base64
    for index,row in enumerate(read_json(ROOT/'config/nethers-delight-vanilla-icons.json')):
        path=addon.rp/f'assets/{NS}/textures/book/nethers_delight/{row["name"]}.png';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(base64.b64decode(row['base64']));image=Raster.open(path)
        Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(path)
        char=chr(0xf500+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/nethers_delight/{row["name"]}.png','height':16,'ascent':15,'chars':[char]})
        lang['book.'+row['key']]=char
    for index,name in enumerate(names):
        components={'minecraft:item_name':{'translate':f'item.{NS}.{name}'},'minecraft:item_model':NS+':'+name,
            'minecraft:custom_data':{NS:{'id':name},'cnk':{'ingredient':{'type':NS+'.'+name}},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if name in foods:
            info=foods[name];components.update({'minecraft:food':info['food'],'minecraft:consumable':info['consumable']})
            if any(info['consumer'].values()):consumers[NS+':'+name]=info['consumer']
        else:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
        remainder='minecraft:bowl' if name.startswith('plate_of_') or name in {'grilled_strider','warped_moldy_meat','strider_moss_stew'} else 'minecraft:blaze_rod' if name=='nether_skewer' else 'minecraft:bucket' if name=='magma_gelatin' else None
        if remainder:
            components['minecraft:use_remainder']={'id':remainder,'count':1}
            components['minecraft:max_stack_size']=1 if name=='magma_gelatin' else 64 if name=='nether_skewer' else 16
        if name in {'raw_stuffed_hoglin','stuffed_hoglin'}:components['minecraft:max_stack_size']=1
        if name in {'strider_slice','ground_strider'}:components['minecraft:damage_resistant']={'types':'#minecraft:is_fire'}
        if name in {'hoglin_loin','strider_slice','ground_strider'}:components['minecraft:custom_data']['cnk']['ingredient']['generic']=['meat']
        if name=='magma_gelatin':components['minecraft:consumable'].update(animation='drink',sound='minecraft:item.honey_bottle.drink',has_consume_particles=False)
        carrier='minecraft:poisonous_potato'
        if name=='propelplant_cane':carrier='minecraft:brown_mushroom'
        if name=='stuffed_hoglin':
            carrier='minecraft:player_head';components.update({'minecraft:profile':{'texture':'cnk:block/transparent_head'},'minecraft:tooltip_display':{'hidden_components':['minecraft:profile']},'!minecraft:equippable':{}})
            components['minecraft:custom_data'][NS]['feast']='stuffed_hoglin'
        addon.json(f'data/{NS}/loot_table/food/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':model(addon,PREFIX+'item/'+name)}},asset=True)
        texture_name=read_json(ASSETS/f'models/item/{name}.json')['textures']['layer0'].split(':')[1]
        texture=Raster.open(ASSETS/f'textures/{texture_name}.png')
        Image.alpha_composite(Image.new('RGBA',texture.size,(0,0,0,1)),texture).save(addon.rp/f'assets/{NS}/textures/book/{name}.png')
        char=chr(0xf400+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','height':16,'ascent':15,'chars':[char]})
        lang[f'item.{NS}.{name}']=' '.join(n.capitalize() if n!='of' else n for n in name.split('_'))
        lang[f'book.item.{NS}.{name}']=char
        add_discovery(addon,NS+':'+name,carrier=carrier)
    write_json(lang_path,lang);write_json(font_path,font);book.added_icons.update(lang);book.food_filter.food.update(NS+':'+n for n in names)
    rows=[]
    def recipe(name,output,inputs,station,*,count=1,ticks=200,xp=0,container=None,pattern=None,keys=None,unlock=None):
        from assembly import compile_mix
        from recipe_compiler import compile_pot
        from camp_oven import register_page
        groups=[{NS+':'+v if ':' not in v else v} if isinstance(v,str) else set(v) for v in inputs]
        output=NS+':'+output if ':' not in output else output
        rid='nethers_delight/'+name
        row={'source_recipe':PREFIX+name,'canonical_output':output,'ingredient_groups':[sorted(g) for g in groups],
             'quantity':count,'station':station,'provenance':'source_exact_after_canonical_mapping','book_recipe':rid}
        if station=='cutting_board':
            entry={'type':'minecraft:item','name':output} if output.startswith('minecraft:') else {'type':'minecraft:loot_table','value':output.split(':')[0]+':food/'+output.split(':')[1]}
            entry['modifier']=[{'type':'minecraft:set_count','count':count}]
            addon.json(f'data/{NS}/loot_table/recipe_drops/{rid}.json',{'pools':[{'rolls':1,'entries':[entry]}]})
            addon.function(f'recipes/{rid}/cut',[f'loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{rid}','function cnk:cutting_board/cut/finish'])
            addon.function(f'recipes/{rid}/check',[f'execute if data storage cnk:temp cutting_board.item{ingredient_pattern(next(iter(groups[0])))} run return run function {NS}:recipes/{rid}/cut'])
            addon.tag('cnk','function','addons/recipes/cutting_board',[NS+':recipes/'+rid+'/check'])
            book.register(rid,output,groups,station,'staple',count)
        elif station=='camp_oven':
            row.update(cooking_ticks=ticks,experience=xp,serving_container=container,distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy())
            register_page(addon,book,rid,output,groups,container,count,'hearty')
            compile_pot(addon,rid,groups+([{container}] if container else []),output.split(':')[0]+':food/'+output.split(':')[1],count,ticks,serving_container=container)
        else:
            row.update(recipe=NS+':paper/'+rid,type='minecraft:'+station,cooking_ticks=ticks,experience=xp)
            if pattern:row.update(pattern=pattern,keys={k:[NS+':'+v if ':' not in v else v] if isinstance(v,str) else sorted(v) for k,v in keys.items()})
            target=unlock or next(iter(groups[0]));namespace,item=target.split(':')
            predicate={'items':target} if namespace=='minecraft' else {'items':'minecraft:poisonous_potato','predicates':{'minecraft:custom_data':{NS:{'id':item}}}}
            criteria={'has_ingredient':{'trigger':'minecraft:inventory_changed','conditions':{'items':[predicate]}},'has_the_recipe':{'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':row['recipe']}}}
            row['discovery']={'criteria':criteria,'requirements':[['has_ingredient','has_the_recipe']]}
            advancement=deepcopy(row['discovery']);advancement['criteria']['has_the_recipe']={'trigger':'minecraft:impossible'};advancement['parent']='minecraft:recipes/root'
            addon.json(f'data/{NS}/advancement/recipes/paper/{rid}.json',advancement)
            report['paper_recipes']['implemented'].append(row.copy())
        rows.append(row)
    raw={NS+':strider_slice',NS+':ground_strider'}
    recipe('warped_moldy_meat','warped_moldy_meat',['minecraft:warped_roots']*2+['hoglin_sirloin','minecraft:bowl'],'crafting_shapeless',unlock=NS+':hoglin_sirloin')
    recipe('nether_skewer','nether_skewer',['propelpearl',raw,'minecraft:blaze_rod'],'crafting_shaped',pattern=['ps','b '],keys={'p':'propelpearl','s':raw,'b':'minecraft:blaze_rod'})
    keys={'w':'minecraft:warped_roots','f':'minecraft:crimson_fungus','c':'minecraft:crimson_roots','l':'hoglin_loin','#':'hoglin_hide','h':NS+':ham','s':NS+':nether_salad'}
    recipe('raw_stuffed_hoglin','raw_stuffed_hoglin',[keys[c] for line in ['wfc','l#l','hsh'] for c in line],'crafting_shaped',pattern=['wfc','l#l','hsh'],keys=keys,unlock=NS+':hoglin_hide')
    for suffix,station,ticks in [('', 'smelting',200),('_from_campfire_cooking','campfire_cooking',600),('_from_smoking','smoking',100)]:
        recipe('hoglin_sirloin'+suffix,'hoglin_sirloin',['hoglin_loin'],station,ticks=ticks,xp=.35)
    recipe('stuffed_hoglin','stuffed_hoglin',[NS+':nether_salad','raw_stuffed_hoglin',NS+':nether_salad'],'camp_oven',ticks=400,xp=2)
    recipe('grilled_strider','grilled_strider',[raw,'minecraft:warped_fungus','minecraft:crimson_fungus','minecraft:warped_roots','minecraft:crimson_roots'],'camp_oven',xp=1,container='minecraft:bowl')
    recipe('magma_gelatin','magma_gelatin',['minecraft:magma_cream']*3+['propelpearl'],'camp_oven',xp=1,container='minecraft:lava_bucket')
    recipe('strider_moss_stew','strider_moss_stew',['minecraft:warped_fungus','minecraft:crimson_fungus','minecraft:crimson_roots','minecraft:warped_fungus',raw],'camp_oven',xp=1,container='minecraft:bowl')
    recipe('cutting/ground_strider','ground_strider',['strider_slice'],'cutting_board',count=2)
    recipe('cutting/hoglin_hide','minecraft:leather',['hoglin_hide'],'cutting_board',count=4)
    feast(addon,report)
    propelplants(addon,report)
    loot(addon)
    report['nethers_delight']={'available':names,'consumers':consumers,'recipes':rows,
        'items':[{'source':PREFIX+n,'target':MERGES.get(n,NS+':'+n),'status':'omitted_optional_nonculinary' if n in OMITTED else 'merged' if n in MERGES else 'implemented'} for n in registered()],
        'adaptations':['Use canonical knives and cookware; omit cosmetic tool/station recipes and recycling duplicates.',
            'Propelpearls use source piglin bartering. Propelplants generate in Crimson Forests and grow renewable pearls; explosive behavior, projectiles, decorative trophies and unrelated cultivation are omitted.',
            'Optional Comfort buff is omitted. Vanilla food effects, fire immunity of raw strider items, magma ignition and existing Nourishment remain.',
            'The two-part hoglin artwork is combined and uniformly reduced to fit the existing single-block feast carrier; all 11 preparation/serving stages remain.']}
    report['food_definitions']=sorted(set(report['food_definitions'])|set(names));report['summary']['food_definitions']=len(report['food_definitions'])
    report['summary']['nethers_delight_recipes']=len(rows)
    addon.changes.append({'path':'tools/nethers_delight.py','kind':'nethers_delight_cooking_port','source':str(SOURCE.relative_to(ROOT)),
        'detail':'Original NDRecipes/NDFoods/NDItems, source bartering and hunting loot, original model/texture pixels and NDLang generated English names. Existing station/discovery/feast engines; exact authored adaptations and excluded optional content are enumerated in nethers_delight report. Whole hoglin model halves combined and scaled 0.5 around one carrier; no new furniture or combat engine.'})


def feast(addon,report):
    variants=read_json(ASSETS/'blockstates/stuffed_hoglin.json')['variants'];states={}
    for remaining in range(12):
        elements=[];textures={}
        for part,offset in [('head',0),('foot',16)]:
            source=variants[f'facing=south,servings={remaining},part={part}']['model']
            converted=model(addon,source)
            data=read_json(addon.rp/f'assets/{NS}/models/{converted.split(":")[1]}.json')
            textures.update(data['textures'])
            for element in data['elements']:
                element=deepcopy(element)
                for field in ['from','to']:
                    element[field]=[4+element[field][0]*.5,element[field][1]*.5,(element[field][2]+offset)*.5]
                if 'rotation' in element:
                    origin=element['rotation']['origin'];element['rotation']['origin']=[4+origin[0]*.5,origin[1]*.5,(origin[2]+offset)*.5]
                elements.append(element)
        name=f'nethers_delight/stuffed_hoglin/{remaining}'
        addon.json(f'assets/{NS}/models/{name}.json',{'parent':'minecraft:block/block','textures':textures,'elements':elements},asset=True)
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':NS+':'+name}},asset=True)
        states[str(remaining)]={face:{'model':NS+':'+name,'yaw':yaw} for face,yaw in [('south',0),('west',90),('north',180),('east',270)]}
    servings=[NS+':plate_of_stuffed_hoglin_roast']*4+[NS+':plate_of_stuffed_hoglin_ham']*4+[NS+':plate_of_stuffed_hoglin_snout']+[NS+':hoglin_ear']*2
    report['feasts']['definitions'].append({'source':'stuffed_hoglin','item':NS+':stuffed_hoglin','pie':False,'servings':servings,'containers':['minecraft:bowl']*9+[None]*2,
        'knife_steps':2,'leftovers':True,'models':states,'drops':{str(i):[NS+':stuffed_hoglin'] if i==11 else ['minecraft:bone']*2 for i in range(12)},'sneak_place':False})


def loot(addon):
    # Migrate original 1.20 loot syntax; keep native enchantment/count rolls.
    knife={'type':'minecraft:entity_properties','entity':'attacker','predicate':{'minecraft:equipment':{'mainhand':{'predicates':{'minecraft:custom_data':{'cnk':{'knife':True}}}}}}}
    def convert(value):
        if isinstance(value,list):return [convert(v) for v in value]
        if not isinstance(value,dict):return value
        if value.get('type')=='minecraft:item' and value.get('name','').startswith(PREFIX):
            result={k:convert(v) for k,v in value.items() if k not in {'type','name','functions'}}
            result.update(type='minecraft:loot_table',value=NS+':food/'+value['name'].split(':')[1])
            modifiers=[v for v in value.get('functions',[]) if v.get('function')!='minecraft:furnace_smelt']
            if modifiers:result['modifier']=convert(modifiers)
            if value['name']==PREFIX+'hoglin_loin':
                burning={'type':'minecraft:entity_properties','entity':'this','predicate':{'minecraft:flags':{'is_on_fire':True}}}
                child={k:deepcopy(v) for k,v in result.items() if k!='modifier'}
                return {'type':'minecraft:alternatives','modifier':result.get('modifier',[]),'children':[
                    {**child,'value':NS+':food/hoglin_sirloin','condition':burning},child]}
            return result
        if value.get('condition')=='minecraft:entity_properties' and value.get('entity')=='killer':return deepcopy(knife)
        result={}
        for key,part in value.items():
            if key in {'function','condition'}:result['type']=part
            elif key=='functions':result['modifier']=convert(part)
            elif key=='conditions':result['condition']=convert(part[0]) if len(part)==1 else {'type':'minecraft:all_of','terms':convert(part)}
            elif key=='flags':result['minecraft:flags']=convert(part)
            else:result[key]=convert(part)
        if result.get('type')=='minecraft:looting_enchant':
            result.update(type='minecraft:enchanted_count_increase',enchantment='minecraft:looting')
            result['count']['type']='minecraft:uniform'
        return result
    resources=SOURCE/'src/main/resources/data/minecraft/loot_tables'
    for mob in ['hoglin','strider']:
        table=convert(read_json(resources/f'entities/{mob}.json'))
        if mob=='hoglin':table['pools'].append({'rolls':1,'condition':deepcopy(knife),'entries':[{'type':'minecraft:loot_table','value':NS+':food/hoglin_hide'}]})
        addon.json(f'data/minecraft/loot_table/entities/{mob}.json',table)
    addon.json('data/minecraft/loot_table/gameplay/piglin_bartering.json',convert(read_json(resources/'gameplay/piglin_bartering.json')))


def propelplants(addon,report):
    states={}
    for key,row in read_json(ASSETS/'blockstates/propelplant_cane.json')['variants'].items():
        name=row['model'].split(':',1)[1]
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':model(addon,row['model'])}},asset=True)
        states[key]={'model':NS+':'+name}
    wild=report['wild_plants'];wild['states']['propelplant_cane']={'variants':states};wild['available'].append('propelplant_cane');report['crates']['available'].append('propelplant_cane')
    wild['configured']['propelplant_patch']={'type':'nethersdelight:propelplant','config':{}}
    wild['placed']['propelplant_patch']={'placement':[{'type':'minecraft:count','count':8},{'type':'minecraft:height_range','height':{'type':'minecraft:uniform','min_inclusive':{'above_bottom':0},'max_inclusive':{'below_top':0}}}]}
    wild['modifiers']['nethersdelight:propelplant_patch']={'features':'nethersdelight:propelplant_patch','allowed_biomes':'minecraft:crimson_forest'}
