"""One added-seed grid immediately after the original page-2 seed grid."""
from catalog import CNK,NS,read_json,write_json
from book_layout import seed_layout


def seed_grid(addon):
    base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
    path=addon.rp/f'assets/{NS}/lang/en_us.json';language=read_json(path)
    import shutil,json
    from catalog import ROOT
    from book_layout import base_advances,bitmap_advance
    shutil.copyfile(ROOT/'artwork/stations/village_house.png',addon.rp/f'assets/{NS}/textures/book/village_house.png')
    seed_layout(addon,base['book.cnk.crop_seeds'],visible_count=7)
    font_path=addon.rp/f'assets/{NS}/font/seed_page.json';font=read_json(font_path)
    provider={'type':'bitmap','file':f'{NS}:book/village_house.png','height':16,'ascent':15,'chars':['\ue120']}
    craft={'type':'bitmap','file':f'{NS}:book/stations/crafting_table.png','height':24,'ascent':23,'chars':['\ue121']}
    shutil.copyfile(ROOT/'artwork/stations/crafting_table.png',addon.rp/f'assets/{NS}/textures/book/stations/crafting_table.png')
    font['providers'][1:1]=[provider,craft];advances=base_advances()
    for p,c in [(provider,'\ue120'),(craft,'\ue121')]:advances[c]=bitmap_advance(p,c,addon.rp/'assets')
    spacing=font['providers'][0]['advances']
    # The 211px dialog reserves 4px padding per side; keep rows below 203px.
    def row(parts,tab=None):
        end=(201,'',0)
        out='';x=0
        for at,value,width in [(at+11,value,width) for at,value,width in parts]+[end]:
            char=chr(0xe180+len(spacing));spacing[char]=at-x;out+=char+value;x=at+width
        return out
    arrow={'type':'bitmap','file':'cnk.book:icon/misc/arrow_right.png','height':4,'ascent':3,'chars':['\ue122']}
    font['providers'][1:1]=[arrow,{'type':'bitmap','file':next(p['file'] for p in read_json(CNK/'cnk/assets/cnk.book/font/base.json')['providers'] if '\ua023' in ''.join(p.get('chars',[]))),'height':16,'ascent':15,'chars':['\ue123']}]
    argument=lambda slot:slot+1 if slot<=7 else slot+10
    grass_slots=[1,2,3,4,5,6,8,9,10,11,12,13,14]
    template=base['book.cnk.crop_seeds'].split('\n')
    for y in range(4,17):template[y]=row([])
    for y,tab in [(5,10),(7,11),(9,12),(11,13),(13,14),(15,15)]:template[y]=row([],tab)
    for first,y in enumerate([5,7,9,11]):
        cells=[(70+19*i,f'%{argument(slot)}$s',18) for i,slot in enumerate(grass_slots[first*4:first*4+4])]
        template[y]=row(cells,{5:10,7:11,9:12,11:13}[y])
    template[8]=row([(46,'\ue123',17),(64,'\ue122',5)])
    template[12]=row([(110,'\ue120',advances['\ue120'])])
    template[14]=row([(60,'\ue121',advances['\ue121'])]+[(89+19*i,f'%{argument(slot)}$s',18) for i,slot in enumerate([15,16,17])])
    template[16]=row([(64,'%8$s',18),(99,f'%{argument(18)}$s',18),(119,f'%{argument(19)}$s',18)])
    language[f'book.{NS}.crop_seeds']='\n'.join(template);write_json(path,language);write_json(font_path,font)
    source=(CNK/'cnk/data/cnk/function/cookbook/pages/crop_seeds/page.mcfunction').read_text(encoding='utf-8')
    lines=source.splitlines();slot_line=next(v for v in lines if 'book.$(slot_7)' in v);end=next(i for i,v in enumerate(lines) if v.strip()=='] \\')
    lines[end-1]=lines[end-1].rstrip().removesuffix('\\').rstrip()+', \\'
    extra=[slot_line.replace('slot_7',f'slot_{n}').replace('font_7',f'font_{n}') for n in range(8,20)]
    extra[-1]=extra[-1].rsplit(',',1)[0]+' \\'
    lines[end:end]=extra;source='\n'.join(lines)+'\n'
    addon.function('cookbook/pages/seed_grid/dialog',source.replace('"book.cnk.crop_seeds"',f'"book.{NS}.crop_seeds"').replace('"font":"cnk.book:base","shadow_color"',f'"font":"{NS}:seed_page","shadow_color"'))
    # A custom page owns its extra slots instead of relying on CNK's fixed slot limit.
    resolve=[]
    for i in range(19):
        resolve += [f'data modify storage cnk:temp cookbook.data.slot_{i+1} set value "item.cnk.unknown"',
                    f'data modify storage cnk:temp cookbook.data.font_{i+1} set value "cnk.book:base"',
                    f'data modify storage cnk:temp cookbook.ingredient.check set from storage cnk:temp cookbook.current_page.ingredients[{i}].key',
                    'execute store result score $ff_seed_known cnk.dummy run function cnk:cookbook/check_flag with storage cnk:temp cookbook.ingredient',
                    f'execute if score $ff_seed_known cnk.dummy matches 1 run data modify storage cnk:temp cookbook.data.slot_{i+1} set from storage cnk:temp cookbook.current_page.ingredients[{i}].key',
                    f'execute if score $ff_seed_known cnk.dummy matches 1 run data modify storage cnk:temp cookbook.data.font_{i+1} set from storage cnk:temp cookbook.current_page.ingredients[{i}].font']
    addon.function('cookbook/pages/seed_grid/page',resolve+[f'function {NS}:cookbook/pages/seed_grid/dialog with storage cnk:temp cookbook.data'])
    seeds=['onion','cabbage_seeds','cucumber_seeds','ghost_pepper_seeds','peanut','oat_seeds','lantern_fruit_seeds']
    ingredients=[{'key':f'item.{NS}.{n}','font':f'{NS}:icons'} for n in seeds+['bellpepper_seeds','broccoli_seeds','cauliflower_seeds','garlic_clove','sweet_potato','turnip_seeds','zucchini_seeds','chinese_cabbage_seeds','greenonion','eggplant_seeds','garlic_chive_seeds','fennel_seeds']]
    addon.function('cookbook/pages/seed_grid/register',[
        'execute store result storage cnk:temp register.page_number int 1 run scoreboard players get $global_cookbook_page cnk.dummy',
        f'data modify storage cnk:temp register.page_name set value "{NS}.crop_seeds"',
        'data modify storage cnk:temp register.static_title set value true',
        'data modify storage cnk:temp register.ingredients set value '+json.dumps(ingredients),
        f'data modify storage cnk:temp register.dialog_function set value "{NS}:cookbook/pages/seed_grid/page"',
        'function cnk:cookbook/pages/register'])
    addon.changes.append({'path':f'assets/{NS}/textures/book/village_house.png','kind':'generated_seed_source_art','source':'Generated Minecraft plains village house, original CNK jungle-temple/nether-fortress monochrome structure references; implemented FD village chest loot.','detail':'Fit transparent house to 32 pixels and quantize to original CNK ink palette. Keep grass sources, show onion/cabbage beneath village illustration with independent discovery flags. Deferred outpost/shipwreck loot is not advertised.'})
    hook=f'function {NS}:cookbook/pages/seed_grid/register'
    register=addon.dp/'data/cnk/function/cookbook/pages/crop_seeds/register.mcfunction'
    register.unlink(missing_ok=True)
    path=addon.dp/'data/cnk/tags/function/addons/cookbook/front.json'
    tag=read_json(path)
    tag['values']=[v for v in tag['values'] if v not in [f'{NS}:cookbook/pages/onion_seeds/register',f'{NS}:cookbook/pages/cabbage_seeds/register']]
    hook_id=f'{NS}:cookbook/pages/seed_grid/register'
    tag['values']=[hook_id]+[v for v in tag['values'] if v!=hook_id]
    write_json(path,tag)
    for seed in ['onion_seeds','cabbage_seeds']:
        for name in ['register','page']:
            (addon.dp/f'data/{NS}/function/cookbook/pages/{seed}/{name}.mcfunction').unlink(missing_ok=True)
    addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','key':f'book.{NS}.crop_seeds','kind':'user_requested_seed_grid',
        'source':'Original CNK page-2 seed layout and the existing Onion/Cabbage seed icons',
        'detail':'Combine added seeds into the original-style grid, registered once through the CNK public front-section addon tag after its built-in front pages. Preserve individual unknown/discovered slots, hover labels, hyperlinks, source grass and working village illustrations, crafting illustration for Lantern Fruit Seeds, tab advances and navigation. Remove the two separate extension seed-page registrations. No new prose or textures.'})
    addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','kind':'seed_page_margins','source':'Original CNK seed-page frames and grass/arrow art; existing FSF source drawings.','detail':'Keep seed frames within x57..156, use four columns at x81/100/119/138, and scale original grass/arrow to 16/4px. Inset village/crafting groups, use 201px rows within the 203px dialog text area; preserve discovery and tabs.'})
    return {'page':4,'seeds':[NS+':'+n for n in seeds+['bellpepper_seeds','broccoli_seeds','cauliflower_seeds','garlic_clove','sweet_potato','turnip_seeds','zucchini_seeds','chinese_cabbage_seeds','greenonion','eggplant_seeds','garlic_chive_seeds','fennel_seeds']],'canonical_seed_page':2,'layout':'CNK framed slots, equal-width diagram rows, grass and source drawings; nineteen independent seed discoveries'}
