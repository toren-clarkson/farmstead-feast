"""FD's distinct six-slot pot, named Camp Oven, and source-faithful book pages."""
import json
import shutil
from copy import deepcopy
from catalog import ROOT,CNK,FD,NS,read_json,write_json,canonical,generated_resources
from png_image import Raster,Image
from book_layout import base_advances


def prototype():
    return {'id':'minecraft:player_head','count':1,'components':{
        'minecraft:item_name':{'translate':f'block.{NS}.camp_oven','fallback':'Camp Oven'},
        'minecraft:item_model':f'{NS}:camp_oven',
        'minecraft:max_stack_size':1,
        'minecraft:custom_data':{NS:{'id':'camp_oven','brand_version':'1'},'smithed':{'ignore':{'functionality':True,'crafting':True}}},
        'minecraft:profile':{'texture':'cnk:block/transparent_head'},
        'minecraft:tooltip_display':{'hidden_components':['minecraft:profile']},
        '!minecraft:equippable':{},
        'minecraft:lore':[{'translate':f'{NS}.tooltip','font':'cnk:tooltip','color':'white','italic':False}]}}


def assets(addon,book):
    from cookware_gui import assets as gui_assets
    gui_assets(addon)
    source=FD/'src/main/resources/assets/farmersdelight'
    for name in ['cooking_pot_top','cooking_pot_side','cooking_pot_parts','cooking_pot_bottom','cooking_pot_handle','heating_tray_top','heating_tray_side']:
        target=addon.rp/f'assets/{NS}/textures/block/{name}.png';target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/f'textures/block/{name}.png',target)
    model=read_json(source/'models/block/cooking_pot.json')
    model['textures']={k:v.replace('farmersdelight:',NS+':') for k,v in model['textures'].items()}
    addon.json(f'assets/{NS}/models/block/camp_oven.json',model,asset=True)
    tray=read_json(source/'models/block/cooking_pot_tray.json')
    tray['textures']={k:v.replace('farmersdelight:',NS+':') for k,v in tray['textures'].items()}
    addon.json(f'assets/{NS}/models/block/camp_oven_tray.json',tray,asset=True)
    handle=read_json(source/'models/block/cooking_pot_handle.json')
    handle['textures']={k:v.replace('farmersdelight:',NS+':') for k,v in handle['textures'].items()}
    addon.json(f'assets/{NS}/models/block/camp_oven_handle.json',handle,asset=True)
    addon.json(f'assets/{NS}/models/item/camp_oven.json',{'parent':'minecraft:item/generated','textures':{'layer0':f'{NS}:item/camp_oven'}},asset=True)
    for name,model_id in [('camp_oven','item/camp_oven'),('camp_oven_block','block/camp_oven')]:
        addon.json(f'assets/{NS}/items/{name}.json',{'model':{'type':'minecraft:model','model':f'{NS}:{model_id}'}},asset=True)
    addon.json(f'assets/{NS}/items/camp_oven_block.json',{'model':{'type':'minecraft:condition','property':'minecraft:custom_model_data','index':0,'on_true':{'type':'minecraft:model','model':f'{NS}:block/camp_oven_tray'},'on_false':{'type':'minecraft:model','model':f'{NS}:block/camp_oven'}}},asset=True)
    path=addon.rp/f'assets/{NS}/items/camp_oven_block.json';definition=read_json(path)
    addon.json(f'assets/{NS}/items/camp_oven_block.json',{'model':{'type':'minecraft:condition','property':'minecraft:custom_model_data','index':1,'on_true':{'type':'minecraft:model','model':f'{NS}:block/camp_oven_handle'},'on_false':definition['model']}},asset=True)
    addon.changes.append({'path':f'assets/{NS}/models/block/camp_oven_handle.json','kind':'source_cooking_pot_handle',
        'source':'Original FD cooking_pot_handle model/texture and CookingPotBlock.useItemOn support toggle.',
        'detail':'Reuse original pixels and geometry with namespace changes. Empty-hand sneak-use toggles the raised handle and retains it through chunk/server reload; raised handle overrides the tray until toggled back. No authored artwork or wording.'})
    target=addon.rp/f'assets/{NS}/textures/item/camp_oven.png';target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source/'textures/item/cooking_pot.png',target)
    icon=Raster.open(source/'textures/item/cooking_pot.png');bars=[]
    for width in range(14):
        image=Raster(icon.size,bytearray(icon.pixels))
        if width:
            for y in [13,14]:
                for x in range(2,15):
                    at=(y*16+x)*4;image.pixels[at:at+4]=bytes((0,0,0,255))
            for x in range(2,2+width):
                at=(13*16+x)*4;image.pixels[at:at+4]=bytes((102,102,255,255))
        image.save(addon.rp/f'assets/{NS}/textures/item/camp_oven_fill/{width}.png')
        addon.json(f'assets/{NS}/models/item/camp_oven_fill/{width}.json',{'parent':'minecraft:item/generated','textures':{'layer0':f'{NS}:item/camp_oven_fill/{width}'}},asset=True)
        bars.append({'threshold':width,'model':{'type':'minecraft:model','model':f'{NS}:item/camp_oven_fill/{width}'}})
    addon.json(f'assets/{NS}/items/camp_oven.json',{'model':{'type':'minecraft:select','property':'minecraft:display_context','cases':[{'when':'gui','model':{'type':'minecraft:range_dispatch','property':'minecraft:custom_model_data','index':0,'entries':bars,'fallback':bars[0]['model']}}],'fallback':{'type':'minecraft:model','model':f'{NS}:item/camp_oven'}}},asset=True)
    addon.changes.append({'path':f'assets/{NS}/items/camp_oven.json','kind':'source_portable_pot_feedback',
        'source':'FD CookingPotItem getBarWidth/getBarColor and original Cooking Pot item pixels; CookingPotTooltip meal/count image.',
        'detail':'Retain the source blue #6666FF fill bar with exact 1+12*servings/64 width in the inventory icon. Native container tooltip shows the stored meal name and count instead of the FD custom client tooltip image. Shared preview refreshes after breaking, joining, placing and portable serving; PDC remains authoritative and names/lore remain intact. No new wording; source icon pixels remain unchanged outside the bar.'})
    addon.json(f'data/{NS}/loot_table/tools/camp_oven.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:player_head','modifier':[{'type':'minecraft:set_components','components':prototype()['components']}]}]}]})
    art=ROOT/'artwork/stations/camp_oven.png';image=Raster.open(art)
    target=addon.rp/f'assets/{NS}/textures/book/stations/camp_oven.png';target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(art,target)
    icon=Raster.open(source/'textures/item/cooking_pot.png')
    Image.alpha_composite(Image.new('RGBA',icon.size,(0,0,0,1)),icon).save(addon.rp/f'assets/{NS}/textures/book/camp_oven.png')
    font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
    width=max(x+1 for y in range(64) for x in range(64) if image.pixels[(y*64+x)*4+3])
    # Illustration fits below the UI diagram. Its complete advance remains 49px.
    advance=int(width*48/64+0.5)+1
    font['providers'] += [{'type':'space','advances':{'\ue642':49-advance}},
        {'type':'bitmap','file':f'{NS}:book/stations/camp_oven.png','height':48,'ascent':47,'chars':['\ue640']},
        {'type':'bitmap','file':f'{NS}:book/camp_oven.png','height':16,'ascent':15,'chars':['\ue641']}]
    write_json(font_path,font)
    path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(path)
    lang.update({f'block.{NS}.camp_oven':'Camp Oven',f'item.{NS}.camp_oven':'Camp Oven',
        f'book.item.{NS}.camp_oven':'\ue641','book.cnk.camp_oven':'\ue640\ue642'})
    write_json(path,lang);book.added_icons.update(lang);book.station_fonts['camp_oven']=f'{NS}:icons'
    addon.changes.append({'path':f'assets/{NS}/textures/book/stations/camp_oven.png','kind':'generated_station_art',
        'source':'Original CNK pot/board/bowl artwork, actual FD Cooking Pot item and GUI, actual Minecraft campfire texture references; artwork/source/camp-oven-references.png and heating-generation-references.png.',
        'detail':'Image-generated dedicated Camp Oven over a lit campfire. Transparent 64x64, fit56x56, nearest-neighbor import and exact original CNK palette; display48px below the six-slot diagram. Does not replace original CNK station art.'})
    addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','kind':'user_requested_station_name',
        'source':'User-authorized rename of FD Cooking Pot to Camp Oven','detail':'New player-facing name Camp Oven; original FD model and texture pixels remain intact. FARMSTEAD FEAST brand.'})
    layout(addon)


def layout(addon):
    base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
    advances=base_advances();advances['\ue650']=17
    spacing={};next_char=0xe660
    def space(n):
        nonlocal next_char
        c=chr(next_char);next_char+=1;spacing[c]=n;return c
    def line(parts):
        x=0;out=''
        for at,value,width in parts:
            out+=space(at-x)+value;x=at+width
        return out
    # Native chest adaptation positions: two rows of three on the left,
    # read-only meal at upper right, container then served output below it.
    lines=['\ua058\ub026\ua032\ub026','\ua000','%1$s']+['']*17
    for y,arg in zip([3,5,7,9,11,13,15],range(11,18)):
        lines[y]=line([(162,f'%{arg}$s',0)])
    lines[5]=line([(74,'%2$s',18),(92,'%3$s',18),(110,'%4$s',18),(162,'%12$s',0)])
    lines[7]=line([(74,'%5$s',18),(92,'%6$s',18),(110,'%7$s',18),(162,'%13$s',0)])
    lines[9]=line([(115,'%8$s',18),(134,'\ue653',10),(162,'%14$s',0)])
    lines[14]='%9$s'
    # Original stamp, bottom edge, arrows, page number and seven tabs.
    lines[16]='%18$s\ub065\uc995\ub048%10$s\ua997\ua007\ub066'
    lines[17]='\ub068%20$s\ub067%19$s'
    lines[18]='%21$s';lines=lines[:19]
    path=addon.rp/f'assets/{NS}/lang/en_us.json';lang=read_json(path);lang['book.cnk.camp_oven_recipe']='\n'.join(lines);write_json(path,lang)
    # Empty slots reuse the actual CNK ingredient frame, with a blank 16px icon.
    addon.json(f'assets/{NS}/font/camp_oven_page.json',{'providers':[{'type':'space','advances':dict(spacing,**{'\ue650':17})},*diagram_glyphs(addon),{'type':'reference','id':'cnk.book:base'}]},asset=True)
    template=(addon.dp/f'data/{NS}/function/cookbook/recipe_template.mcfunction').read_text(encoding='utf-8')
    template=template.replace('book.cnk.$(ingredient_count)_recipe','book.cnk.camp_oven_recipe').replace('"font":"cnk.book:base","shadow_color"',f'"font":"{NS}:camp_oven_page","shadow_color"')
    addon.function('cookbook/camp_oven/template',template)
    code=['data modify storage cnk:temp cookbook.data.result_count set from storage cnk:temp cookbook.current_page.result_count']
    empty="{'translate':book.cnk.ingredient_template,with:[{'text':'\ue650','font':'"+NS+":camp_oven_page'}]},"
    # Put serving container after the six inputs only in page metadata; it is
    # not an ingredient. Existing CNK discovery resolves all seven flags.
    for i in range(1,8):
        code += [f'data modify storage cnk:temp cookbook.ingredient.{i} set value '+json.dumps(empty),
            f'execute if data storage cnk:temp cookbook.current_page.ingredients[{i-1}].key run function {NS}:cookbook/camp_oven/slot_{i}']
        addon.function(f'cookbook/camp_oven/slot_{i}',[
            f'data modify storage cnk:temp cookbook.ingredient.id set from storage cnk:temp cookbook.current_page.ingredients[{i-1}].key',
            f'data modify storage cnk:temp cookbook.ingredient.font set from storage cnk:temp cookbook.data.font_{i}',
            f'data modify storage cnk:temp cookbook.ingredient.flag set from storage cnk:temp cookbook.data.slot_{i}',
            f'data modify storage cnk:temp cookbook.ingredient.position set value {i}',
            'function cnk:cookbook/builder/resolve_ingredient with storage cnk:temp cookbook.ingredient',
            f'data modify storage cnk:temp cookbook.ingredient.{i} set from storage cnk:temp cookbook.ingredient.output'])
    code += [f'function {NS}:cookbook/camp_oven/merge with storage cnk:temp cookbook.ingredient',f'function {NS}:cookbook/camp_oven/template with storage cnk:temp cookbook.data']
    addon.function('cookbook/camp_oven/open',code)
    addon.function('cookbook/camp_oven/merge','$data modify storage cnk:temp cookbook.data.ingredients set value "$(1)$(2)$(3)$(4)$(5)$(6)$(7)"')
    addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','key':'book.cnk.camp_oven_recipe','kind':'page_layout',
        'source':'FD CookingPotMenu six inputs, meal buffer, container and output; original CNK frame/icon/discovery/navigation glyphs.',
        'detail':'Centered contiguous 2x3 input matrix; retain serving-container/scoop positions, omit pot/horizontal arrow and show only the bottom result. Empty unused ingredient slots stay empty; existing ingredient slots retain unknown flags and links. Original tabs remain at measured x162. No new drawn UI pixels or prose.'})


def register_page(addon,book,path,target,groups,container,count,category,station="camp_oven"):
    ingredients=[book.group(g) for g in groups]
    # None entries preserve empty physical slots. Seven is the separate container.
    ingredients += [{} for _ in range(6-len(ingredients))]
    if container:ingredients.append(book.entry(container))
    entry=book.entry(target)
    addon.function(f'cookbook/recipes/{path}/register',[
        'execute store result storage cnk:temp register.page_number int 1 run scoreboard players get $global_cookbook_page cnk.dummy',
        f'data modify storage cnk:temp register.tool set value "cnk.{station}"',
        f'data modify storage cnk:temp register.tool_font set value "{book.station_fonts.get(station,NS+":icons")}"',
        f'data modify storage cnk:temp register.page_name set value "{entry["key"]}"',
        f'data modify storage cnk:temp register.recipe_icon_font set value "{entry["font"]}"',
        'data modify storage cnk:temp register.ingredients set value '+json.dumps(ingredients),
        f'data modify storage cnk:temp register.result_count set value {count}',
        f'data modify storage cnk:temp register.dialog_function set value "{NS}:cookbook/camp_oven/open"',
        f'data modify storage cnk:temp register.source set value {{key:"{NS}.source",font:"{NS}:book_source"}}',
        f'data remove storage {NS}:temp saved_page_lookup',
        f'data modify storage {NS}:temp saved_page_lookup set from storage cnk:cookbook page_lookup."{entry["key"]}"',
        'function cnk:cookbook/pages/register',
        f'execute if data storage {NS}:temp saved_page_lookup run data modify storage cnk:cookbook page_lookup."{entry["key"]}" set from storage {NS}:temp saved_page_lookup'])
    registration=f'{NS}:cookbook/recipes/{path}/register'
    previous=[]
    for p in (addon.dp/'data/cnk/tags/function/addons/cookbook').glob('*.json'):
        tag=read_json(p)
        if registration in tag.get('values',[]):
            previous.append(p.stem);tag['values'].remove(registration);write_json(p,tag)
    from book_categories import category as section
    category=section(addon,target,previous[0] if previous else category)
    addon.tag('cnk','function','addons/cookbook/'+category,[registration])


def camp_oven(addon,aliases,resolver,book,available,metadata):
    from paper_recipes import item_definition
    from generic_ingredients import GROUPS
    assets(addon,book)
    active,pending=[],[]
    for identifier,path in sorted(generated_resources('recipe').items()):
        source=read_json(path)
        if source['type']!='farmersdelight:cooking':continue
        try:
            original=source['result']['id'];target=canonical(original,aliases)
            if original.endswith('_block') and target.split(':')[1] not in available:raise ValueError('Whole feast state is unavailable; never flatten to a meal.')
            if target.startswith(NS+':') and target.split(':')[1] not in available:raise ValueError('Output not implemented')
            groups=[resolver.resolve(g) for g in source['ingredients']]
            for g in groups:
                for v in g:
                    if v.startswith(NS+':') and v.split(':')[1] not in available:raise ValueError('Ingredient not implemented: '+v)
            result=item_definition(addon,target)
            container=source.get('container',{}).get('id')
            if not container:
                container=result.get('components',{}).get('minecraft:use_remainder',{}).get('id')
                if not container and target.startswith('cnk:'):container='minecraft:glass_bottle' if source.get('recipe_book_tab')=='drinks' else 'minecraft:bowl'
            if container:
                result.setdefault('components',{})['minecraft:use_remainder']={'id':container,'count':1}
            row={'source_recipe':identifier,'canonical_output':target,'ingredient_groups':[sorted(g) for g in groups],
                'quantity':source['result'].get('count',1),'cooking_ticks':source.get('cookingtime',200),'experience':source.get('experience',0),
                'serving_container':container,'stack':result,'distinct_slots':True}
            recipe_path=('shared/' if target.startswith('cnk:') else '')+identifier.split(':')[1]
            register_page(addon,book,recipe_path,target,groups,container,row['quantity'],'hearty')
            active.append(row)
        except (KeyError,ValueError,FileNotFoundError) as error:pending.append({'source_recipe':identifier,'reason':str(error)})
    # CNK recipes match unique ingredient identities, with broad categories.
    # Carry source behavior over; FD recipes above keep strict physical slots.
    recipes=[read_json(p) for p in (CNK/'cnk/data/cnk/cnk_recipe').glob('*.json')]
    generics={}
    for p in (CNK/'cnk/data/cnk/loot_table/food').glob('*.json'):
        text=p.read_text(encoding='utf-8');d=read_json(p)
        for pool in d.get('pools',[]):
            for e in pool.get('entries',[]):
                for m in e.get('modifier',[]):
                    if isinstance(m,dict):
                        ing=m.get('components',{}).get('minecraft:custom_data',{}).get('cnk',{}).get('ingredient',{})
                        for g in ing.get('generic',[]):generics.setdefault(g,set()).add('cnk:'+ing.get('type',p.stem))
    for g,names in GROUPS.items():generics.setdefault(g,set()).update(names)
    # Vanilla categories are also accepted by CNK's generic checks.
    for g in [p.stem for p in (CNK/'cnk/data/cnk/function/cooking_pot/crafting/generic').glob('*.mcfunction')]:
        p=CNK/f'cnk/data/cnk/function/cooking_pot/crafting/generic/{g}.mcfunction'
        if p.exists():
            import re
            generics.setdefault(g,set()).update(re.findall(r'id:"(minecraft:[a-z_0-9]+)"',p.read_text(encoding='utf-8')))
            generics[g].update('cnk:'+v for v in re.findall(r'type:"([a-z_]+)"',p.read_text(encoding='utf-8')))
    # CNK's generic lists also name concepts with no actual item definition.
    # Keep every real implemented identity; an unfinished source concept cannot
    # be inserted into either original pot or the Camp Oven.
    from trails_tales import available_names
    from nethers_delight import registered,MERGES,OMITTED
    from more_delight import available_names as more_names
    from ends_delight import available_names as end_names
    deferred={NS+':'+n for n in set(available_names())|set(more_names())|set(end_names())|(set(registered())-set(MERGES)-OMITTED)}
    from dumplings_delight import available_names as dumpling_names
    from veggies_delight import available_names as veggie_names
    deferred.update(NS+":"+n for n in dumpling_names()+veggie_names())
    for name,values in generics.items():
        real=set()
        for value in values:
            try:item_definition(addon,value);real.add(value)
            except (ValueError,FileNotFoundError):
                # Expansion items are emitted later; the final manifest validates every identity.
                if value in deferred:real.add(value)
        generics[name]=real
    # Water bottles require their potion component, not any potion item.
    generics['water']={'minecraft:water'}
    import ast,re
    generic_source=(CNK/'cnk/plugins/recipes.py').read_text(encoding='utf-8')
    generic_ids=set(ast.literal_eval(re.search(r'GENERIC_INGREDIENTS = (\[.*?\])',generic_source,re.S)[1]))
    cnk=[]
    for source in recipes:
        if source['tool']!='cooking_pot':continue
        groups=[]
        for value in source['ingredients']:
            name=value.split(':')[1]
            group_name=name.removeprefix('any_').removesuffix('_cutlets').removesuffix('_fillets').removesuffix('_bottle')
            groups.append(sorted(generics[group_name]) if value in generic_ids and group_name in generics else [value])
        target='cnk:'+source['id'];result=item_definition(addon,target)
        missing=[]
        for group in groups:
            for value in group:
                try:item_definition(addon,value)
                except (ValueError,FileNotFoundError):
                    if value not in deferred:missing.append(value)
        if missing:
            pending.append({'source_recipe':'cnk:'+source['id'],'reason':'Original CNK recipe refers to an item absent from its supplied implementation: '+str(missing)})
            continue
        cnk.append({'source_recipe':'cnk:'+source['id'],'canonical_output':target,'ingredient_groups':groups,'quantity':source.get('quantity',1),
            'cooking_ticks':100,'experience':0,'serving_container':None,'stack':result,'distinct_slots':False})
    report={'implemented_definitions':active,'cnk_compatibility':cnk,'pending':pending,
        'validation':'Per-source Paper cooking, yield, container and consumption checks are recorded in paper-runtime-tests.json. Rendered client and automation acceptance remain separate.',
        'station':'farmstead_feast:camp_oven','input_slots':6,'container_slot_separate':True,
        'adaptations':['Vanilla clients use a 27-slot native chest screen with six active input slots, read-only meal buffer and separate container/output positions; other slots are masked. FD custom client menu registration requires a client mod.',
            'CNK display/interaction block implementation with invisible native head carrier; original FD block model and item texture. Head backing has a smaller collision box than the original FD pot; the interaction hitbox uses FD dimensions.',
            'Existing compatible FD preparations on the original CNK pot remain usable for compatibility; their FD recipe pages now show Camp Oven. Original CNK pages retain original art.']}
    addon.camp_oven_rows=active+cnk
    return report


def diagram_glyphs(addon):
    """Recolour FD's own flow glyph pixels with CNK's ink and highlight colours."""
    source=Raster.open(FD/'src/main/resources/assets/farmersdelight/textures/gui/cooking_pot.png')
    providers=[]
    for char,name,x,y,w,h in [('\ue651','arrow',89,25,21,17),('\ue652','pot',118,17,27,32),('\ue653','scoop',109,54,9,18)]:
        image=Image.new('RGBA',(w,h),(0,0,0,0))
        for row in range(h):
            for col in range(w):
                i=((y+row)*source.size[0]+x+col)*4;r,g,b,a=source.pixels[i:i+4]
                if a and r!=198:
                    tone=(123,97,58,255) if r<170 else (221,205,169,255) if r<240 else (245,237,216,255)
                    at=(row*w+col)*4;image.pixels[at:at+4]=bytes(tone)
        image.save(addon.rp/f'assets/{NS}/textures/book/diagram/{name}.png')
        providers.append({'type':'bitmap','file':f'{NS}:book/diagram/{name}.png','height':9 if name=='arrow' else h,'ascent':9 if name=='arrow' else 15,'chars':[char]})
    addon.changes.append({'path':f'assets/{NS}/textures/book/diagram','kind':'source_diagram_recolour','source':'FD cooking_pot.png arrow, pot and serving scoop; original CNK brown ink, tan and parchment highlights.','detail':'Retain original diagram pixel geometry; recolour neutral GUI glyphs for the cookbook. Move ingredients inside page margins, use one result at the original bottom stamp, and keep the seven original tab advances.'})
    return providers
