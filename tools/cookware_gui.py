"""Fit original FD GUI pixels to vanilla's fixed three-row container slots."""
from catalog import FD,NS
from png_image import Image,Raster


def assets(addon):
    source=Raster.open(FD/'src/main/resources/assets/farmersdelight/textures/gui/cooking_pot.png')
    def copy(dst,src,x,y,w,h,at_x,at_y):
        for row in range(h):
            start=((y+row)*src.size[0]+x)*4;out=((at_y+row)*dst.size[0]+at_x)*4
            dst.pixels[out:out+w*4]=src.pixels[start:start+w*4]
    background=Image.new('RGBA',(176,166),(198,198,198,255))
    copy(background,source,0,0,176,166,0,0)
    # Clear the source station area, retaining the complete original inventory/frame.
    for y in range(16,72):
        for x in range(7,169):
            i=(y*176+x)*4;background.pixels[i:i+4]=bytes((198,198,198,255))
    for old_x,old_y,new_x,new_y in [(29,16,25,17),(47,16,43,17),(65,16,61,17),
            (29,34,25,35),(47,34,43,35),(65,34,61,35),
            (91,54,97,53),(123,54,133,53)]:
        copy(background,source,old_x,old_y,18,18,new_x,new_y)
    copy(background,source,118,17,28,32,129,12)
    copy(background,source,109,54,12,18,120,53)
    copy(background,source,89,25,24,17,88,26)
    copy(background,source,47,55,17,15,44,54)
    providers=[{'type':'space','advances':{'\ue800':-8,'\ue801':-169}}]
    for heated in range(2):
        for progress in range(25):
            image=Raster(background.size,bytearray(background.pixels))
            if heated:copy(image,source,176,0,17,15,44,54)
            if progress:copy(image,source,176,15,progress,17,88,26)
            name=f'gui/camp_oven/{heated}_{progress}.png'
            image.save(addon.rp/f'assets/{NS}/textures/{name}')
            providers.append({'type':'bitmap','file':f'{NS}:{name}','height':166,'ascent':13,'chars':[chr(0xe810+heated*25+progress)]})
    addon.json(f'assets/{NS}/font/camp_oven_gui.json',{'providers':providers},asset=True)
    addon.json(f'assets/{NS}/items/gui_empty.json',{'model':{'type':'minecraft:empty'}},asset=True)
    addon.changes.append({'path':f'assets/{NS}/textures/gui/camp_oven','kind':'station_gui',
        'source':'Original FD textures/gui/cooking_pot.png and CookingPotScreen heat/progress regions.',
        'detail':'Original pixels rearranged to vanilla three-row chest slot coordinates: six inputs, read-only meal, bowl and served result. Original heat icon and 24px arrow animate through title-font frames. No new prose or artwork. Vanilla client fixes slot positions; exact mod screen coordinates require a client mod.'})
