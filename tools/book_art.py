"""Install dedicated generated cookbook drawings, independently of item models."""

import shutil

from catalog import NS, ROOT, read_json, write_json
from png_image import Raster


def install_source_marker(addon):
    from book_layout import bitmap_advance
    target=addon.rp/f'assets/{NS}/textures/book/stations/pan.png'
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'artwork/stations/pan.png',target)
    icon={'type':'bitmap','file':f'{NS}:book/stations/pan.png','height':8,'ascent':6,'chars':['\ue900']}
    width=bitmap_advance(icon,'\ue900',addon.rp/'assets')
    addon.json(f'assets/{NS}/font/book_source.json',{'providers':[icon,{'type':'space','advances':{'\ue901':9-width}}]},asset=True)
    for path in (addon.rp/f'assets/{NS}/lang').glob('*.json'):
        language=read_json(path);language[f'{NS}.source']='Farmstead Feast';language[f'book.{NS}.source']='\ue900\ue901';write_json(path,language)
    addon.changes.append({'path':f'assets/{NS}/font/book_source.json','kind':'cookbook_source_marker',
        'source':'Existing generated CNK-style Pan station drawing, original CNK 9px source-marker advance and user-provided Farmstead Feast name.',
        'detail':'Show a small Pan marker and Farmstead Feast hover on every extension recipe page. Scale the existing drawing through its font provider; preserve navigation width and original CNK page attribution. Use default text font for the source hover.'})


def install_station_art(addon):
    widths = {}
    for name in ['pan', 'crafting_table']:
        source = ROOT / f'artwork/stations/{name}.png'
        image = Raster.open(source)
        if image.size != (64, 64):
            raise ValueError('Cookbook station art must be 64x64')
        target = addon.rp / f'assets/{NS}/textures/book/stations/{name}.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        widths[name] = max(x + 1 for y in range(64) for x in range(64) if image.pixels[(y * 64 + x) * 4 + 3])
        addon.changes.append({'path': str(target.relative_to(addon.rp)), 'kind': 'generated_station_art',
            'source': 'Image generation using the original CNK cooking pot, cutting board and mixing bowl illustrations for style. Pan: artwork/source/station-atlas.png. Crafting-table cube: artwork/source/crafting-table-cube.png, with the actual Minecraft cube as the object reference.',
            'detail': 'Dedicated illustrated station, not an item sprite/model. Nearest-neighbor import to transparent 64x64, fit within 56x56, quantize to the original book palette, preserve empty margins and the standard station advance.'})
    return widths
