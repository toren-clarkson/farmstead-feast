"""Source-exact native recipes for the authorized Paper companion."""
from copy import deepcopy
from catalog import ROOT,CNK,NS,canonical,generated_resources,read_json,write_json
from ingredients import ingredient_pattern
from native_food import prototype
from station_recipes import station_prototype
from itertools import product
from functools import lru_cache


@lru_cache(maxsize=1)
def nested_cnk_loot():
    """Index semantic IDs too: Candy Cane lives at food/candy/cane.json."""
    result={}
    for p in (ROOT/'.cache/compiled-cnk/data-pack/data/cnk/loot_table').rglob('*.json'):
        data=read_json(p)
        for pool in data.get('pools',[]):
            for entry in pool.get('entries',[]):
                for m in entry.get('modifier',[]):
                    if not isinstance(m,dict):continue
                    c=m.get('components',{});kind=c.get('minecraft:custom_data',{}).get('cnk',{}).get('ingredient',{}).get('type')
                    if kind and entry.get('type')=='minecraft:item':result.setdefault(kind,p)
    return result


def unlock(addon,identifier,recipe_id,mapper,resolver,source=None):
    if source is None:source=next((read_json(p) for p in generated_resources('advancement').values() if identifier in read_json(p).get('rewards',{}).get('recipes',[])),None)
    if source is None:raise ValueError('Missing original native recipe discovery: '+identifier)
    criteria,names={},{}
    for key,criterion in source['criteria'].items():
        names[key]=[];trigger=criterion['trigger'];conditions=deepcopy(criterion.get('conditions',{}))
        if trigger=='minecraft:recipe_unlocked':
            # Plugin recipes do not exist while the datapack registry freezes.
            # The companion awards this criterion on actual recipe discovery.
            criteria[key]={'trigger':'minecraft:impossible'};names[key]=[key];continue
        if trigger!='minecraft:inventory_changed':raise ValueError('Unsupported source unlock trigger: '+trigger)
        choices=[]
        for predicate in conditions.get('items',[]):
            if isinstance(predicate.get('items'),str) and predicate['items'].startswith('#'):
                choices.append([mapper.item(value)[0] for value in resolver.resolve({'tag':predicate['items'][1:]})])
            else:choices.append(mapper.alternatives(predicate))
        for index,variant in enumerate(product(*choices)):
            name=key+'_'+str(index);converted=deepcopy(conditions);converted['items']=list(variant)
            criteria[name]={'trigger':trigger,'conditions':converted};names[key].append(name)
    requirements=[[variant for key in group for variant in names[key]] for group in source['requirements']]
    if any(not group for group in requirements):raise ValueError('Empty converted discovery requirement')
    addon.json(f'data/{NS}/advancement/recipes/paper/{identifier.split(":")[1]}.json',{'parent':'minecraft:recipes/root',
        'criteria':criteria,'requirements':requirements})
    return {'criteria':source['criteria'],'requirements':source['requirements']}


def paper_recipes(addon,aliases,resolver,book,available,metadata,handled):
    available=available|{'tree_bark','straw','canvas','rice_panicle'}
    active,pending=[],[]
    from advancements import Predicates
    mapper=Predicates(aliases,available|{'tree_bark','straw'})
    supported={'minecraft:crafting_shaped','minecraft:crafting_shapeless','minecraft:smelting','minecraft:smoking','minecraft:blasting','minecraft:campfire_cooking'}
    for identifier,path in sorted(generated_resources('recipe').items()):
        source=read_json(path)
        if source['type'] not in supported or identifier in handled:continue
        result=source.get('result',{})
        if not isinstance(result,dict):continue
        original=result.get('id','');name=original.split(':')[-1]
        target=canonical(original,aliases)
        if name.endswith('_block') and target.split(':')[1] not in available:continue
        if target.startswith(NS+':') and (target.split(':')[1] not in available or metadata.get(name,{}).get('special_consumer')):continue
        # Canonical native vanilla results are permitted (bread, knife nuggets).
        try:
            raw=source['ingredients'] if 'ingredients' in source else list(source['key'].values()) if 'key' in source else [source['ingredient']]
            groups=[resolver.resolve(value) for value in raw]
            for group in groups:
                for value in group:
                    if value.startswith(NS+':') and value.split(':')[1] not in available:raise ValueError('Missing ingredient behavior: '+value)
            recipe_id=f'{NS}:paper/'+identifier.split(':')[1]
            row={'source_recipe':identifier,'recipe':recipe_id,'type':source['type'],'canonical_output':target,
                'quantity':result.get('count',1),'ingredient_groups':[sorted(g) for g in groups],
                'cooking_ticks':source.get('cookingtime'),'experience':source.get('experience',0.0)}
            if 'pattern' in source:
                row['pattern']=source['pattern'];row['keys']={k:sorted(resolver.resolve(v)) for k,v in source['key'].items()}
                book_groups=[resolver.resolve(source['key'][c]) for line in source['pattern'] for c in line if c!=' ']
            else:book_groups=groups
            if source['type'] in ['minecraft:smelting','minecraft:smoking','minecraft:blasting','minecraft:campfire_cooking']:
                station={'minecraft:smelting':'furnace','minecraft:smoking':'smoker','minecraft:blasting':'blast_furnace','minecraft:campfire_cooking':'campfire'}[source['type']]
            else:station='crafting_table'
            row['discovery']=unlock(addon,identifier,recipe_id,mapper,resolver)
            book.register('paper/'+identifier.split(':')[1],target,book_groups,station,'staple',row['quantity'],compress=True)
            row['station']=station
            active.append(row)
        except (KeyError,ValueError) as error:
            pending.append({'source_recipe':identifier,'reason':str(error)})
    # FD DoughRecipe uses one wheat slot, any positive number of water slots,
    # and returns every water stack intact. CustomRecipe has no source unlock.
    target=canonical('farmersdelight:wheat_dough',aliases)
    for buckets in range(1,9):
        active.append({'source_recipe':'farmersdelight:wheat_dough_from_water',
            'recipe':f'{NS}:paper/wheat_dough_from_water/{buckets}',
            'type':'minecraft:crafting_shapeless','canonical_output':target,'quantity':1,
            'ingredient_groups':[['minecraft:wheat']]+[['minecraft:water_bucket']]*buckets,
            'cooking_ticks':None,'experience':0,'station':'crafting_table',
            'keep_water':True,'special_always_known':True,'discovery':{'criteria':{}}})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/CraftingRemainders.java','kind':'source_special_dough_recipe','source':'FD DoughRecipe.matches, assemble, getRemainingItems and canCraftInDimensions.','detail':'One wheat slot and 1..8 water bucket slots produce one canonical CNK dough, returning all water stacks intact including names/components. Supports native player/table/crafter matrices; reject extra wheat slots, other buckets and unrelated items. Adapt the hidden always-known special recipe into one grouped native recipe-book entry with eight alternatives.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/FarmsteadFeast.java','kind':'source_recycling_and_milk_recombination','source':'FD generated gold_nugget_from_blasting_knife, iron_nugget_from_blasting_knife and milk_bucket_from_bottles recipes.','detail':'Recycle canonical CNK iron/golden knives in a real blast furnace for one nugget, 100 actual ticks and 0.1 XP. Four canonical milk bottles and one bucket produce one milk bucket, returning the four glass bottles. Native recipe book only; cookbook icon availability no longer blocks omitted native-station recipes.'})
    addon.paper_recipe_rows=active
    return {'implemented':active,'pending':pending,'requires':'FarmsteadFeast Paper companion',
        'validation':'Build/command validation is recorded separately; connected server/player testing is not implied by registration metadata.'}


def item_definition(addon,identifier):
    ns,name=identifier.split(':',1)
    if identifier=='minecraft:water':return {'id':'minecraft:water_bucket','count':1}
    if ns=='minecraft':return {'id':identifier,'count':1}
    if identifier==NS+':camp_oven':
        from camp_oven import prototype as camp_prototype
        return camp_prototype()
    if ns=='cnk' and name in ['cooking_pot','cutting_board','stove']:return station_prototype(name)
    try:return prototype(addon,identifier)
    except FileNotFoundError:
        from advancements import Predicates
        mapper=Predicates({},set())
        path=mapper.base_loot.get(name) or nested_cnk_loot().get(name)
        if not path:raise ValueError('Missing real canonical item: '+identifier)
        data=read_json(path);entry=data['pools'][0]['entries'][0]
        components=deepcopy(next(m['components'] for m in entry['modifier'] if isinstance(m,dict) and m.get('type')=='minecraft:set_components'))
        if 'minecraft:lore' not in components:components['minecraft:lore']=deepcopy(read_json(CNK/'cnk/data/cnk/item_modifier/tooltip.json')['lore'])
        return {'id':entry['name'],'count':1,'components':components}


def manifest(addon,report):
    recipes=report.get('paper_recipes',{}).get('implemented',[])
    identifiers=set(r['canonical_output'] for r in recipes)
    from consumer_items import consumer_specs
    from catalog import inventory
    consumers=consumer_specs(inventory()['merges'])
    consumers.update(report.get('trails_tales',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('trails_tales',{}).get('available',[]))
    consumers.update(report.get('nethers_delight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('nethers_delight',{}).get('available',[]))
    consumers.update(report.get('vintage_delight',{}).get('consumers',{}))
    consumers.update(report.get('veggies_delight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('veggies_delight',{}).get('available',[]))
    identifiers.update(NS+':'+name for name in report.get('vintage_delight',{}).get('available',[]))
    consumers.update(report.get('dumplings_delight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('dumplings_delight',{}).get('available',[]))
    ferments=report.get('vintage_delight',{}).get('fermenting',[])
    for row in ferments:
        row['stack']=item_definition(addon,row['canonical_output'])
        if len(row['outputs'])>1:
            secondary=row['outputs'][1];row['secondary_stack']=item_definition(addon,secondary['item']);row['secondary_stack']['count']=secondary['count']
        identifiers.update(v for g in row['ingredient_groups'] for v in g)
    consumers.update(report.get('barbeques_delight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('barbeques_delight',{}).get('available',[]))
    consumers.update(report.get('ends_delight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('ends_delight',{}).get('available',[]))
    consumers.update(report.get('moredelight',{}).get('consumers',{}))
    identifiers.update(NS+':'+name for name in report.get('moredelight',{}).get('available',[]))
    identifiers.update(consumers)
    identifiers.add(NS+':horse_feed')
    feast_rows=report['feasts']['definitions']
    identifiers.update(row['item'] for row in feast_rows)
    identifiers.update(item for row in feast_rows for item in row['servings'])
    identifiers.update(item for row in feast_rows for drops in row['drops'].values() for item in drops)
    ovens=report.get('camp_oven',{})
    oven_rows=ovens.get('implemented_definitions',[])+ovens.get('cnk_compatibility',[])
    for row in oven_rows:
        final=item_definition(addon,row['canonical_output'])
        if row['serving_container'] and 'minecraft:consumable' in final.get('components',{}):
            final['components'].setdefault('minecraft:use_remainder',item_definition(addon,row['serving_container']))
        row['stack']=final
    identifiers.update([NS+':dog_food',NS+':melon_popsicle',NS+':camp_oven'])
    identifiers.update(NS+':'+name for name in report['cabinets']['available'])
    identifiers.update(NS+':'+name for name in report['canvas_signs']['available'])
    identifiers.update(NS+':'+name for name in report['crates']['available'])
    identifiers.update(report['composting']['implemented'])
    identifiers.update(['cnk:diamond_knife','cnk:netherite_knife'])
    identifiers.update(row['item'] for row in report['trades']['offers'])
    identifiers.update(item for role in report['animal_food'].values() for item in role['items'])
    identifiers.update(v for r in oven_rows for g in r['ingredient_groups'] for v in g)
    identifiers.update(r['canonical_output'] for r in oven_rows)
    identifiers.update(r['serving_container'] for r in oven_rows if r['serving_container'])
    identifiers.update(v for r in recipes for group in r['ingredient_groups'] for v in group)
    items={}
    for identifier in sorted(identifiers):
        definition=item_definition(addon,identifier)
        ns,name=identifier.split(':',1)
        components=definition.get('components',{})
        if ns==NS:selector={'farmstead_feast':{'id':name}}
        elif ns=='cnk':
            cnk=components.get('minecraft:custom_data',{}).get('cnk',{})
            selector={'cnk':{'ingredient':{'type':cnk['ingredient']['type']}}} if 'ingredient' in cnk else {'cnk':cnk}
        else:selector={}
        items[identifier]={'stack':definition,'selector':selector,'model':components.get('minecraft:item_model')}
    # Runtime outputs use the final branded component definitions.
    write_json(ROOT/'plugin/src/main/resources/recipes.json',{'version':read_json(ROOT/'project.json')['version'],'items':items,'recipes':recipes,'camp_oven':oven_rows,'fermenting_jar':ferments,'consumers':consumers,'horse_feed_users':report['consumer_effects']['horse_feed_users'],'feasts':feast_rows,'cabinets':report['cabinets']['available'],'crates':report['crates']['available'],'tatami':report['tatami']['variants'],'mats':report['mats'],'baskets':report['baskets'],'canvas_signs':report['canvas_signs'],'ropes':report['ropes'],'rice_bale':report['rice']['variants'],'soils':report['soils'],'colonies':report['colonies'],'wild_plants':report['wild_plants'],'villages':report['villages'],'compostables':report['composting']['implemented'],'trades':report['trades']['offers'],'animal_food':report['animal_food'],'placements':report['advancements']['placements']})
