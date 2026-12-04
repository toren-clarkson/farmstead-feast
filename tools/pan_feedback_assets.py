"""Client-only Pan feedback: FD's orange 13px bar and twelve-tick flip motion."""
import math
from copy import deepcopy
from catalog import CNK,NS,read_json
from png_image import Raster


def assets(addon):
    icon=Raster.open(CNK/'cnk/assets/cnk/textures/item/pan.png')
    entries=[]
    for progress in range(14):
        image=Raster(icon.size,bytearray(icon.pixels));w,h=image.size
        assert (w,h)==(16,16),'Pan progress follows vanilla GUI bar coordinates'
        for y in [13,14]:
            for x in range(2,16):
                i=(y*w+x)*4;image.pixels[i:i+4]=bytes((0,0,0,255))
        for x in range(2,2+progress):
            i=(13*w+x)*4;image.pixels[i:i+4]=bytes((255,139,79,255))
        path=f'pan_feedback/{progress}'
        image.save(addon.rp/f'assets/{NS}/textures/item/{path}.png')
        addon.json(f'assets/{NS}/models/item/{path}.json',{'parent':'minecraft:item/generated','textures':{'layer0':f'{NS}:item/{path}'}},asset=True)
        entries.append({'threshold':progress,'model':{'type':'minecraft:model','model':f'{NS}:item/{path}'}})
    gui={'type':'minecraft:range_dispatch','property':'minecraft:custom_model_data','index':0,'entries':entries,'fallback':entries[0]['model']}
    base=read_json(CNK/'cnk/assets/cnk/models/block/pan.json');frames=[]
    for frame in range(13):
        display=deepcopy(base['display']);a=frame/12
        for hand in ['firstperson_righthand','firstperson_lefthand']:
            display[hand]['rotation'][0]-=math.sin(a*math.tau)*15
            display[hand]['translation'][2]-=math.sin(a*math.pi)*3.2
        name=f'item/pan_flip/{frame}'
        addon.json(f'assets/{NS}/models/{name}.json',{'parent':'cnk:block/pan','display':display},asset=True)
        frames.append({'threshold':frame,'model':{'type':'minecraft:model','model':f'{NS}:{name}'}})
    held={'type':'minecraft:range_dispatch','property':'minecraft:custom_model_data','index':1,'entries':frames,'fallback':frames[0]['model']}
    addon.json(f'assets/{NS}/items/pan_feedback.json',{'model':{'type':'minecraft:select','property':'minecraft:display_context','cases':[{'when':'gui','model':gui}],'fallback':held}},asset=True)
    addon.changes.append({'path':f'assets/{NS}/items/pan_feedback.json','kind':'held_pan_feedback',
        'source':'CNK original Pan item/block artwork; FD SkilletItem.getBarWidth/getBarColor, FLIP_TIME=12, SkilletItemRenderer pan wobble equations.',
        'detail':'Orange #FF8B4F bar rendered onto client-only Pan GUI models, preserving real durability. Twelve-tick model frames apply FD first-person pan wobble on attack. Vanilla clients cannot reproduce FD custom arm pose or render a freely rotating ingredient inside the held model; those remain pending. No persistent item/model changes.'})
