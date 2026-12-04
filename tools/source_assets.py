"""Copy original FD model/texture dependencies without drawing replacement assets."""
import shutil
from catalog import FD,NS,read_json,write_json


def _path(identifier):
    namespace,relative=identifier.split(':',1)
    if namespace!='farmersdelight' or any(part in {'','.','..'} for part in relative.split('/')):
        raise ValueError('Expected a local FD resource identifier: '+identifier)
    return relative


def copy_texture(addon,identifier):
    texture=_path(identifier)
    for suffix in ['.png','.png.mcmeta']:
        source=FD/f'src/main/resources/assets/farmersdelight/textures/{texture}{suffix}'
        if source.exists():
            target=addon.rp/f'assets/{NS}/textures/{texture}{suffix}';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        elif suffix=='.png':raise FileNotFoundError(source)
    return identifier.replace('farmersdelight:',NS+':')


def model(addon,identifier,seen=None):
    relative=_path(identifier);seen=set() if seen is None else seen
    if relative in seen:return
    seen.add(relative)
    path=FD/f'src/generated/resources/assets/farmersdelight/models/{relative}.json'
    if not path.exists():path=FD/f'src/main/resources/assets/farmersdelight/models/{relative}.json'
    data=read_json(path)
    parent=data.get('parent','')
    if parent.startswith('farmersdelight:'):
        model(addon,parent,seen);data['parent']=parent.replace('farmersdelight:',NS+':')
    for key,value in data.get('textures',{}).items():
        if not value.startswith('farmersdelight:'):continue
        data['textures'][key]=copy_texture(addon,value)
    addon.json(f'assets/{NS}/models/{relative}.json',data,asset=True)
    if relative.startswith('block/') and not relative.split('/')[-1].startswith('template_'):
        addon.json(f'assets/{NS}/items/{relative}.json',{'model':{'type':'minecraft:model','model':f'{NS}:{relative}'}},asset=True)


def block(addon,name):
    state=read_json(FD/f'src/generated/resources/assets/farmersdelight/blockstates/{name}.json')
    def visit(value):
        if isinstance(value,list):return [visit(part) for part in value]
        if not isinstance(value,dict):return value
        result={key:visit(part) for key,part in value.items()}
        if isinstance(result.get('model'),str) and result['model'].startswith('farmersdelight:'):
            model(addon,result['model']);result['model']=result['model'].replace('farmersdelight:',NS+':')
        return result
    state=visit(state)
    model(addon,f'farmersdelight:item/{name}')
    addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/{name}'}},asset=True)
    return state


def block_item(addon,name,carrier='minecraft:chiseled_bookshelf',fuel=None):
    components={'minecraft:item_name':{'translate':f'block.{NS}.{name}'},'minecraft:item_model':f'{NS}:{name}',
        'minecraft:custom_data':{NS:{'id':name},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
    if fuel is None:components['!minecraft:cooking_fuel']={}
    else:components['minecraft:cooking_fuel']={'burn_time':fuel,'speed_multiplier':1.0}
    addon.json(f'data/{NS}/loot_table/materials/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
    return block(addon,name)


def names(addon,blocks):
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source=read_json(path);target=addon.rp/f'assets/{NS}/lang/{path.name}';data=read_json(target) if target.exists() else {}
        for name in blocks:
            key='block.farmersdelight.'+name
            if key in source:data[key.replace('farmersdelight',NS)]=source[key]
        write_json(target,data)


def block_tag(name,seen=None):
    seen=set() if seen is None else seen
    if name in seen:raise ValueError('Cyclic FD block tag: '+name)
    seen=seen|{name};result=[]
    for value in read_json(FD/f'src/generated/resources/data/farmersdelight/tags/block/{name}.json')['values']:
        if value.startswith('#farmersdelight:'):result+=block_tag(value.split(':',1)[1],seen)
        else:result.append(value.replace('farmersdelight:',NS+':'))
    return list(dict.fromkeys(result))


def book_icon(addon,name,texture,character):
    from png_image import Raster,Image
    from food_content import add_discovery
    add_discovery(addon,NS+':'+name,carrier='minecraft:chiseled_bookshelf')
    texture_source=FD/f'src/main/resources/assets/farmersdelight/textures/{_path(texture)}.png'
    image=Raster.open(texture_source)
    book_target=addon.rp/f'assets/{NS}/textures/book/{name}.png';book_target.parent.mkdir(parents=True,exist_ok=True)
    Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(book_target)
    path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(path)
    font['providers'].append({'type':'bitmap','file':f'{NS}:book/{name}.png','ascent':15,'height':16,'chars':[character]});write_json(path,font)
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source=read_json(path);target=addon.rp/f'assets/{NS}/lang/{path.name}';data=read_json(target) if target.exists() else {}
        key='block.farmersdelight.'+name
        if key in source:data['item.'+NS+'.'+name]=source[key]
        if path.name=='en_us.json':data['book.item.'+NS+'.'+name]=character
        write_json(target,data)
    addon.changes.append({'path':book_target.relative_to(addon.rp).as_posix(),'kind':'source_block_book_icon','source':texture_source.relative_to(FD).as_posix(),'detail':'Reuse original block-item texture pixels and translated block name; only transparent padding gets alpha=1 for the original cookbook font contract.'})
