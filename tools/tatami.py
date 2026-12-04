"""Original full-block Tatami assets, state variants and canonical material recipe."""
import shutil
from catalog import FD,NS,read_json,write_json


def tatami(addon):
    generated=FD/'src/generated/resources/assets/farmersdelight';original=FD/'src/main/resources/assets/farmersdelight'
    variants=read_json(generated/'blockstates/tatami.json')['variants']
    for name in ['tatami_half','tatami_even','tatami_odd']:
        path=generated/f'models/block/{name}.json'
        model=read_json(path if path.exists() else original/f'models/block/{name}.json')
        if model['parent']=='block/block':model['parent']='minecraft:block/block'
        for key,texture in model['textures'].items():
            relative=texture.split(':')[1]+'.png';target=addon.rp/f'assets/{NS}/textures/{relative}';target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(original/f'textures/{relative}',target);model['textures'][key]=texture.replace('farmersdelight:',NS+':')
        addon.json(f'assets/{NS}/models/block/{name}.json',model,asset=True)
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/{name}'}},asset=True)
    addon.json(f'assets/{NS}/items/tatami.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/tatami_half'}},asset=True)
    components={'minecraft:item_name':{'translate':f'block.{NS}.tatami'},'minecraft:item_model':f'{NS}:tatami',
        'minecraft:custom_data':{NS:{'id':'tatami'},'smithed':{'ignore':{'functionality':True,'crafting':True}}},
        'minecraft:cooking_fuel':{'burn_time':400,'speed_multiplier':1.0}}
    addon.json(f'data/{NS}/loot_table/materials/tatami.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:chiseled_bookshelf','modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
    for path in (original/'lang').glob('*.json'):
        key='block.farmersdelight.tatami';source=read_json(path)
        if key in source:
            target=addon.rp/f'assets/{NS}/lang/{path.name}';language=read_json(target);language[key.replace('farmersdelight',NS)]=source[key];write_json(target,language)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Crates.java','kind':'source_tatami_blocks',
        'source':'FD TatamiBlock placement/pairing/updateShape, original twelve blockstate variants, three cube models/textures, tatami recipe and 400-tick fuel map.',
        'detail':'Two Canvas and two Straw produce two Tatami blocks. Preserve six clicked-face directions, automatic two-block pairing, sneak-separated placement, partner break cleanup, saved state, piston movement and named canonical drops/picks. Use native wool collision/base mining strength and source 400-tick fuel; preserve old crate keys. Original pixels/models remain intact; qualify the vanilla block/block parent explicitly. Native wool shears/vibration behavior, particles, backing influence on nearby fire and a 0.2% display shell remain adaptations; client rendering is separate. Mat/slab variants remain pending. No redundant nonfood cookbook pages.'})
    return {'available':['tatami'],'variants':variants,'fuel_ticks':400}
