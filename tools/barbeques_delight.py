"""Barbeque's Delight foods on existing assembly, Pan and native heating routes."""
import re,shutil
from catalog import ROOT,NS,inventory,canonical,read_json,write_json
from ingredients import Ingredients
from food_content import add_discovery
from png_image import Raster,Image

SOURCE=ROOT/'full repos/BarbequesDelight'
JAVA=SOURCE/'src/main/java/com/mao/barbequesdelight'
ASSETS=SOURCE/'src/main/resources/assets/barbequesdelight'
GENERATED=SOURCE/'src/generated/resources'
PREFIX='barbequesdelight:'
ALIASES=inventory()['merges']
KINDS=['cod','salmon','chicken','mushroom','beef','lamb','rabbit','pork_sausage','potato','vegetable']
SEASONINGS=['cumin_powder','pepper_powder','chili_powder','honey_mustard_sauce','buffalo_sauce','barbeque_sauce']
MERGES={'grill':'cnk:pan','basin':'cnk:mixing_bowl'}
SECTIONS={**{f'raw_{k}_skewer':'staple' for k in KINDS},**{f'grilled_{k}_skewer':'snacks' for k in KINDS},'burnt_skewer':'snacks','kebab_wrap':'light','kebab_sandwich':'hearty','bibimbap':'hearty'}

def available_names():return sorted(SECTIONS)
def registered():return available_names()+SEASONINGS+['grill','basin','tray']
def target(value):return NS+':'+value.split(':',1)[1] if value.startswith(PREFIX) else canonical(value,ALIASES)
def recipe_sources():return {PREFIX+p.stem:(p,read_json(p)) for p in sorted((GENERATED/'data/barbequesdelight/recipes').glob('*.json'))}

class Resolver(Ingredients):
    TAGS={'forge:raw_beef':'c:foods/raw_beef','forge:raw_chicken':'c:foods/raw_chicken','forge:raw_pork':'c:foods/raw_pork','forge:raw_mutton':'c:foods/raw_mutton','forge:raw_fishes/cod':'c:foods/raw_cod','forge:raw_fishes/salmon':'c:foods/raw_salmon','forge:raw_bacon':'c:foods/raw_bacon','forge:salad_ingredients/cabbage':'c:foods/leafy_green','forge:vegetables/tomato':'c:crops/tomato','forge:vegetables/onion':'c:crops/onion','forge:vegetables/carrot':'c:crops/carrot','forge:vegetables/potato':'c:crops/potato','forge:mushrooms':'c:mushrooms','forge:bread':'c:foods/bread','forge:berries':'c:foods/berry'}
    def __init__(self):
        super().__init__(ALIASES)
        for p in (GENERATED/'data/barbequesdelight/tags/items').glob('*.json'):self.tags[PREFIX+p.stem]=p
    def tag(self,key,trail=()):
        if key in self.TAGS:return super().tag(self.TAGS[key],trail)
        if key=='forge:fruits':return set()
        return super().tag(key,trail)
    def resolve(self,value):return frozenset(target(v) for v in self.original(value))

def metadata():
    result={}
    effects={'DAMAGE_BOOST':'strength','REGENERATION':'regeneration','JUMP':'jump_boost','DAMAGE_RESISTANCE':'resistance'}
    text=(JAVA/'init/food/BBQSkewers.java').read_text(encoding='utf-8')
    for name,n,sat,meat,body in re.findall(r'^\t([A-Z_]+)\((\d+), ([\d.]+)f, (true|false)(.*)\),$',text,re.M):
        kind=name.lower();result['raw_'+kind+'_skewer']={'remainder':'minecraft:stick'}
        row={'nutrition':int(n),'saturation':round(2*int(n)*float(sat),6),'consume_seconds':1.6,'remainder':'minecraft:stick','effects':[],'consumer':{}}
        for owner,effect,duration,amp,chance in re.findall(r'(ModEffects|MobEffects)\.(\w+), (\d+), (\d+), ([\d.]+)f?',body):
            if owner=='ModEffects':
                assert effect=='NOURISHMENT';row['consumer'].update(nourishment_ticks=int(duration),nourishment_chance=float(chance))
            else:row['effects'].append({'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effects[effect],'duration':int(duration),'amplifier':int(amp)}],'probability':float(chance)})
        result['grilled_'+kind+'_skewer']=row
    result.update(burnt_skewer={'nutrition':4,'saturation':1.6,'consume_seconds':1.6,'always_eat':True,'remainder':'minecraft:stick','effects':[{'type':'minecraft:apply_effects','effects':[{'id':'minecraft:'+effect,'duration':200,'amplifier':1}],'probability':1} for effect in ['poison','nausea']]},kebab_wrap={'nutrition':8,'saturation':11.2,'consumer':{'nourishment_ticks':1200,'nourishment_chance':.5}},kebab_sandwich={'nutrition':14,'saturation':19.6},bibimbap={'nutrition':16,'saturation':22.4})
    assert set(result)==set(available_names()),set(result)^set(available_names())
    return result

def campfire_routes():
    return [{'source':key,'inputs':[target(r['ingredient']['item'])],'output':target(r['output']['item']),'count':r['output'].get('count',1),'original_ticks':r['barbecuingTime']} for key,(p,r) in recipe_sources().items() if r['type']==PREFIX+'grilling']

def effect_lore(row):
    values=[(effect['id'],effect['duration'],effect['amplifier'],action['probability']) for action in row.get('effects',[]) for effect in action['effects']]
    if row.get('consumer',{}).get('nourishment_ticks'):values.append((NS+':nourishment',row['consumer']['nourishment_ticks'],0,row['consumer'].get('nourishment_chance',1)))
    lines=[]
    for effect,ticks,amp,chance in values:
        title={'translate':'effect.'+effect.replace(':','.')}
        if amp:title={'translate':'potion.withAmplifier','with':[title,{'translate':f'potion.potency.{amp}'}]}
        seconds=ticks//20;line={'translate':'potion.withDuration','with':[title,{'text':f'{seconds//60}:{seconds%60:02d}'}]}
        if chance<1:line={'translate':NS+'.barbeques.tooltip.chance','with':[line,{'text':str(round(chance*100))}]}
        line.update(color='red' if effect in ['minecraft:poison','minecraft:nausea'] else 'blue',italic=False);lines.append(line)
    return lines

def install(addon,book,report):
    from assembly import compile_mix
    from paper_recipes import unlock
    from advancements import Predicates
    names=available_names();info=metadata();consumers={}
    languages={}
    for root in [GENERATED/'assets/barbequesdelight',ASSETS]:
        for p in (root/'lang').glob('*.json'):languages.setdefault(p.name,{}).update(read_json(p))
    built={n:read_json(addon.rp/f'assets/{NS}/lang/{n}') if (addon.rp/f'assets/{NS}/lang/{n}').exists() else {} for n in languages}
    for filename,lang in languages.items():
        if 'barbequesdelight.tooltip.chance' in lang:built[filename][NS+'.barbeques.tooltip.chance']=lang['barbequesdelight.tooltip.chance']
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    for index,name in enumerate(names):
        row=info[name];components={'minecraft:item_name':{'translate':f'item.{NS}.{name}'},'minecraft:item_model':NS+':'+name,'minecraft:custom_data':{NS:{'id':name},'cnk':{'ingredient':{'type':NS+'.'+name}},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if 'nutrition' in row:
            components.update({'minecraft:food':{'nutrition':row['nutrition'],'saturation':row['saturation'],'can_always_eat':row.get('always_eat',False)},'minecraft:consumable':{'consume_seconds':row.get('consume_seconds',1.6)}})
            if row.get('effects'):components['minecraft:consumable']['on_consume_effects']=row['effects']
        else:components.update({'!minecraft:food':{},'!minecraft:consumable':{}})
        if effect_lore(row):components['minecraft:lore']=effect_lore(row)
        if row.get('remainder'):components['minecraft:use_remainder']={'id':row['remainder'],'count':1}
        if row.get('consumer'):consumers[NS+':'+name]=row['consumer']
        addon.json(f'data/{NS}/loot_table/food/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:poisonous_potato','modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        model_path=next(root/f'models/item/{name}.json' for root in [ASSETS,GENERATED/'assets/barbequesdelight'] if (root/f'models/item/{name}.json').exists());model=read_json(model_path)
        assert model['parent'] in ['minecraft:item/generated','minecraft:item/handheld']
        texture=model['textures']['layer0'].split(':',1)[1]
        for k,v in model['textures'].items():
            assert v.startswith(PREFIX) and '..' not in v
            relative=v.split(':',1)[1];dest=addon.rp/f'assets/{NS}/textures/{relative}.png';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ASSETS/f'textures/{relative}.png',dest);model['textures'][k]=NS+':'+relative
        addon.json(f'assets/{NS}/models/item/{name}.json',model,asset=True);addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':NS+':item/'+name}},asset=True)
        image=Raster.open(ASSETS/f'textures/{texture}.png');Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{name}.png')
        char=chr(0xf880+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','height':16,'ascent':15,'chars':[char]})
        for filename,lang in languages.items():
            if 'item.'+PREFIX.replace(':','.')+name in lang:built[filename][f'item.{NS}.{name}']=lang['item.'+PREFIX.replace(':','.')+name]
        built['en_us.json'][f'book.item.{NS}.{name}']=char;add_discovery(addon,NS+':'+name)
    for n,lang in built.items():write_json(addon.rp/f'assets/{NS}/lang/{n}',lang)
    write_json(font_path,font);book.added_icons.update(built['en_us.json']);book.food_filter.food.update(NS+':'+n for n in names)
    resolver=Resolver();mapper=Predicates(ALIASES,set(report['food_definitions'])|set(names));recipes=[];excluded=[]
    sources=recipe_sources()
    sources[PREFIX+'overcooked_skewer']=(None,{'type':'minecraft:campfire_cooking','ingredient':{'tag':PREFIX+'grilled_skewers'},'result':{'item':PREFIX+'burnt_skewer'},'cookingtime':320})
    for identifier,(path,source) in sources.items():
        kind=source['type'];name=identifier.split(':',1)[1]
        if kind in ['minecraft:stonecutting','minecraft:crafting_shaped']:
            excluded.append({'source':str(path.relative_to(SOURCE)),'reason':'canonical_station_or_optional_storage_tray'});continue
        output=target(source.get('output',source.get('result'))['item']);count=source.get('output',source.get('result')).get('count',1)
        if kind==PREFIX+'skewering':raw=[source['tool']]+[source['ingredient']]*source['ingredientCount']+([source['side']]*source['sideCount'] if source.get('sideCount') else [])
        else:raw=source.get('ingredients',[source.get('ingredient')])
        groups=[resolver.resolve(v) for v in raw];rid='barbeques_delight/'+name
        heating=kind in [PREFIX+'grilling','minecraft:campfire_cooking'];row={'source_recipe':identifier,'source_file':str(path.relative_to(SOURCE)) if path else None,'canonical_output':output,'ingredient_groups':[sorted(g) for g in groups],'quantity':count,'book_recipe':rid,'station':'campfire' if heating else 'crafting_table','type':'minecraft:campfire_cooking' if heating else 'minecraft:crafting_shapeless','recipe':NS+':paper/'+rid,'cooking_ticks':source.get('barbecuingTime',source.get('cookingtime')),'experience':0,'provenance':'existing_station_adaptation' if path else 'authored_existing_station_burnt_food_route'}
        unlock_source=read_json(next((GENERATED/'data/barbequesdelight/advancements/recipes').rglob(name+'.json'))) if path else {'criteria':{'has_skewer':{'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(NS+':grilled_beef_skewer')[0]]}}},'requirements':[['has_skewer']]}
        if path is None:
            criteria={f'has_grilled_{kind}':{'trigger':'minecraft:inventory_changed','conditions':{'items':[mapper.item(NS+':grilled_'+kind+'_skewer')[0]]}} for kind in KINDS}
            criteria['has_the_recipe']={'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':[row['recipe']]}}
            unlock_source={'criteria':criteria,'requirements':[list(criteria)]}
        def mapped(value):
            if isinstance(value,list):return [mapped(v) for v in value]
            if isinstance(value,dict):return {k:mapped(v) for k,v in value.items()}
            return target(value) if isinstance(value,str) and value.startswith((PREFIX,'farmersdelight:')) else value
        unlock_source=mapped(unlock_source)
        row['discovery']=unlock(addon,NS+':'+rid,row['recipe'],mapper,resolver,source=unlock_source)
        report['paper_recipes']['implemented'].append(row.copy())
        if heating:
            page='pan/'+identifier.replace(':','/') if path else rid
            book.register(page,output,groups,'pan' if path else 'campfire',SECTIONS[output.split(':')[1]],count)
            if path:
                report['pan']['book']['pending']=[v for v in report['pan']['book']['pending'] if v['source_recipe']!=identifier]
                if page not in report['pan']['book']['pages']:report['pan']['book']['pages'].append(page)
        else:
            compile_mix(addon,rid,groups,output,count);book.register('assembly/'+rid,output,groups,'mixing_bowl',SECTIONS[output.split(':')[1]],count,compress=True);row['mixing_alternative']=True
        recipes.append(row)
    report['barbeques_delight']={'available':names,'recipes':recipes,'consumers':consumers,'sections':SECTIONS,'excluded_recipes':excluded,'items':[{'source':PREFIX+n,'target':MERGES.get(n,NS+':'+n) if n!='tray' and n not in SEASONINGS else None,'status':'omitted_optional_seasoning' if n in SEASONINGS else 'merged' if n in MERGES else 'omitted_optional_storage' if n=='tray' else 'implemented'} for n in registered()],'adaptations':['Use existing Mixing Bowl/native crafting for skewering and sandwich assembly; source counts and alternative ingredient sets are retained.','Use existing Pan/stove and native campfire cooking instead of adding a separate grill, manual flipping or timed failure mechanic. Pan speed follows existing FD skillet rules; native campfire keeps source total grilling duration.','Burnt Skewer is obtainable by reheating any grilled skewer on a campfire, using an authored route without new station mechanics.','User explicitly omitted all six optional seasonings and their dynamic effect inheritance. Preserve unseasoned item nutrition and innate effects; omit optional Comfort and dynamic sandwich effect aggregation.']}
    report['food_definitions']=sorted(set(report['food_definitions'])|set(names));report['summary']['food_definitions']=len(report['food_definitions']);report['summary']['barbeques_delight_recipes']=len(recipes)
    addon.changes.append({'path':'tools/barbeques_delight.py','kind':'barbeques_delight_existing_station_port','source':str(SOURCE.relative_to(ROOT)),'detail':'Source BBQSkewers/BBQDItems food values, generated ingredient counts, native discovery, language files and original item pixels. Existing station adaptations and authored burnt-food acquisition are recorded per recipe. Source FoodItem effect names/durations/probabilities are retained with native potion localization and the original chance text. User omitted optional seasonings. No new grill/flipping/storage/compatibility systems.'})
