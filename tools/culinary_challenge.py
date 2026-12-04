"""Generate the source-style all-results challenge from the shipped recipe catalog."""
import re,json
from copy import deepcopy
from catalog import NS,CNK,ROOT,read_json,write_json
from advancements import Predicates

def culinary_challenge(addon,report,aliases):
    results=set()
    def collect(value):
        if isinstance(value,list):
            for row in value:collect(row)
        elif isinstance(value,dict):
            if 'canonical_output' in value:results.add(value['canonical_output'])
            for row in value.get('outputs',[]):
                if isinstance(row,dict) and 'item' in row:results.add(row['item'])
            for key,part in value.items():
                if key not in ['pending','culinary_challenge']:collect(part)
    collect(report)
    for path in (addon.dp/f'data/{NS}/function/cookbook/recipes').rglob('register.mcfunction'):
        match=re.search(r'register.page_name set value "(?:item|block)\.([a-z_]+)\.([a-z0-9_]+)"',path.read_text(encoding='utf-8'))
        if match:results.add(match[1]+':'+match[2])
    for row in report['feasts']['definitions']:results.update(row['servings'])
    results.update(value.replace('cnk:food/','cnk:') for key,value in report['brewery']['callbacks'].items() if key!='drinks/booze_wine/main')
    base=read_json(ROOT/'.cache/compiled-cnk/data-pack/data/cnk/advancement/visible/all_recipes.json')
    criteria=deepcopy(base['criteria'])
    mapper=Predicates(aliases,set(report['food_definitions'])|{p.stem for folder in ['food','materials','tools','seeds'] for p in (addon.dp/f'data/{NS}/loot_table/{folder}').glob('*.json')})
    for item in sorted(results):
        if item in criteria:continue
        predicate,_=mapper.item(item)
        if item.startswith('cnk:'):
            cnk=predicate.get('predicates',{}).get('minecraft:custom_data',{}).get('cnk',{})
            if 'ingredient' in cnk:predicate['predicates']['minecraft:custom_data']={'cnk':{'ingredient':{'type':cnk['ingredient']['type']}}}
        criteria[item]={'trigger':'minecraft:inventory_changed','conditions':{'items':[predicate]}}
    def identity(predicate):
        custom=predicate.get('predicates',{}).get('minecraft:custom_data',{})
        if custom.get(NS,{}).get('id'):return ('fsf',custom[NS]['id'])
        cnk=custom.get('cnk',{})
        if 'ingredient' in cnk:return ('cnk_food',cnk['ingredient']['type'])
        return (str(predicate.get('items')),json.dumps(cnk,sort_keys=True),json.dumps(predicate.get('components',{}).get('minecraft:custom_model_data'),sort_keys=True))
    seen={identity(criterion['conditions']['items'][0]):key for key,criterion in criteria.items()}
    native={}
    for root in [ROOT/'.cache/compiled-cnk/data-pack',addon.dp]:
        for namespace in ['cnk',NS]:
            folder=root/f'data/{namespace}/recipe'
            for path in folder.rglob('*.json'):native[namespace+':'+path.relative_to(folder).as_posix().removesuffix('.json')]=read_json(path)
    native_outputs={}
    for recipe,definition in sorted(native.items()):
        stack=definition.get('result')
        if not isinstance(stack,dict) or 'id' not in stack:continue
        components=stack.get('components',{});custom=components.get('minecraft:custom_data',{});predicate={'items':stack['id']}
        if custom.get(NS,{}).get('id'):predicate['predicates']={'minecraft:custom_data':{NS:{'id':custom[NS]['id']}}}
        elif 'ingredient' in custom.get('cnk',{}):predicate['predicates']={'minecraft:custom_data':{'cnk':{'ingredient':{'type':custom['cnk']['ingredient']['type']}}}}
        else:
            if custom.get('cnk'):predicate['predicates']={'minecraft:custom_data':{'cnk':custom['cnk']}}
            subset={key:components[key] for key in ['minecraft:item_model','minecraft:custom_model_data'] if key in components}
            if subset:predicate['components']=subset
        signature=identity(predicate)
        if signature not in seen:
            key='native/'+recipe.replace(':','/');criteria[key]={'trigger':'minecraft:inventory_changed','conditions':{'items':[predicate]}};seen[signature]=key
        native_outputs[recipe]=seen[signature]
    criteria['cnk:booze_wine']={'trigger':'minecraft:impossible'}
    _,icon=mapper.item(NS+':stuffed_hoglin')
    addon.json(f'data/{NS}/advancement/main/culinary_extravaganza.json',{'parent':NS+':main/root','display':{'icon':icon,'title':{'translate':'advancements.farmstead_feast.culinary_extravaganza.title'},'description':{'translate':'advancements.farmstead_feast.culinary_extravaganza.description'},'frame':'challenge','show_toast':True,'announce_to_chat':True,'hidden':False},'criteria':criteria,'requirements':[[k] for k in criteria]})
    path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(path);lang.update({'advancements.farmstead_feast.culinary_extravaganza.title':'Culinary Extravaganza','advancements.farmstead_feast.culinary_extravaganza.description':'Unlock every recipe in Farmstead Feast'});write_json(path,lang)
    addon.changes.append({'path':f'data/{NS}/advancement/main/culinary_extravaganza.json','kind':'user_requested_challenge','source':'User title; CNK Seasoned inventory criteria and native advancement progress.','detail':'Automatically derive unique recipe results from all integrated station/native catalogs and recipe registrations; retain CNK base criteria. Include all compiled native crafting/heating results, brewing drinks and the successful Booze Wine creature callback. Ignore wine timestamps in acquisition predicates. One persistent criterion per distinct result, visible native progress, no tick polling. Authored description.'})
    return {'criteria':len(criteria),'extension_results':sorted(results),'native_outputs':native_outputs,'completion_callbacks':['cnk:booze_wine'],'progress':'native advancement requirements; recipe results unlocked by acquisition'}
