"""Original wild-plant assets, native loot migration and source biome membership."""
from copy import deepcopy
from catalog import FD,NS,ROOT,canonical,generated_resources,read_json
from source_assets import block_item,names,book_icon

NAMES={'sandy_shrub','wild_cabbages','wild_onions','wild_tomatoes','wild_carrots','wild_potatoes','wild_beetroots','wild_rice'}
STEW={'wild_cabbages':('strength',120),'wild_onions':('fire_resistance',120),'wild_tomatoes':('poison',200),
      'wild_carrots':('mining_fatigue',120),'wild_potatoes':('nausea',160),'wild_beetroots':('water_breathing',160)}


def convert_loot(value,aliases):
    if isinstance(value,list):return [convert_loot(part,aliases) for part in value]
    if not isinstance(value,dict):return value.replace('farmersdelight:',NS+':') if isinstance(value,str) else value
    if value.get('condition')=='neoforge:can_item_perform_ability':
        if value['ability']!='shears_harvest':raise ValueError('Unimplemented wild plant tool ability')
        return 'minecraft:tool/can_shear'
    result={}
    for key,part in value.items():
        if key in {'function','condition'}:result['type']=convert_loot(part,aliases)
        elif key=='functions':result['modifier']=convert_loot(part,aliases)
        elif key=='conditions':
            terms=convert_loot(part,aliases);result['condition']=terms[0] if len(terms)==1 else {'type':'minecraft:all_of','terms':terms}
        else:result[key]=convert_loot(part,aliases)
    if value.get('type')=='minecraft:item' and value['name'].startswith('farmersdelight:'):
        original=value['name'];target=canonical(original,aliases)
        if original=='farmersdelight:rice':target='cnk:rice_seeds'
        ns,name=target.split(':',1)
        folder='materials' if name in NAMES else 'seeds' if name.endswith('_seeds') else 'food'
        result.pop('name');result.update(type='minecraft:loot_table',value=f'{ns}:{folder}/{name}')
    if result.get('type')=='minecraft:block_state_property' or result.get('type')=='minecraft:location_check':
        raise ValueError('Custom plant pairing/state conditions belong to the block runtime')
    return result


def common_biome_tags(addon,modifiers):
    pinned=read_json(ROOT/'config/source-common-biome-tags.json');needed=set()
    def collect(identifier):
        if not identifier.startswith('#c:'):return
        name=identifier.removeprefix('#c:')
        if name in needed:return
        needed.add(name)
        for entry in pinned['tags'][name]['values']:
            value=entry if isinstance(entry,str) else entry['id']
            if isinstance(entry,str) or entry.get('required',True):collect(value)
    for row in modifiers.values():
        for key in ['allowed_biomes','denied_biomes']:
            values=row.get(key,[])
            for value in [values] if isinstance(values,str) else values:collect(value)
    for name in sorted(needed):addon.json(f'data/c/tags/worldgen/biome/{name}.json',pinned['tags'][name])
    import shutil
    license_path=addon.dp/'licenses/NeoForge-LICENSE';license_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'licenses/NeoForge-LICENSE',license_path)
    (addon.dp/'licenses/NeoForge-common-biome-tags.txt').write_text('Common biome tags copied from NeoForge 21.1.219, LGPL-2.1-only.\nSource: '+pinned['source']+'\nOriginal artifact SHA-256: '+pinned['sha256']+'\nMembership and optional compatibility references are unchanged; only the referenced subset is included.\n',encoding='utf-8')
    return {'source':pinned['source'],'sha256':pinned['sha256'],'tags':sorted(needed)}


def wild_plants(addon,aliases):
    states={name:block_item(addon,name) for name in sorted(NAMES)}
    names(addon,NAMES)
    for index,name in enumerate(sorted(NAMES)):
        texture='wild_rice_top' if name=='wild_rice' else name
        book_icon(addon,name,'farmersdelight:block/'+texture,chr(0xf120+index))
        source=read_json(FD/f'src/generated/resources/data/farmersdelight/loot_table/blocks/{name}.json')
        if name=='wild_rice':
            source=deepcopy(source);source['pools']=source['pools'][:1];source['pools'][0].pop('conditions')
        addon.json(f'data/{NS}/loot_table/wild_plants/{name}.json',convert_loot(source,aliases))
    configured={key.split(':',1)[1]:read_json(path) for key,path in generated_resources('worldgen/configured_feature').items()}
    placed={key.split(':',1)[1]:read_json(path) for key,path in generated_resources('worldgen/placed_feature').items()}
    modifiers={key.split(':',1)[1]:read_json(path) for key,path in generated_resources('neoforge/biome_modifier').items()}
    tags=common_biome_tags(addon,modifiers)
    from source_assets import block_tag
    addon.json(f'data/{NS}/tags/block/terrain.json',{'values':block_tag('terrain')})
    addon.changes.append({'path':'data/'+NS+'/loot_table/wild_plants/','kind':'source_wild_plants',
        'source':'Original WildCropBlock, WildRiceBlock, SandyShrubBlock, eight block loot tables and NeoForge 21.1.219 common biome tags pinned by SHA-256.',
        'detail':'Reuse original plant assets and names, native shears predicate and Fortune/explosion loot modifiers. Keep source random pools, rare produce and wild-rice paired-half requirement. FD plantable rice becomes canonical CNK rice seeds in wild-harvest loot, preserving planting acquisition alongside distinct culinary rice. Copy only referenced common biome tags, including optional compatibility entries. Gameplay and world-generation placement require separate runtime validation.'})
    return {'available':sorted(NAMES),'states':states,'stew_effects':{name:{'id':'minecraft:'+effect,'duration':duration} for name,(effect,duration) in STEW.items()},
        'configured':configured,'placed':placed,'modifiers':modifiers,'common_biome_tags':tags,
        'pending':['Runtime wild plant behavior, generation and native validation before promotion.']}


def stew_recipes(addon):
    from ingredients import MUSHROOMS
    rows=[]
    for plant,(effect,duration) in sorted(STEW.items()):
        name='suspicious_stew_from_'+plant;recipe=NS+':paper/'+name
        flower={'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':'minecraft:chiseled_bookshelf','predicates':{'minecraft:custom_data':{NS:{'id':plant}}}}]}}
        known={'trigger':'minecraft:recipe_unlocked','conditions':{'recipes':recipe}}
        addon.json(f'data/{NS}/advancement/recipes/paper/{name}.json',{'parent':'minecraft:recipes/root','criteria':{'has_flower':flower,'has_the_recipe':{'trigger':'minecraft:impossible'}},'requirements':[['has_flower','has_the_recipe']]})
        rows.append({'source_recipe':'minecraft:'+name,'recipe':recipe,'type':'minecraft:crafting_shapeless','canonical_output':'minecraft:suspicious_stew','quantity':1,
            'ingredient_groups':[['minecraft:bowl'],sorted(MUSHROOMS),sorted(MUSHROOMS),[NS+':'+plant]],'station':'crafting_table','group':'suspicious_stew',
            'stack':{'id':'minecraft:suspicious_stew','count':1,'components':{'minecraft:suspicious_stew_effects':[{'id':'minecraft:'+effect,'duration':duration}]}},
            'discovery':{'criteria':{'has_flower':flower,'has_the_recipe':known},'requirements':[['has_flower','has_the_recipe']]}})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/FarmsteadFeast.java','kind':'source_wild_flower_interactions',
        'source':'FD WildCropBlock FlowerBlock effects and durations; native 26.3 static suspicious-stew recipes, any two #minecraft:mushrooms and flower discovery; native Bee/MushroomCow interactions.',
        'detail':'Six distinct wild flowers retain FD suspicious-stew effects/durations in native crafting and brown-mooshroom feeding; source flowers also feed and tempt bees. Reuse native feeding/consumption/feedback/protection with canonical hand restoration, changing only the saved source stew effect after successful fresh feeding. Native recipe variants join the existing suspicious_stew book group and unlock from obtaining the matching flower. Shelf Mushroom is a valid mushroom; no extra cookbook crafting pages or fabricated visible items.'})
    return rows
