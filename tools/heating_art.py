"""Dedicated generated cookbook heating illustrations with original geometry."""
import shutil
from catalog import ROOT,NS,read_json,write_json
from png_image import Raster


def heating_art(addon,book):
    font_path=addon.rp/f'assets/{NS}/font/icons.json'
    lang_path=addon.rp/f'assets/{NS}/lang/en_us.json'
    font,language=read_json(font_path),read_json(lang_path)
    spacing={}
    for i,name in enumerate(['furnace','smoker','campfire']):
        source=ROOT/f'artwork/stations/{name}.png'
        image=Raster.open(source)
        if image.size!=(64,64):
            raise ValueError('Heating illustration must match the original 64x64 book area')
        width=max(x+1 for y in range(64) for x in range(64) if image.pixels[(y*64+x)*4+3])
        target=addon.rp/f'assets/{NS}/textures/book/stations/{name}.png'
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        icon,pad=chr(0xe620+i),chr(0xe630+i)
        spacing[pad]=64-width
        font['providers'].append({'type':'bitmap','file':f'{NS}:book/stations/{name}.png','ascent':63,'height':64,'chars':[icon]})
        language[f'book.cnk.{name}']=icon+pad
        book.station_fonts[name]=f'{NS}:icons'
        addon.changes.append({'path':str(target.relative_to(addon.rp)),'kind':'generated_station_art',
            'source':'Image generation with original CNK pot, cutting board and bowl drawings plus actual Minecraft furnace, smoker and campfire texture references; artwork/source/heating-generation-references.png and heating-reference-provenance.json.',
            'detail':'New dedicated heating-method illustration from heating-atlas.png; transparent 64x64, nearest-neighbor sampling, fit within 56x56, quantize to original cookbook palette. Preserve standard station glyph advance. No new player-facing prose or enlarged item models.'})
    font['providers'].insert(0,{'type':'space','advances':spacing})
    write_json(font_path,font)
    write_json(lang_path,language)
    book.added_icons.update(language)


def nether_star_board(addon,book,recipe):
    source=ROOT/'artwork/stations/nether_star_board.png'
    target=addon.rp/f'assets/{NS}/textures/book/stations/nether_star_board.png'
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    image=Raster.open(source);assert image.size==(64,64)
    width=max(x+1 for y in range(64) for x in range(64) if image.pixels[(y*64+x)*4+3])
    addon.json(f'assets/{NS}/font/nether_star_board.json',{'providers':[{'type':'space','advances':{'\ue641':64-width}},{'type':'bitmap','file':f'{NS}:book/stations/nether_star_board.png','ascent':63,'height':64,'chars':['\ue640']},{'type':'reference','id':'cnk.book:base'}]},asset=True)
    path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(path);lang['book.cnk.nether_star_board']='\ue640\ue641';write_json(path,lang)
    path=addon.dp/f'data/{NS}/function/cookbook/recipes/{recipe}/register.mcfunction'
    code=path.read_text(encoding='utf-8').replace('register.tool set value "cnk.cutting_board"','register.tool set value "cnk.nether_star_board"').replace('register.tool_font set value "cnk.book:base"',f'register.tool_font set value "{NS}:nether_star_board"');path.write_text(code,encoding='utf-8')
    addon.changes.append({'path':str(target.relative_to(addon.rp)),'kind':'generated_station_art','source':'Original CNK cutting_board.png and actual Minecraft 26.3 Nether Star extracted to artwork/source/nether-star-reference.png; image edit artwork/source/nether-star-board.png.','detail':'Keep board and replace cleaver with Nether Star. Import with existing System.Drawing nearest-neighbor 64x64 original-palette pipeline; dedicated font only for dragon-egg recipe, preserving 65px station advance.'})
