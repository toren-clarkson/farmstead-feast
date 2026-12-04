"""Original canvas pixels on the exact sign-model polygons used by FD's renderers."""
import math,shutil
from catalog import FD,CNK,ROOT,NS,read_json
from source_assets import model,names

COLORS='white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black'.split()
NAMES={prefix+kind for prefix in ['']+[color+'_' for color in COLORS] for kind in ['canvas_sign','hanging_canvas_sign']}
FACE={(0,0,-1):'north',(0,0,1):'south',(-1,0,0):'west',(1,0,0):'east',(0,1,0):'up',(0,-1,0):'down'}
PROJECTION={'north':(0,-1,1,-1),'south':(0,1,1,-1),'west':(2,1,1,-1),'east':(2,-1,1,-1),'up':(0,1,2,1),'down':(0,1,2,-1)}

def elements(tree,selected,scale,offset):
    result=[];axes=[scale,-scale,-scale]
    def visit(part,path,position):
        if part['scale']!=[1,1,1] or part['rotation'][0]!=0 or part['rotation'][2]!=0:raise ValueError('Unhandled source sign-model transformation')
        position=[a+b for a,b in zip(position,part['position'])]
        if part['rotation'][1] and part['children']:raise ValueError('Rotated source sign parent requires composed transforms')
        for cube in part['cubes']:
            polygons=[{'normal':[n*(1 if factor>0 else -1) for n,factor in zip(face['normal'],axes)],'vertices':[{'position':[offset[i]+axes[i]*(v['position'][i]+position[i]) for i in range(3)],'uv':[value*16 for value in v['uv']]} for v in face['vertices']]} for face in cube['faces']]
            points=[v['position'] for polygon in polygons for v in polygon['vertices']];low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)];faces={}
            for polygon in polygons:
                name=FACE[tuple(polygon['normal'])];s,sd,t,td=PROJECTION[name]
                if high[s]==low[s] or high[t]==low[t]:continue
                def coordinates(v):return ((v['position'][s]-low[s])/(high[s]-low[s]) if sd>0 else (high[s]-v['position'][s])/(high[s]-low[s]),(v['position'][t]-low[t])/(high[t]-low[t]) if td>0 else (high[t]-v['position'][t])/(high[t]-low[t]))
                first=next(v['uv'] for v in polygon['vertices'] if coordinates(v)==(0,0));last=next(v['uv'] for v in polygon['vertices'] if coordinates(v)==(1,1));uv=first+last
                for v in polygon['vertices']:
                    a,b=coordinates(v)
                    if abs(v['uv'][0]-(uv[0]+a*(uv[2]-uv[0])))>1e-6 or abs(v['uv'][1]-(uv[1]+b*(uv[3]-uv[1])))>1e-6:raise ValueError('Source sign UV requires a non-separable face transform')
                faces[name]={'uv':uv,'texture':'#canvas'}
            element={'from':[round(v,6) for v in low],'to':[round(v,6) for v in high],'faces':faces,'shade':False}
            if part['rotation'][1]:element['rotation']={'origin':[round(offset[i]+axes[i]*position[i],6) for i in range(3)],'axis':'y','angle':round(-math.degrees(part['rotation'][1]),3)}
            result.append(element)
        for name,child in part['children'].items():
            if path or name in selected:visit(child,path+'/'+name,position)
    visit(tree,'',[0,0,0]);return result

def signs(addon):
    atlas=read_json(CNK/'cnk/assets/minecraft/atlases/blocks.json')
    atlas['sources'].append({'type':'minecraft:directory','source':'entity/signs','prefix':'entity/signs/'})
    addon.json('assets/minecraft/atlases/blocks.json',atlas,asset=True)
    for identifier,tag in read_json(ROOT/'config/source-common-item-tags.json')['tags'].items():addon.json('data/c/tags/item/'+identifier.split(':')[1]+'.json',tag)
    source=read_json(ROOT/'config/source-sign-models.json');geometry={
        'standing':elements(source['standing'],{'sign','stick'},2/3,[8,8,8]),
        'wall':elements(source['standing'],{'sign'},2/3,[8,3,1]),
        'hanging':elements(source['hanging'],{'board','normalChains'},1,[8,10,8]),
        'attached':elements(source['hanging'],{'board','vChains'},1,[8,10,8]),
        'wall_hanging':elements(source['hanging'],{'board','plank','normalChains'},1,[8,10,8])}
    definitions={}
    for name in sorted(NAMES):
        hanging='hanging_canvas_sign' in name;color=name.removesuffix('hanging_canvas_sign' if hanging else 'canvas_sign').removesuffix('_');texture='entity/signs/'+('hanging/' if hanging else '')+'canvas'+('_'+color if color else '')
        components={'minecraft:item_name':{'translate':f'block.{NS}.{name}'},'minecraft:item_model':f'{NS}:{name}','minecraft:max_stack_size':64,
            'minecraft:cooking_fuel':{'burn_time':800 if hanging else 200,'speed_multiplier':1.0},'minecraft:custom_data':{NS:{'id':name},'smithed':{'ignore':{'functionality':True,'crafting':True}}}}
        carrier='minecraft:spruce_hanging_sign' if hanging else 'minecraft:spruce_sign'
        addon.json(f'data/{NS}/loot_table/materials/{name}.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':carrier,'modifier':[{'type':'minecraft:set_components','components':components},'cnk:tooltip']}]}]})
        model(addon,'farmersdelight:item/'+name);addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/{name}'}},asset=True)
        destination=addon.rp/f'assets/{NS}/textures/{texture}.png';destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(FD/f'src/main/resources/assets/farmersdelight/textures/{texture}.png',destination)
        for variant in ['hanging','attached','wall_hanging'] if hanging else ['standing','wall']:
            identifier=name+'_'+variant;addon.json(f'assets/{NS}/models/block/{identifier}.json',{'ambientocclusion':False,'textures':{'canvas':f'{NS}:{texture}','particle':f'{NS}:{texture}'},'elements':geometry[variant]},asset=True)
            addon.json(f'assets/{NS}/items/{identifier}.json',{'model':{'type':'minecraft:model','model':f'{NS}:block/{identifier}'}},asset=True)
        definitions[name]={'hanging':hanging,'dark':color in {'gray','purple','blue','brown','green','red','black'}}
    names(addon,NAMES)
    addon.changes.append({'path':'tools/canvas_signs.py','kind':'source_canvas_sign_models','source':source['source']+' '+source['source_client_url']+'; FD ModAtlases original canvas textures, CanvasSignRenderer/HangingCanvasSignRenderer, ModItems basicItem(), sign tags and default dark-background list.',
        'detail':'Convert the original baked cube polygons to JSON elements, preserving every source UV and visible part for standing/wall/ceiling/attached/wall-hanging variants. Original textures and item sprites are byte-identical. A minimally expanded owned display covers native spruce geometry while native text, editing, dye/glow/wax/waterlogging remain functional. Source max stack64, sign-tag fuel200/800 and dark-front defaults (both sides for hanging) are retained. Native editing-screen background, text vertical offset/darkening and break particles are documented client adaptations; no new painting, prose or nonfood cookbook pages.'})
    return {'available':sorted(NAMES),'definitions':definitions,'geometry':geometry,'source':source['source_client_url']}
