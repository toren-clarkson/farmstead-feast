"""More Delight's source foods and recipes on the existing CNK/FSF systems."""
from copy import deepcopy
import re,shutil
from catalog import ROOT,CNK,FD,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients,ingredient_pattern
from food_content import add_discovery
from png_image import Raster,Image
from book_categories import MOREDELIGHT_SECTIONS

SOURCE=ROOT/'full repos/moredelight'
JAVA=SOURCE/'src/main/java/com/axperty/moredelight/MoreDelight.java'
ASSETS=SOURCE/'src/main/resources/assets/moredelight'
GENERATED_ASSETS=SOURCE/'src/generated/resources/assets/moredelight'
PREFIX='moredelight:'
ALIASES=inventory()['merges']
MERGES={'wooden_knife':'cnk:wooden_knife','stone_knife':'cnk:stone_knife'}
OPTIONAL={'hamburger_with_cheese','toast_with_cheese','toast_with_peanut_butter'}


def registered():
    return re.findall(r'addon\.(?:food|knife)\("([a-z_]+)"',JAVA.read_text(encoding='utf-8'))


def available_names():return sorted(set(registered())-set(MERGES)-OPTIONAL)


def target(identifier):
    if identifier.startswith(PREFIX):
        name=identifier.split(':',1)[1]
        return MERGES.get(name,NS+':'+name)
    return canonical(identifier,ALIASES)


def metadata():
    durations={k:int(v) for k,v in re.findall(r'public static final int (\w+) = (\d+);',(FD/'src/main/java/vectorwing/farmersdelight/common/FoodValues.java').read_text(encoding='utf-8'))}
    result={}
    for name,body in re.findall(r'addon.food\("([a-z_]+)"\)(.*?)\.build\(\);',JAVA.read_text(encoding='utf-8'),re.S):
        nutrition=int(re.search(r'\.nutrition\((\d+)\)',body)[1]);sat=float(re.search(r'\.saturation\(([\d.]+)f\)',body)[1])
        row={'nutrition':nutrition,'saturation':round(2*nutrition*sat,6),'consume_seconds':.8 if '.fast()' in body else 1.6,'remainder':'minecraft:bowl' if '.bowlFood()' in body else None,'effects':[],'nourishment_ticks':0}
        for owner,effect,duration,amp,chance in re.findall(r'\.withEffect\((MobEffects|ModEffects)\.(\w+), ([\w.]+), (\d+), ([\d.]+)[fF]\)',body):
            ticks=durations[duration.split('.')[1]] if duration.startswith('FoodValues.') else int(duration)
            if owner=='ModEffects':
                if effect!='NOURISHMENT':raise ValueError('Unmapped source effect '+effect)
                row['nourishment_ticks']=ticks
            else:
                if effect!='REGENERATION':raise ValueError('Unmapped source effect '+effect)
                row['effects'].append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:regeneration','duration':ticks,'amplifier':int(amp)}],'probability':float(chance)})
        result[name]=row
    return result


def recipe_sources():
    rows={}
    for directory in ['src/generated/resources/data','src/main/resources/data']:
        for p in sorted((SOURCE/directory).rglob('*.json')):
            rel=p.relative_to(SOURCE/directory).parts
            if len(rel)<3 or rel[1]!='recipe':continue
            namespace=rel[0];name='/'.join(rel[2:]).removesuffix('.json')
            rows[namespace+':'+name]=(p,read_json(p))
    return rows


class Resolver(Ingredients):
    def tag(self,key,trail=()):
        if key in {'c:bread_slices','c:bread_slices/wheat'}:return {PREFIX+'bread_slice',PREFIX+'toast'}
        return super().tag(key,trail)
    def resolve(self,value):return frozenset(target(item) for item in self.original(value))


def campfire_routes():
    resolver=Resolver(ALIASES)
    return [{'source':identifier,'inputs':sorted(resolver.resolve(r['ingredient'])),'output':target(r['result']['id']),'count':r['result'].get('count',1),'original_ticks':r['cookingtime']}
            for identifier,(p,r) in recipe_sources().items() if identifier.startswith(PREFIX) and r['type']=='minecraft:campfire_cooking']


def install(addon,book,report):
    from assembly import compile_mix
    from recipe_compiler import compile_pot
    from camp_oven import register_page
    from paper_recipes import unlock
    from advancements import Predicates
    names=available_names();info=metadata();consumers={}
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    languages={p.name:read_json(p) for p in (ASSETS/'lang').glob('*.json')}
    built_languages={filename:read_json(addon.rp/f'assets/{NS}/lang/{filename}') if (addon.rp/f'assets/{NS}/lang/{filename}').exists() else {} for filename in languages}
    for index,name in enumerate(names):
        row=info[name]
        components={'minecraft:item_name':{'translate':f'item.{NS}.{name}'},'minecraft:item_model':NS+':'+name,
                    'minecraft:food':{'nutrition':row['nutrition'],'saturation':row['saturation'],'can_always_eat':False},'minecraft:consumable':{'consume_seconds':row['consume_seconds']},
                    'minecraft:custom_data':{NS:{'id':name},'cnk':{'ingredient':{'type':NS+'.'+name}},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if row['effects']:
            components['minecraft:consumable']['on_consume_effects']=row['effects']
            components['minecraft:lore']=[{'text':'','extra':[{'translate':'effect.minecraft.regeneration'},{'text':' (0:05)'}],'color':'blue','italic':False}]
        if row['nourishment_ticks']:
            consumers[NS+':'+name]={'nourishment_ticks':row['nourishment_ticks']}
            seconds=row['nourishment_ticks']//20
            components['minecraft:lore']=[{'text':'','extra':[{'translate':f'effect.{NS}.nourishment'},{'text':f' ({seconds//60}:{seconds%60:02d})'}],'color':'blue','italic':False}]
        if row['remainder']:components.update({'minecraft:max_stack_size':16,'minecraft:use_remainder':{'id':row['remainder'],'count':1}})
        if name=='diced_potatoes':components['minecraft:custom_data']['cnk']['ingredient']['generic']=['vegetable']
        addon.json(f'data/{NS}/loot_table/food/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:poisonous_potato','modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        model_path=next(root/f'models/item/{name}.json' for root in [ASSETS,GENERATED_ASSETS] if (root/f'models/item/{name}.json').exists())
        model=read_json(model_path)
        source_texture=model['textures']['layer0'].split(':')[1]
        if model.get('parent') not in {'minecraft:item/generated','item/generated'}:raise ValueError('Unexpected item model '+name)
        for key,value in model['textures'].items():
            if not value.startswith(PREFIX):raise ValueError('Unexpected source texture '+value)
            relative=value.split(':',1)[1]
            if '..' in relative or relative.startswith('/'):raise ValueError('Invalid texture '+value)
            destination=addon.rp/f'assets/{NS}/textures/{relative}.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{relative}.png',destination)
            model['textures'][key]=NS+':'+relative
        addon.json(f'assets/{NS}/models/item/{name}.json',model,asset=True)
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/{name}'}},asset=True)
        texture=Raster.open(ASSETS/f'textures/{source_texture}.png')
        Image.alpha_composite(Image.new('RGBA',texture.size,(0,0,0,1)),texture).save(addon.rp/f'assets/{NS}/textures/book/{name}.png')
        char=chr(0xf600+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','height':16,'ascent':15,'chars':[char]})
        for filename,source in languages.items():
            label=source.get('item.moredelight.'+name)
            if label:built_languages[filename][f'item.{NS}.{name}']=label
        built_languages['en_us.json'][f'book.item.{NS}.{name}']=char
        add_discovery(addon,NS+':'+name)
    for filename,lang in built_languages.items():write_json(addon.rp/f'assets/{NS}/lang/{filename}',lang)
    write_json(font_path,font);book.added_icons.update(built_languages['en_us.json']);book.food_filter.food.update(NS+':'+n for n in names)
    resolver=Resolver(ALIASES);mapper=Predicates(ALIASES,set(report['food_definitions'])|set(names)|{'tree_bark','straw'})
    recipes=[];excluded=[]
    for identifier,(path,source) in recipe_sources().items():
        namespace,source_name=identifier.split(':',1)
        if source.get('conditions') or source.get('neoforge:conditions') or namespace not in {'moredelight','farmersdelight'}:
            excluded.append({'source':str(path.relative_to(SOURCE)),'reason':'optional_mod_compatibility'});continue
        if namespace=='farmersdelight' and source_name!='bacon_sandwich':raise ValueError('Unaudited base override '+identifier)
        result=source.get('result');output=result['id'] if isinstance(result,dict) else result[0]['item']['id']
        if output.startswith(PREFIX) and output.split(':')[1] in MERGES:
            excluded.append({'source':str(path.relative_to(SOURCE)),'reason':'canonical_knife_recipe_already_available'});continue
        if output.startswith(PREFIX) and output.split(':')[1] not in names:raise ValueError('Missing source food registration '+output)
        raw=source.get('ingredients')
        if raw is None:raw=[source['key'][c] for line in source['pattern'] for c in line if c!=' '] if 'key' in source else [source['ingredient']]
        groups=[resolver.resolve(v) for v in raw];output=target(output);count=result.get('count',1) if isinstance(result,dict) else result[0]['item'].get('count',1)
        name=source_name if namespace=='moredelight' else 'overrides/'+namespace+'/'+source_name
        rid='moredelight/'+name;source_id=identifier if namespace=='moredelight' else PREFIX+name
        row={'source_recipe':source_id,'source_file':str(path.relative_to(SOURCE)),'canonical_output':output,'ingredient_groups':[sorted(g) for g in groups],
             'quantity':count,'provenance':'source_exact_after_canonical_mapping','book_recipe':rid}
        category=MOREDELIGHT_SECTIONS.get(output.split(':')[1],'hearty')
        kind=source['type']
        if kind=='farmersdelight:cooking':
            row.update(station='camp_oven',cooking_ticks=source['cookingtime'],experience=source['experience'],serving_container=source.get('container',{}).get('id'),distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy())
            register_page(addon,book,rid,output,groups,row['serving_container'],count,category)
            compile_pot(addon,rid,groups+([{row['serving_container']}] if row['serving_container'] else []),output.split(':')[0]+':food/'+output.split(':')[1],count,row['cooking_ticks'],serving_container=row['serving_container'])
        elif kind=='farmersdelight:cutting':
            if source['tool']!={'tag':'c:tools/knife'} or len(source['result'])!=1:raise ValueError('Unsupported cutting source '+identifier)
            row['station']='cutting_board'
            addon.json(f'data/{NS}/loot_table/recipe_drops/{rid}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:loot_table','value':output.split(':')[0]+':food/'+output.split(':')[1],'modifier':[{'type':'minecraft:set_count','count':count}]}]}]})
            addon.function(f'recipes/{rid}/cut',[f'loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{rid}','function cnk:cutting_board/cut/finish'])
            addon.function(f'recipes/{rid}/check',[f'execute if data storage cnk:temp cutting_board.item{ingredient_pattern(v)} run return run function {NS}:recipes/{rid}/cut' for v in sorted(groups[0])])
            addon.tag('cnk','function','addons/recipes/cutting_board',[f'{NS}:recipes/{rid}/check'])
            book.register(rid,output,groups,'cutting_board',category,count)
        else:
            if kind not in {'minecraft:crafting_shaped','minecraft:crafting_shapeless','minecraft:smelting','minecraft:smoking','minecraft:campfire_cooking'}:raise ValueError('Unknown recipe '+identifier)
            station={'minecraft:smelting':'furnace','minecraft:smoking':'smoker','minecraft:campfire_cooking':'campfire'}.get(kind,'crafting_table')
            row.update(station=station,recipe=NS+':paper/'+rid,type=kind,cooking_ticks=source.get('cookingtime'),experience=source.get('experience',0))
            if 'pattern' in source:row.update(pattern=source['pattern'],keys={k:sorted(resolver.resolve(v)) for k,v in source['key'].items()})
            advancement=next((read_json(p) for p in (SOURCE/'src/main/resources/data/moredelight/advancement/recipes').rglob('*.json') if identifier in read_json(p).get('rewards',{}).get('recipes',[])),None)
            if advancement is None:
                # Source omits omelette unlocks; existing ingredient discovery supplies the native book entry.
                criteria={f'has_input_{i}':{'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(v)[0]]}} for i,v in enumerate(sorted(groups[0]))}
                criteria['has_the_recipe']={'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':row['recipe']}}
                advancement={'criteria':criteria,'requirements':[list(criteria)]};row['discovery_adaptation']='ingredient_acquisition_without_source_advancement'
            else:
                def remap(v):
                    if isinstance(v,list):return [remap(x) for x in v]
                    if isinstance(v,dict):return {k:remap(x) for k,x in v.items()}
                    return target(v) if isinstance(v,str) and v.startswith((PREFIX,'farmersdelight:')) else v
                advancement=remap(advancement)
            row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source=advancement)
            report['paper_recipes']['implemented'].append(row.copy())
            if station=='crafting_table':
                compile_mix(addon,rid,groups,output,count)
                book.register('assembly/'+rid,output,groups,'mixing_bowl',category,count,compress=True)
                row['mixing_alternative']=True
        recipes.append(row)
    report['moredelight']={'available':names,'recipes':recipes,'consumers':consumers,'sections':{n:MOREDELIGHT_SECTIONS[n] for n in names},
        'items':[{'source':PREFIX+n,'target':MERGES.get(n,NS+':'+n),'status':'omitted_optional_mod_compatibility' if n in OPTIONAL else 'merged' if n in MERGES else 'implemented'} for n in registered()],
        'excluded_recipes':excluded,'adaptations':['Existing canonical knives replace both source knives. Optional mod compatibility and unregistered legacy asset names are excluded.',
            'Existing mixing-bowl assembly complements native crafting; original shapes, quantities and remainders are retained in native crafting.',
            'The supplied FD bacon-sandwich override becomes a bread-slice/toast alternative for canonical BLT; existing preparations and recipe hyperlinks remain.',
            'Source omelette heating recipes lack advancements; the existing ingredient-acquisition native unlock pattern is used. No recipe is invented.']}
    report['food_definitions']=sorted(set(report['food_definitions'])|set(names));report['summary']['food_definitions']=len(report['food_definitions']);report['summary']['moredelight_recipes']=len(recipes)
    addon.changes.append({'path':'tools/more_delight.py','kind':'moredelight_cooking_port','source':str(SOURCE.relative_to(ROOT)),
        'detail':'Original MoreDelight food registrations, supplied main/generated recipe data, language files and item model/texture pixels. Reuse existing native crafting/heating, skillet/stove, cutting board, mixing bowl, pots, Nourishment and discovery. Declare per-item sections; retain 1.21 source properties verified against declared DelightLib artifact. Optional compatibility excluded; FD bacon override is a canonical alternative.'})

