"""Import FD whole-dish states, original model stages, servings and break loot."""
from copy import deepcopy
import shutil
from catalog import FD,CNK,NS,ROOT,canonical,read_json,write_json,generated_resources
from feast_states import FEASTS,PIES
from food_content import add_discovery
from png_image import Raster,Image


def whole_id(name,aliases):
    return 'minecraft:pumpkin_pie' if name=='pumpkin_pie' else canonical('farmersdelight:'+name,aliases)


def whole_prototype(name,aliases):
    family=aliases.get(name,{}).get('target')
    components={'minecraft:item_name':{'translate':f'block.{NS}.{name}'},'minecraft:item_model':f'{NS}:whole_{name}',
        'minecraft:custom_data':{NS:{'id':'whole_'+name,'feast':name,'family':family or ''},'smithed':{'ignore':{'functionality':True,'crafting':True}}},
        'minecraft:profile':{'texture':'cnk:block/transparent_head'},'minecraft:tooltip_display':{'hidden_components':['minecraft:profile']},
        'minecraft:max_stack_size':1,'!minecraft:equippable':{},'!minecraft:food':{},'!minecraft:consumable':{},'!minecraft:use_remainder':{}}
    return {'id':'minecraft:player_head','count':1,'components':components}


def assets(addon,aliases):
    from native_food import prototype
    roots=[FD/'src/main/resources/assets/farmersdelight',FD/'src/generated/resources/assets/farmersdelight']
    def source(relative):
        for root in roots:
            if (root/relative).exists():return root/relative
        raise FileNotFoundError(relative)
    copied=set()
    def model(identifier):
        if not identifier.startswith('farmersdelight:') or identifier in copied:return
        copied.add(identifier);name=identifier.split(':')[1];data=read_json(source('models/'+name+'.json'))
        if data.get('parent','').startswith('farmersdelight:'):model(data['parent']);data['parent']=data['parent'].replace('farmersdelight:',NS+':')
        for key,value in data.get('textures',{}).items():
            if value.startswith('farmersdelight:'):
                tex=value.split(':')[1];target=addon.rp/f'assets/{NS}/textures/{tex}.png';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source('textures/'+tex+'.png'),target);data['textures'][key]=value.replace('farmersdelight:',NS+':')
        addon.json(f'assets/{NS}/models/{name}.json',data,asset=True)
    rows=[];font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    languages={p.name:read_json(p) for p in (roots[0]/'lang').glob('*.json')}
    for index,name in enumerate([*FEASTS,*PIES]):
        pie=name in PIES;identifier=whole_id(name,aliases);count=4 if pie else FEASTS[name][1]
        if name in FEASTS or name=='chocolate_pie':
            definition=whole_prototype(name,aliases)
            family=aliases.get(name,{}).get('target')
            if family:definition['components']['minecraft:item_name']=deepcopy(prototype(addon,family)['components']['minecraft:item_name'])
            if pie:definition['components']['minecraft:custom_data'][NS]['id']=name
            addon.json(f'data/{NS}/loot_table/food/{identifier.split(":")[1]}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':definition['id'],'modifier':[{'type':'minecraft:set_components','components':definition['components']},'cnk:tooltip']}]}]})
            texture=source('textures/item/'+name+'.png');target=addon.rp/f'assets/{NS}/textures/item/whole_{name}.png';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(texture,target)
            addon.json(f'assets/{NS}/models/item/whole_{name}.json',{'parent':'minecraft:item/generated','textures':{'layer0':f'{NS}:item/whole_{name}'}},asset=True)
            addon.json(f'assets/{NS}/items/whole_{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/whole_{name}'}},asset=True)
            if identifier.split(':')[1]!=f'whole_{name}':addon.json(f'assets/{NS}/items/{identifier.split(":")[1]}.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/whole_{name}'}},asset=True)
            icon=Raster.open(texture);Image.alpha_composite(Image.new('RGBA',icon.size,(0,0,0,1)),icon).save(addon.rp/f'assets/{NS}/textures/book/whole_{name}.png')
            char=chr(0xec00+index);font['providers'].append({'type':'bitmap','file':f'{NS}:book/whole_{name}.png','height':16,'ascent':15,'chars':[char]})
            add_discovery(addon,identifier,carrier=definition['id'])
            for filename,original in languages.items():
                path=addon.rp/f'assets/{NS}/lang/{filename}';lang=read_json(path) if path.exists() else {}
                label=original.get('block.farmersdelight.'+name,original.get('item.farmersdelight.'+name))
                if family:
                    family_name=definition['components']['minecraft:item_name'];base_lang=CNK/f'cnk/assets/cnk/lang/{filename}'
                    label=(read_json(base_lang) if base_lang.exists() else {}).get(family_name.get('translate'),aliases[name].get('canonical_name',label))
                if label:lang[f'block.{NS}.{name}']=label;lang[f'item.{NS}.{identifier.split(":")[1]}']=label
                if filename=='en_us.json':lang[f'book.item.{NS}.{identifier.split(":")[1]}']=char
                write_json(path,lang)
        states=read_json(source('blockstates/'+name+'.json'))['variants'];models={}
        for key,value in states.items():
            props=dict(v.split('=') for v in key.split(','));remaining=4-int(props['bites']) if pie else int(props['servings']);face=props['facing']
            model(value['model']);item_model=f'feasts/{name}/{remaining}'
            addon.json(f'assets/{NS}/items/{item_model}.json',{'model':{'type':'minecraft:model','model':value['model'].replace('farmersdelight:',NS+':')}},asset=True)
            models.setdefault(str(remaining),{})[face]={'model':f'{NS}:{item_model}','yaw':value.get('y',0)}
        loot=read_json(generated_resources('loot_table')['farmersdelight:blocks/'+name]);drops={}
        def condition(c,remaining):
            if c['condition']=='minecraft:block_state_property':return all(str(remaining)==v for k,v in c.get('properties',{}).items() if k=='servings')
            if c['condition']=='minecraft:inverted':return not condition(c['term'],remaining)
            raise ValueError('Unsupported feast drop condition: '+str(c))
        for remaining in range(count+1):
            drops[str(remaining)]=[]
            for pool in loot.get('pools',[]):
                if all(condition(c,remaining) for c in pool.get('conditions',[])):
                    for entry in pool['entries']:
                        if entry['type']!='minecraft:item':raise ValueError('Unsupported feast loot entry')
                        drops[str(remaining)].append(canonical(entry['name'],aliases))
        source_servings=[PIES[name] if pie else FEASTS[name][0]]*count
        if name=='rice_roll_medley_block':source_servings=['cod_roll','cod_roll','salmon_roll','salmon_roll','salmon_roll','kelp_roll_slice','kelp_roll_slice','kelp_roll_slice']
        from food_content import food_metadata
        metadata=food_metadata();servings=[canonical('farmersdelight:'+v,aliases) for v in source_servings]
        containers=[metadata[v]['remainder'] for v in source_servings]
        rows.append({'source':name,'item':identifier,'pie':pie,'servings':servings,'containers':containers,'leftovers':False if pie else FEASTS[name][2],'models':models,'drops':drops,'sneak_place':False})
    for filename,original in languages.items():
        path=addon.rp/f'assets/{NS}/lang/{filename}';lang=read_json(path)
        for key,value in original.items():
            if key.startswith('subtitles.farmersdelight.block.food.') or key=='block.farmersdelight.feast.use_container':lang[key.replace('farmersdelight',NS)]=value
        write_json(path,lang)
    write_json(font_path,font)
    addon.changes.append({'path':f'assets/{NS}/models/block/*feast*','kind':'source_feast_states','source':'FD FeastBlock, PieBlock, RiceRollMedleyBlock, original blockstates/models/textures and blocks loot tables.',
        'detail':'Reuse original FD model stages, portion order, whole-item textures and break drops. Whole feasts are marked preparation states of their canonical dish family; an ordinary single portion never matches a whole feast. Native invisible head carrier/display geometry follows the existing Camp Oven pattern; head collision differs from FD, custom comparator output and world light emission remain pending.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Feasts.java','kind':'native_particle_adaptation','source':'FD FeastBlock/PieBlock serving crumbs and GleamingSaladBlock sparkle probability.',
        'detail':'Use the original whole-item texture for vanilla item crumb particles and native end-rod sparkles in place of unregistered FD block/custom particle types. Serving sounds reuse FD event aliases. Gleaming Salad display brightness follows servings x3; actual world light and comparator output remain pending. Head collision and interaction bounding box are native-client adaptations.'})
    addon.feast_rows=rows
    addon.changes.append({'path':f'data/{NS}/advancement/cookbook/*/item.json','kind':'whole_feast_discovery_carrier',
        'source':'Whole feast item prototypes and original CNK inventory discovery/reward functions.',
        'detail':'Match the actual whole-feast carrier in discovery and toast icons, preserving exact custom identity and separate whole/portion flags. No reset of existing discoveries.'})
    return {'definitions':rows,'available':[r['item'].split(':')[1] for r in rows if r['item'].startswith(NS+':')],'limitations':['Native head collision differs from source voxel geometry. Source comparator output and Gleaming Salad world light remain pending; rendered client checks remain separate.']}


def sounds(addon):
    path=addon.rp/f'assets/{NS}/sounds.json';output=read_json(path)
    source=FD/'src/main/resources/assets/farmersdelight'
    for key,value in read_json(FD/'src/generated/resources/assets/farmersdelight/sounds.json').items():
        if not key.startswith('block.food.'):continue
        value=deepcopy(value)
        if 'subtitle' in value:value['subtitle']=value['subtitle'].replace('farmersdelight',NS)
        for sound in value['sounds']:
            name=sound['name']
            if sound.get('type')=='event':
                if ':' not in name:sound['name']='minecraft:'+name
                continue
            relative=name.split(':')[-1];target=addon.rp/f'assets/{NS}/sounds/{relative}.ogg';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/f'sounds/{relative}.ogg',target);sound['name']=f'{NS}:{relative}'
        output[key]=value
    write_json(path,output)
