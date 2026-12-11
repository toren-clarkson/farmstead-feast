"""FD station crafting produces the existing CNK placeable station items."""
from copy import deepcopy
from catalog import ROOT,CNK,NS,generated_resources,read_json,write_json
from native_food import native_unlock
from png_image import Image,Raster
from food_content import add_discovery


def station_prototype(name):
    path=ROOT/f'.cache/compiled-cnk/data-pack/data/cnk/recipe/{name}.json'
    if path.exists():
        return deepcopy(read_json(path)['result'])
    data=read_json(CNK/f'cnk/data/cnk/loot_table/tools/{name}.json')
    entry=data['pools'][0]['entries'][0]
    components=deepcopy(next(m['components'] for m in entry['modifier'] if isinstance(m,dict) and m.get('type')=='minecraft:set_components'))
    components['minecraft:lore']=deepcopy(read_json(CNK/'cnk/data/cnk/item_modifier/tooltip.json')['lore'])
    return {'id':entry['name'],'count':1,'components':components}


def station_recipes(addon,resolver,book):
    routes=[]
    for index,name in enumerate(['cooking_pot','cutting_board','stove']):
        source_id='farmersdelight:'+name
        source=read_json(generated_resources('recipe')[source_id])
        groups={key:resolver.resolve(value) for key,value in source['key'].items()}
        if any(not item.startswith('minecraft:') for group in groups.values() for item in group):
            raise ValueError('Native station recipe requires custom ingredient matching: '+name)
        key={}
        for symbol,value in source['key'].items():
            if 'item' in value:key[symbol]=value['item']
            else:
                key[symbol]='#'+value['tag']
                if value['tag'].startswith('c:'):
                    addon.tag('c','item',value['tag'][2:],sorted(groups[symbol]))
        target_name='camp_oven' if name=='cooking_pot' else name
        from camp_oven import prototype as camp_prototype
        result=camp_prototype() if name=='cooking_pot' else station_prototype(name)
        result['count']=source['result'].get('count',1)
        group=NS+':'+(NS+':camp_oven' if name=='cooking_pot' else 'cnk:'+name).replace(':','/')
        addon.json(f'data/{NS}/recipe/stations/{target_name}.json',{'type':source['type'],'category':source['category'],'group':group,
            'pattern':source['pattern'],'key':key,'result':result})
        if name!='cooking_pot':
            original=read_json(ROOT/f'.cache/compiled-cnk/data-pack/data/cnk/recipe/{name}.json')
            addon.json(f'data/cnk/recipe/{name}.json',dict(original,group=group))
        unlock=native_unlock(addon,source_id,f'{NS}:stations/{target_name}')
        from catalog import FD
        texture=FD/'src/main/resources/assets/farmersdelight/textures/item/cooking_pot.png' if name=='cooking_pot' else CNK/f'cnk/assets/cnk/textures/item/{name}.png'
        image=Raster.open(texture)
        Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/station_item_{name}.png')
        font_path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(font_path)
        char=chr(0xed10+index)
        font['providers'].append({'type':'bitmap','file':f'{NS}:book/station_item_{name}.png','height':16,'ascent':15,'chars':[char]})
        write_json(font_path,font)
        lang_path=addon.rp/f'assets/{NS}/lang/en_us.json';language=read_json(lang_path)
        language[f'book.item.cnk.{name}']=char;write_json(lang_path,language);book.added_icons.update(language)
        c=result['components']
        addon.json(f'data/{NS}/advancement/cookbook/station_{name}/item.json',{'parent':'cnk:cookbook/root',
            'criteria':{'item':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':result['id'],
                'components':{'minecraft:item_model':c['minecraft:item_model']},'predicates':{'minecraft:custom_data':c['minecraft:custom_data']}}]}}},
            'rewards':{'function':f'{NS}:cookbook/grant/station_{name}'}})
        addon.function(f'cookbook/grant/station_{name}',[f'function farmstead_feast:cookbook/database/set {{flag:"item.cnk.{name}"}}',
            f'execute unless score $set_success cnk.dummy matches 1 run advancement revoke @s only {NS}:cookbook/station_{name}/item'])
        units=[groups[c] for row in source['pattern'] for c in row if c!=' ']
        book.register('stations/'+name,'cnk:'+name,units,'crafting_table','staple',result['count'],compress=True)
        routes.append({'source_recipe':source_id,'recipe':f'{NS}:stations/{target_name}','canonical_output':(NS+':camp_oven' if name=='cooking_pot' else 'cnk:'+name),
            'pattern':source['pattern'],'accepted_keys':{k:sorted(v) for k,v in groups.items()},'ingredient_units':len(units),
            'quantity':result['count'],'source_criteria':unlock['criteria'],'requirements':unlock['requirements'],
            'adaptation':('User-requested distinct Camp Oven uses the original FD pot item/block assets and authorized companion placement/inventory. Reverse the old CNK-pot merge; preserve FD shaped acquisition and bucket remainder.' if name=='cooking_pot' else 'Retain complete CNK placeable-item components, naming, appearance and placement behavior. Add the FD source shaped crafting pattern as another acquisition route; preserve native container/tool consumption and remainders.')})
        addon.changes.append({'path':f'assets/{NS}/textures/book/station_item_{name}.png','kind':'canonical_station_item_icon',
            'source':str(texture.relative_to(FD if name=='cooking_pot' else CNK)),
            'detail':'Original upstream pixels as a small 16x16 result icon, with alpha=1 background for standard advance. Large crafting-table illustration and recipe template are unchanged; no new text or large station art.'})
    addon.changes.append({'path':'data/cnk/recipe/cutting_board.json','kind':'canonical_station_recipe_grouping','source':'Original CNK and FD station recipes; user request to condense alternatives.',
        'detail':'Put canonical Cutting Board and Stove acquisition alternatives in their shared native recipe-book groups. Keep CNK Cooking Pot separate from the user-requested Camp Oven; preserve every pattern, output and unlock.'})
    return {'implemented':routes}


def campfire_icon(addon,book):
    source=Raster.open(ROOT/'artwork/stations/campfire.png')
    # A small ingredient icon derives from the already-approved dedicated art.
    result=Raster((16,16),bytearray(16*16*4))
    for y in range(16):
        for x in range(16):
            a=((y*4+2)*64+x*4+2)*4;b=(y*16+x)*4
            result.pixels[b:b+4]=source.pixels[a:a+4]
            if not result.pixels[b+3]:result.pixels[b+3]=1
    result.save(addon.rp/f'assets/{NS}/textures/book/campfire_ingredient.png')
    p=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(p)
    font['providers'].append({'type':'bitmap','file':f'{NS}:book/campfire_ingredient.png','height':16,'ascent':15,'chars':['\ued13']});write_json(p,font)
    p=addon.rp/f'assets/{NS}/lang/en_us.json';language=read_json(p);language['book.block.minecraft.campfire']='\ued13';write_json(p,language);book.added_icons.update(language)
    add_discovery(addon,'minecraft:campfire',vanilla=True,key='block.minecraft.campfire')
    addon.changes.append({'path':f'assets/{NS}/textures/book/campfire_ingredient.png','kind':'derived_small_book_icon',
        'source':'Existing generated campfire station illustration, artwork/stations/campfire.png',
        'detail':'Nearest-neighbor sampling to a small 16x16 ingredient icon with alpha=1 outside the illustration. No redraw or new prose; retain source Vanilla Campfire name and discovery state.'})
