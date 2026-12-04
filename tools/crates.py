"""FD crop crates, Rice Bags and Straw Bales, with original models and recipes."""
import shutil
from catalog import FD,NS,read_json,write_json

NAMES={crop+'_crate' for crop in ['carrot','potato','beetroot','cabbage','tomato','onion']}
STORAGE_NAMES={'rice_bag','straw_bale','rice_bale'}


def crates(addon):
    root=FD/'src/generated/resources/assets/farmersdelight'
    for name in sorted(NAMES|STORAGE_NAMES):
        components={'minecraft:item_name':{'translate':f'block.{NS}.{name}'},'minecraft:item_model':f'{NS}:{name}',
            'minecraft:custom_data':{NS:{'id':name},'smithed':{'ignore':{'functionality':True,'crafting':True}}},
            '!minecraft:cooking_fuel':{}}
        if name=='straw_bale':
            components.pop('!minecraft:cooking_fuel')
            components['minecraft:cooking_fuel']={'burn_time':1000,'speed_multiplier':1.0}
        addon.json(f'data/{NS}/loot_table/materials/{name}.json',{'pools':[{'rolls':1,'entries':[
            {'type':'minecraft:item','name':'minecraft:chiseled_bookshelf','modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        model=read_json(root/f'models/block/{name}.json')
        for key,value in model['textures'].items():
            relative=value.split(':')[1]+'.png';target=addon.rp/f'assets/{NS}/textures/{relative}'
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(FD/f'src/main/resources/assets/farmersdelight/textures/{relative}',target)
            model['textures'][key]=value.replace('farmersdelight:',NS+':')
        addon.json(f'assets/{NS}/models/block/{name}.json',model,asset=True)
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/{name}'}},asset=True)
    horizontal=read_json(root/'models/block/straw_bale_horizontal.json')
    horizontal['textures']={key:value.replace('farmersdelight:',NS+':') for key,value in horizontal['textures'].items()}
    addon.json(f'assets/{NS}/models/block/straw_bale_horizontal.json',horizontal,asset=True)
    addon.json(f'assets/{NS}/items/straw_bale_horizontal.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/straw_bale_horizontal'}},asset=True)
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        destination=addon.rp/f'assets/{NS}/lang/{path.name}';language=read_json(destination)
        for key,value in read_json(path).items():
            if key.removeprefix('block.farmersdelight.') in NAMES|STORAGE_NAMES:language[key.replace('farmersdelight',NS)]=value
        write_json(destination,language)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Crates.java','kind':'source_crop_crates',
        'source':'FD ModBlocks six crate registrations, original cube models/textures, source packing/unpacking recipes and survives_explosion block loot.',
        'detail':'Six distinct crop crates pack nine exact canonical crops and unpack into nine. Original models/names; native oak-plank backing retains full collision, mining/blast strength and piston movement. Persistent item-display anchors retain identity/custom names across chunk reload. A chiseled-bookshelf item carrier avoids vanilla plank crafting and village-workstation registration; placed blocks have no inventory. Fire cannot consume a crate; native backing can still influence nearby fire spread. Native plank break particles and a 0.2% display shell are client adaptations. No redundant cookbook pages.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Crates.java','kind':'source_rice_bag_and_straw_bale',
        'source':'FD Rice Bag and Straw Bale registrations, StrawBaleBlock/HayBlock, original vertical/horizontal models and blockstates, generated packing recipes and 1000-tick furnace fuel data.',
        'detail':'Reuse persistent storage-block placement and drops. Rice Bags pack nine canonical CNK rice with native wool strength/collision. Straw Bales pack nine Straw, retain all three placement axes, native hay fall reduction/fire behavior, original horizontal model and 1000-tick fuel. Restore canonical item model on break/pick regardless of placed axis. Preserve old crate keys and metadata. Native backing particles, Rice Bag neighboring fire influence and display-shell expansion remain client/environment adaptations; no redundant cookbook pages.'})
    return {'available':sorted(NAMES|STORAGE_NAMES),'packing_units':9,'carrier':'minecraft:oak_planks',
        'limitations':['Native plank particles and 0.2% display shell; native backing can influence neighboring fire spread. Rendered client acceptance remains separate.']}
