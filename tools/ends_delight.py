"""End's Delight source cooking content on the existing CNK/FSF stations."""
from copy import deepcopy
import re,shutil
from catalog import ROOT,FD,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients,ingredient_pattern
from food_content import add_discovery
from png_image import Raster,Image

SOURCE=ROOT/'full repos/End-s-Delight'
JAVA=SOURCE/'src/main/java/cn/foggyhillside/ends_delight'
ASSETS=SOURCE/'src/main/resources/assets/ends_delight'
PREFIX='ends_delight:'
ALIASES=inventory()['merges']
MERGES={'end_stove':'cnk:stove','end_stone_knife':'cnk:stone_knife','purpur_knife':'cnk:stone_knife','dragon_egg_shell_knife':'cnk:diamond_knife','dragon_tooth_knife':'cnk:netherite_knife'}
OMITTED={'chorus_fruit_crate'}
FEASTS={'chorus_fruit_pie':('chorus_fruit_pie_slice',4,True),'steamed_dragon_egg_block':('steamed_dragon_egg',4,False),'dragon_meat_stew_block':('dragon_meat_stew',4,False),'grilled_shulker_block':('grilled_shulker',4,False),'dragon_leg_with_sauce_block':('dragon_leg_with_sauce',6,False)}
RAW_MEAT={'shulker_meat','shulker_meat_slice','dragon_leg','raw_dragon_meat','raw_dragon_meat_cuts','raw_ender_mite_meat','enderman_gristle'}
SECTIONS={**dict.fromkeys(['ender_pearl_grain','chorus_fruit_grain','chorus_succulent','dried_chorus_flower','dragon_tooth','non_hatchable_dragon_egg','half_dragon_egg_shell','liquid_dragon_egg','fried_dragon_egg','shulker_meat','shulker_meat_slice','roasted_shulker_meat','roasted_shulker_meat_slice','dragon_leg','smoked_dragon_leg','raw_dragon_meat','roasted_dragon_meat','raw_dragon_meat_cuts','roasted_dragon_meat_cuts','raw_ender_mite_meat','dried_endermite_meat','enderman_gristle','chorus_sauce','shulker_omelette_mixture','shulker_omelette','raw_ender_sausage','ender_sausage'],'staple'),
    **dict.fromkeys(['chorus_fruit_wine','chorus_fruit_milk_tea','bubble_tea','dragon_breath_soda','chorus_flower_tea','end_barbecue_stick'],'snacks'),
    **dict.fromkeys(['end_mixed_salad','assorted_salad'],'light'),
    **dict.fromkeys(['ender_bamboo_rice','ender_congee','dragon_breath_and_chorus_soup','shulker_soup','ender_noodle','enderman_gristle_stew','stir_fried_shulker_meat','roasted_dragon_steak','dragon_leg_with_sauce','steamed_dragon_egg','dragon_meat_stew','grilled_shulker'],'hearty'),
    **dict.fromkeys(['stuffed_rice_cake','chorus_flower_pie','chorus_cookie','chorus_fruit_popsicle','chorus_fruit_pie_slice','chorus_fruit_pie'],'desserts'),
    **dict.fromkeys(set(FEASTS)-{'chorus_fruit_pie'},'feasts')}

def registered():return re.findall(r'ITEMS.register\("([a-z_]+)"',(JAVA/'registry/ModItems.java').read_text(encoding='utf-8'))
def available_names():return sorted(set(registered())-set(MERGES)-OMITTED)
def target(identifier):return MERGES.get(identifier.split(':')[1],NS+':'+identifier.split(':')[1]) if identifier.startswith(PREFIX) else canonical(identifier,ALIASES)
def recipe_sources():return {PREFIX+p.relative_to(SOURCE/'src/main/resources/data/ends_delight/recipe').as_posix().removesuffix('.json'):(p,read_json(p)) for p in sorted((SOURCE/'src/main/resources/data/ends_delight/recipe').rglob('*.json'))}

class Resolver(Ingredients):
    def __init__(self,aliases):
        super().__init__(aliases)
        for p in (SOURCE/'src/main/resources/data').rglob('*.json'):
            rel=p.relative_to(SOURCE/'src/main/resources/data').parts
            if len(rel)>3 and rel[1:3]==('tags','item'):self.tags[rel[0]+':'+('/'.join(rel[3:])).removesuffix('.json')]=p
    def resolve(self,value):return frozenset(target(v) for v in self.original(value))

def ticks(value):
    if not re.fullmatch(r'\d+(?:\s*\*\s*\d+)*',value):raise ValueError(value)
    result=1
    for v in value.split('*'):result*=int(v)
    return result

def metadata():
    definitions={}
    effect_names={'DAMAGE_BOOST':'strength','DAMAGE_RESISTANCE':'resistance','MOVEMENT_SPEED':'speed','HEALTH_BOOST':'health_boost','REGENERATION':'regeneration','LEVITATION':'levitation','ABSORPTION':'absorption','BLINDNESS':'blindness'}
    food_text=(JAVA/'FoodList.java').read_text(encoding='utf-8')
    for name,body in re.findall(r'FoodProperties (\w+) = (.*?);',food_text,re.S):
        n=re.search(r'\.nutrition\((\d+)\)',body);s=re.search(r'\.saturationModifier\(([\d.]+)F\)',body)
        food={'nutrition':int(n[1]) if n else 0,'saturation':round(2*int(n[1])*float(s[1]),6) if n else 0,'can_always_eat':'.alwaysEdible()' in body}
        actions=[];consumer={}
        for owner,effect,duration,amp,chance in re.findall(r'new MobEffectInstance\((MobEffects|ModEffects)\.(\w+),\s*([\d *]+),\s*(\d+)\),\s*([\d.]+)F?',body):
            if owner=='ModEffects':
                if effect=='NOURISHMENT':consumer['nourishment_ticks']=ticks(duration)
                elif effect!='COMFORT':raise ValueError(effect)
            else:actions.append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effect_names[effect],'duration':ticks(duration),'amplifier':int(amp)}],'probability':float(chance)})
        definitions[name]={'food':food,'consumable':{'consume_seconds':.8 if '.fast()' in body else 1.6},'consumer':consumer}
        if actions:definitions[name]['consumable']['on_consume_effects']=actions
    fd=(FD/'src/main/java/vectorwing/farmersdelight/common/FoodValues.java').read_text(encoding='utf-8')
    pie=re.search(r'FoodProperties PIE_SLICE = (.*?);',fd,re.S)[1];n=int(re.search(r'\.nutrition\((\d+)\)',pie)[1]);s=float(re.search(r'\.saturationModifier\(([\d.]+)[fF]\)',pie)[1])
    definitions['PIE_SLICE']={'food':{'nutrition':n,'saturation':2*n*s,'can_always_eat':False},'consumable':{'consume_seconds':.8,'on_consume_effects':[{'type':'minecraft:apply_effects','effects':[{'id':'minecraft:speed','duration':600,'amplifier':0,'show_particles':False,'show_icon':False}],'probability':1}]},'consumer':{}}
    result={}
    for name,body in re.findall(r'ITEMS.register\("([a-z_]+)",(.*?);',(JAVA/'registry/ModItems.java').read_text(encoding='utf-8'),re.S):
        match=re.search(r'\.food\((?:FoodList|FoodValues)\.(\w+)\)',body)
        row=deepcopy(definitions[match[1]]) if match else {'consumer':{}}
        r=re.search(r'\.craftRemainder\(Items\.(\w+)\)',body);stack=re.search(r'\.stacksTo\((\d+)\)',body)
        row.update(remainder='minecraft:'+r[1].lower() if r else None,max_stack=int(stack[1]) if stack else 64)
        if 'Drinkable' in body or any(v in body for v in ['BubbleTeaItem','ChorusFruitWineItem','ChorusFlowerTeaItem']):row['consumable'].update(animation='drink',sound='minecraft:entity.generic.drink',has_consume_particles=False)
        if name=='chorus_fruit_wine':row['consumer']['action']='harmful_one'
        if name=='chorus_fruit_popsicle':row['consumer']['extinguish']=True
        if name=='chorus_flower_tea':row.setdefault('consumable',{}).setdefault('on_consume_effects',[]).append({'type':'minecraft:remove_effects','effects':['minecraft:levitation']})
        result[name]=row
    return result

def model(addon,identifier):
    if identifier.startswith('farmersdelight:'):
        from source_assets import model as fd_model
        fd_model(addon,identifier)
        return identifier.replace('farmersdelight:',NS+':')
    if not identifier.startswith(PREFIX):return identifier
    name=identifier.split(':')[1]
    if '..' in name or name.startswith('/'):raise ValueError(identifier)
    data=read_json(ASSETS/f'models/{name}.json')
    if 'parent' in data:data['parent']=model(addon,data['parent'])
    for k,v in data.get('textures',{}).items():
        if v.startswith(PREFIX):
            tex=v.split(':')[1];dest=addon.rp/f'assets/{NS}/textures/{tex}.png';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{tex}.png',dest);data['textures'][k]=NS+':'+tex
    for k,v in data.get('textures',{}).items():
        if v.startswith('farmersdelight:'):
            texture=v.split(':',1)[1];source=FD/f'src/main/resources/assets/farmersdelight/textures/{texture}.png'
            dest=addon.rp/f'assets/{NS}/textures/{texture}.png';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);data['textures'][k]=NS+':'+texture
    addon.json(f'assets/{NS}/models/{name}.json',data,asset=True)
    return NS+':'+name

def campfire_routes():
    resolver=Resolver(ALIASES)
    return [{'source':rid,'inputs':sorted(resolver.resolve(r['ingredient'])),'output':target(r['result']['id']),'count':r['result'].get('count',1),'original_ticks':r['cookingtime']} for rid,(p,r) in recipe_sources().items() if r['type']=='minecraft:campfire_cooking']

def install(addon,book,report):
    from assembly import compile_mix
    from recipe_compiler import compile_pot
    from camp_oven import register_page
    from paper_recipes import unlock
    from advancements import Predicates
    names=available_names();info=metadata();consumers={};font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    languages={p.name:read_json(p) for p in (ASSETS/'lang').glob('*.json')}
    built={f:read_json(addon.rp/f'assets/{NS}/lang/{f}') if (addon.rp/f'assets/{NS}/lang/{f}').exists() else {} for f in languages}
    import base64
    for index,row in enumerate(read_json(ROOT/'config/ends-delight-vanilla-icons.json')):
        path=addon.rp/f'assets/{NS}/textures/book/ends_delight/{row["name"]}.png';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(base64.b64decode(row['base64']))
        image=Raster.open(path);Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(path)
        char=chr(0xf800+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/ends_delight/{row["name"]}.png','height':16,'ascent':15,'chars':[char]});built['en_us.json']['book.'+row['key']]=char
    for index,name in enumerate(names):
        row=info[name];components={'minecraft:item_name':{'translate':f'item.{NS}.{name}'},'minecraft:item_model':NS+':'+name,'minecraft:custom_data':{NS:{'id':name},'cnk':{'ingredient':{'type':NS+'.'+name}},'smithed':{'ignore':{'functionality':True,'crafting':True}}},'minecraft:max_stack_size':row['max_stack']}
        if 'food' in row:components.update({'minecraft:food':row['food'],'minecraft:consumable':row['consumable']})
        else:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
        if row['remainder']:components['minecraft:use_remainder']={'id':row['remainder'],'count':1}
        if row['consumer']:consumers[NS+':'+name]=row['consumer']
        if row['consumer'].get('nourishment_ticks'):
            seconds=row['consumer']['nourishment_ticks']//20
            components['minecraft:lore']=[{'text':'','extra':[{'translate':f'effect.{NS}.nourishment'},{'text':f' ({seconds//60}:{seconds%60:02d})'}],'color':'blue','italic':False}]
        if name in RAW_MEAT:components['minecraft:custom_data']['cnk']['ingredient']['generic']=['meat']
        if name=='chorus_succulent':components['minecraft:custom_data']['cnk']['ingredient']['generic']=['vegetable']
        carrier='minecraft:poisonous_potato'
        if name in FEASTS:
            carrier='minecraft:player_head';components.update({'minecraft:profile':{'texture':'cnk:block/transparent_head'},'minecraft:tooltip_display':{'hidden_components':['minecraft:profile']},'!minecraft:equippable':{}});components['minecraft:custom_data'][NS]['feast']=name
        if name=='chorus_succulent':carrier='minecraft:sea_pickle'
        addon.json(f'data/{NS}/loot_table/food/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':model(addon,PREFIX+'item/'+name)}},asset=True)
        tex=read_json(ASSETS/f'models/item/{name}.json')['textures']['layer0'].split(':')[1];image=Raster.open(ASSETS/f'textures/{tex}.png')
        Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{name}.png')
        char=chr(0xf700+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','height':16,'ascent':15,'chars':[char]})
        for f,source in languages.items():
            label=source.get('item.ends_delight.'+name,source.get('block.ends_delight.'+name))
            if label:built[f][f'item.{NS}.{name}']=label
        built['en_us.json'][f'book.item.{NS}.{name}']=char;add_discovery(addon,NS+':'+name,carrier=carrier)
    for f,data in built.items():write_json(addon.rp/f'assets/{NS}/lang/{f}',data)
    write_json(font_path,font);book.added_icons.update(built['en_us.json']);book.food_filter.food.update(NS+':'+n for n in names)
    resolver=Resolver(ALIASES);mapper=Predicates(ALIASES,set(report['food_definitions'])|set(names));recipes=[];excluded=[]
    for identifier,(path,source) in recipe_sources().items():
        name=identifier.split(':')[1];result=source['result'] if isinstance(source['result'],dict) else source['result'][0]['item'];original=result['id']
        if original.split(':')[-1] in set(MERGES)|OMITTED or name=='chorus_fruit_crate_to_chorus_fruit':excluded.append({'source':str(path.relative_to(SOURCE)),'reason':'canonical_tool_station_or_optional_decoration'});continue
        raw=source.get('ingredients')
        if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
        groups=[resolver.resolve(v) for v in raw];output=target(original);count=result.get('count',1);rid='ends_delight/'+name;kind=source['type'];category=SECTIONS.get(output.split(':')[1],'staple')
        row={'source_recipe':identifier,'source_file':str(path.relative_to(SOURCE)),'canonical_output':output,'ingredient_groups':[sorted(v) for v in groups],'quantity':count,'book_recipe':rid,'provenance':'source_exact_after_canonical_mapping'}
        if kind=='farmersdelight:cooking':
            container=source.get('container',{}).get('id') or info[output.split(':')[1]]['remainder'];container=target(container) if container else None
            row.update(station='camp_oven',cooking_ticks=source['cookingtime'],experience=source.get('experience',0),serving_container=container,distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy());register_page(addon,book,rid,output,groups,container,count,category)
            compile_pot(addon,rid,groups+([{container}] if container else []),NS+':food/'+output.split(':')[1],count,row['cooking_ticks'],serving_container=container)
        elif kind=='farmersdelight:cutting':
            row['station']='cutting_board';row['tool']=source['tool'];row['outputs']=[{'item':target(v['item']['id']),'count':v['item'].get('count',1)} for v in source['result']]
            pools=[]
            for part in row['outputs']:
                item=part['item'];entry={'type':'minecraft:item','name':item} if item.startswith('minecraft:') else {'type':'minecraft:loot_table','value':NS+':food/'+item.split(':')[1]}
                entry['modifier']=[{'type':'minecraft:set_count','count':part['count']}];pools.append({'rolls':1,'entries':[entry]})
            addon.json(f'data/{NS}/loot_table/recipe_drops/{rid}.json',{'pools':pools});addon.function(f'recipes/{rid}/cut',[f'loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{rid}','function cnk:cutting_board/cut/finish'])
            addon.function(f'recipes/{rid}/check',[f'execute if data storage cnk:temp cutting_board.item{ingredient_pattern(v)} run return run function {NS}:recipes/{rid}/cut' for v in sorted(groups[0])])
            if source['tool'].get('item')=='minecraft:nether_star':special_cut(addon,rid)
            else:addon.tag('cnk','function','addons/recipes/cutting_board',[f'{NS}:recipes/{rid}/check'])
            book.register(rid,output,groups,'cutting_board',category,count)
            if source['tool'].get('item')=='minecraft:nether_star':
                from heating_art import nether_star_board
                nether_star_board(addon,book,rid)
        else:
            station={'minecraft:smelting':'furnace','minecraft:smoking':'smoker','minecraft:campfire_cooking':'campfire'}.get(kind,'crafting_table')
            row.update(station=station,recipe=NS+':paper/'+rid,type=kind,cooking_ticks=source.get('cookingtime'),experience=source.get('experience',0))
            if 'pattern' in source:row.update(pattern=source['pattern'],keys={k:sorted(resolver.resolve(v)) for k,v in source['key'].items()})
            criteria={f'has_input_{i}':{'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(v)[0]]}} for i,v in enumerate(sorted(groups[0]))};criteria['has_the_recipe']={'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':row['recipe']}}
            row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source={'criteria':criteria,'requirements':[list(criteria)]});row['discovery_adaptation']='ingredient_acquisition_without_source_recipe_advancement'
            report['paper_recipes']['implemented'].append(row.copy())
            if station=='crafting_table' and output.startswith(NS+':'):
                compile_mix(addon,rid,groups,output,count);book.register('assembly/'+rid,output,groups,'mixing_bowl',category,count,compress=True);row['mixing_alternative']=True
        recipes.append(row)
    feasts(addon,report);loot(addon);succulent(addon,report)
    report['ends_delight']={'available':names,'recipes':recipes,'consumers':consumers,'sections':SECTIONS,'items':[{'source':PREFIX+n,'target':MERGES.get(n,NS+':'+n),'status':'omitted_storage_decoration' if n in OMITTED else 'merged' if n in MERGES else 'implemented'} for n in registered()],'excluded_recipes':excluded,'adaptations':['Reuse canonical knives and stove; omit decorative crate and optional combat/teleport mechanics and Comfort.','Preserve vanilla food effects, Nourishment, extinguishing popsicle, harmful-effect removal in wine and levitation removal in tea.','Absent source native recipe advancements use ingredient acquisition. Cooking container inference follows FD result craft remainder.','Source dragon-leg model halves are combined and uniformly reduced into the existing one-block feast footprint.']}
    report['food_definitions']=sorted(set(report['food_definitions'])|set(names));report['summary']['food_definitions']=len(report['food_definitions'])
    report['summary']['ends_delight_recipes']=len(recipes)
    addon.changes.append({'path':'tools/ends_delight.py','kind':'ends_delight_cooking_port','source':str(SOURCE.relative_to(ROOT)),'detail':'Source food registrations, recipes, languages, hunting probabilities and original model/texture pixels. Existing cooking/discovery/feast systems; source succulent generation and bonemeal clusters. Optional teleport/combat/Comfort excluded. Dragon-leg halves combined and reduced to existing single-block footprint. Native recipe discovery inferred from ingredients where source has no recipe advancements.'})

def special_cut(addon,rid):
    path=addon.dp/f'data/{NS}/function/materials/cutting/nonknife.mcfunction'
    code=path.read_text(encoding='utf-8');needle='data modify storage cnk:temp cutting_board.item'
    lines=code.splitlines();index=next(i for i,v in enumerate(lines) if needle in v)+1
    lines.insert(index,f'execute if score $ff_material_tool cnk.dummy matches 7 run return run function {NS}:recipes/{rid}/check');path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    path=addon.dp/'data/cnk/function/cutting_board/interact/on_interaction.mcfunction'
    condition='if items entity @p[tag=cnk.interact_cutting_board,distance=..20] weapon.mainhand minecraft:nether_star'
    code=path.read_text(encoding='utf-8');addition=f'execute {condition} run scoreboard players set $ff_material_tool cnk.dummy 7\nexecute {condition} on vehicle on passengers if entity @s[type=minecraft:item_display,tag=cnk.cutting_board_item] at @s run return run function {NS}:materials/cutting/nonknife'
    code=code.replace('data remove entity @s interaction','data remove entity @s interaction\n'+addition,1)
    path.write_text(code,encoding='utf-8')

def feasts(addon,report):
    for name,(part,count,pie) in FEASTS.items():
        variants=read_json(ASSETS/f'blockstates/{name}.json')['variants'];states={}
        for left in range(count+1):
            states[str(left)]={}
            for face,yaw in [('south',0),('west',90),('north',180),('east',270)]:
                if name=='dragon_leg_with_sauce_block':
                    elements=[];textures={}
                    for half,offset in [('head',16),('foot',0)]:
                        data=read_json(addon.rp/f'assets/{NS}/models/{model(addon,variants[f"facing=west,servings={left},part={half}"]["model"]).split(":")[1]}.json');textures.update(data['textures'])
                        for e in deepcopy(data['elements']):
                            for k in ['from','to']:e[k]=[(e[k][0]+offset)*.5,e[k][1]*.5,4+e[k][2]*.5]
                            if 'rotation' in e:
                                x,y,z=e['rotation']['origin'];e['rotation']['origin']=[(x+offset)*.5,y*.5,4+z*.5]
                            elements.append(e)
                    yaw=variants[f'facing={face},servings={left},part=head'].get('y',0)
                    identifier=f'ends_delight/feasts/{name}/{left}';addon.json(f'assets/{NS}/models/{identifier}.json',{'parent':'minecraft:block/block','textures':textures,'elements':elements},asset=True);converted=NS+':'+identifier
                else:
                    key=f'bites={min(3,4-left)},facing={face}' if pie else f'facing={face},servings={left}'
                    value=variants.get(key) or variants.get(f'servings={left}')
                    if value is None:raise ValueError((name,key))
                    converted=model(addon,value['model']);yaw=value.get('y',0)
                    identifier=f'ends_delight/feasts/{name}/{left}/{face}'
                addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':converted}},asset=True);states[str(left)][face]={'model':NS+':'+identifier,'yaw':yaw}
        leftover='minecraft:shulker_shell' if name=='grilled_shulker_block' else NS+':half_dragon_egg_shell'
        report['feasts']['definitions'].append({'source':name,'item':NS+':'+name,'pie':pie,'servings':[NS+':'+part]*count,'containers':[None if pie else 'minecraft:bowl']*count,'leftovers':not pie,'models':states,'drops':{str(i):[NS+':'+name] if i==count else [] if pie else ['minecraft:bone'] if name=='dragon_leg_with_sauce_block' else [leftover] for i in range(count+1)},'sneak_place':False})

def loot(addon):
    # Append source modifier pools to the complete target tables, retaining vanilla/CNK drops.
    import zipfile
    tables={}
    for mob in ['ender_dragon','endermite','enderman','shulker']:
        path=addon.dp/f'data/minecraft/loot_table/entities/{mob}.json'
        if path.exists():tables[mob]=read_json(path)
        else:
            sources=list((ROOT/'.cache').rglob('server-26.3.jar'))
            if not sources:raise FileNotFoundError('Target vanilla server jar')
            with zipfile.ZipFile(sources[0]) as z:tables[mob]=__import__('json').loads(z.read(f'data/minecraft/loot_table/entities/{mob}.json'))
    knife={'type':'minecraft:entity_properties','entity':'attacker','predicate':{'minecraft:equipment':{'mainhand':{'predicates':{'minecraft:custom_data':{'cnk':{'knife':True}}}}}}}
    def pool(mob,item,count=1,chance=1,conditions=()):
        cond=list(conditions)+([{'type':'minecraft:random_chance','chance':chance}] if chance<1 else [])
        row={'rolls':1,'entries':[{'type':'minecraft:loot_table','value':NS+':food/'+item,'modifier':[{'type':'minecraft:set_count','count':count}]}]}
        if cond:row['condition']={'type':'minecraft:all_of','terms':cond}
        tables[mob].setdefault('pools',[]).append(row)
    pool('ender_dragon','dragon_leg',2)
    for mob,item,base in [('ender_dragon','raw_dragon_meat',5),('ender_dragon','dragon_tooth',3),('endermite','raw_ender_mite_meat',2),('endermite','dried_endermite_meat',2)]:
        conditions=[]
        if mob=='endermite':conditions=[knife,{'type':'minecraft:entity_properties','entity':'this','predicate':{'minecraft:flags':{'is_on_fire':item.startswith('dried')}}}]
        pool(mob,item,base,conditions=conditions);pool(mob,item,1,.75,conditions);pool(mob,item,1,.5,conditions)
    pool('ender_dragon','raw_dragon_meat',2,conditions=[knife]);pool('ender_dragon','dragon_tooth',conditions=[knife]);pool('enderman','enderman_gristle',chance=.35,conditions=[knife]);pool('shulker','shulker_meat',chance=.9,conditions=[knife])
    for mob,table in tables.items():addon.json(f'data/minecraft/loot_table/entities/{mob}.json',table)

def succulent(addon,report):
    states={}
    for i in range(1,4):
        source=read_json(ASSETS/'blockstates/chorus_succulent.json')['variants'][f'succulent={i}']['model'];identifier=f'ends_delight/succulent/{i}'
        addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':model(addon,source)}},asset=True);states[f'age={i-1}']={'model':NS+':'+identifier}
    report['colonies']['states']['chorus_succulent']={'variants':states};report['crates']['available'].append('chorus_succulent')
    wild=report['wild_plants'];wild['configured']['chorus_succulent']=read_json(SOURCE/'src/main/resources/data/ends_delight/worldgen/configured_feature/chorus_succulent.json');wild['placed']['chorus_succulent']=read_json(SOURCE/'src/main/resources/data/ends_delight/worldgen/placed_feature/chorus_succulent.json');wild['modifiers']['ends_delight:chorus_succulent']={'features':'ends_delight:chorus_succulent','allowed_biomes':'minecraft:end_highlands'}
