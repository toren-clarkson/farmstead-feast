"""FD cabinet assets/items; native barrels retain the source storage mechanics."""
import shutil
from catalog import FD, NS, read_json, write_json

WOODS = 'oak spruce birch jungle acacia dark_oak mangrove cherry bamboo crimson warped'.split()
NAMES = {wood + '_cabinet' for wood in WOODS}


def cabinets(addon):
    source = FD/'src/generated/resources/assets/farmersdelight'
    textures = FD/'src/main/resources/assets/farmersdelight/textures'
    for name in sorted(NAMES):
        components = {'minecraft:item_name': {'translate':f'block.{NS}.{name}'},
                      'minecraft:item_model': f'{NS}:{name}',
                      'minecraft:custom_data': {NS:{'id':name},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        if name in {'crimson_cabinet','warped_cabinet'}:
            components['!minecraft:cooking_fuel']={}
        else:
            components['minecraft:cooking_fuel']={'burn_time':300,'speed_multiplier':1.0}
        addon.json(f'data/{NS}/loot_table/materials/{name}.json', {'pools':[{'rolls':1,'entries':[
            {'type':'minecraft:item','name':'minecraft:barrel','modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        for suffix in ['', '_open']:
            model = read_json(source/f'models/block/{name}{suffix}.json')
            for key, value in model['textures'].items():
                relative = value.split(':')[1]+'.png'
                target = addon.rp/f'assets/{NS}/textures/{relative}'
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(textures/relative,target)
                model['textures'][key]=value.replace('farmersdelight:',NS+':')
            addon.json(f'assets/{NS}/models/block/{name}{suffix}.json',model,asset=True)
            addon.json(f'assets/{NS}/items/{name}{suffix}.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/{name}{suffix}'}},asset=True)
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        target=addon.rp/f'assets/{NS}/lang/{path.name}'
        language=read_json(target) if target.exists() else {}
        for key,value in read_json(path).items():
            if key=='container.farmersdelight.cabinet' or any(key=='block.farmersdelight.'+name for name in NAMES):
                language[key.replace('farmersdelight',NS)]=value
        write_json(target,language)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Cabinets.java','kind':'source_cabinet_storage',
        'source':'FD CabinetBlock, CabinetBlockEntity, eleven generated cabinet recipes, block loot, original open/closed models and textures.',
        'detail':'Use a native barrel for identical 27-slot storage, full-cube collision, mining strength, hopper/comparator integration, piglin anger and persistent contents. Enforce source horizontal facing and Cabinet title; return the correct cabinet/custom name on break and scatter contents independently. Original opaque FD cube models cover the carrier at scale 1.002 to avoid z-fighting. Native barrel particles, wood-specific block sounds and open/close subtitles remain cosmetic adaptations; opening audio is the same barrel event used by FD. No cookbook pages for furniture.'})
    return {'available':sorted(NAMES),'carrier':'minecraft:barrel','slots':27,
            'limitations':['Display shell enlarged by 0.2% to cover the native barrel without z-fighting.',
                           'Native barrel particles, wood-specific block sounds and open/close subtitles; FD uses the same barrel opening/closing audio.']}
