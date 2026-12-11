"""FD knife crafting routes produce the existing canonical CNK tools."""
from copy import deepcopy
from catalog import CNK, FD, ROOT, NS, read_json, write_json
from png_image import Raster, Image


def basic_tools(addon, book):
    routes = []
    for index, (source, target) in enumerate([('flint_knife','stone_knife'),('iron_knife','iron_knife'),('golden_knife','golden_knife'),('diamond_knife','diamond_knife')]):
        original = read_json(FD/f'src/generated/resources/data/farmersdelight/recipe/{source}.json')
        base = read_json(ROOT/f'.cache/compiled-cnk/data-pack/data/cnk/recipe/{target}.json')
        keys = {}
        for symbol, value in original['key'].items():
            if 'item' in value:
                keys[symbol] = value['item']
            elif value.get('tag') == 'c:ingots/iron':
                keys[symbol] = '#c:ingots/iron'
                addon.tag('c','item','ingots/iron',['minecraft:iron_ingot'])
            else:
                raise ValueError('Unsupported knife material: '+str(value))
        group=f'{NS}:cnk/{target}'
        addon.json(f'data/cnk/recipe/{target}.json',dict(base,group=group,category=original['category']))
        addon.json(f'data/{NS}/recipe/{source}.json', {'type':original['type'], 'category':original['category'],'group':group,
            'pattern':original['pattern'], 'key':keys, 'result':deepcopy(base['result'])})
        advancement = read_json(FD/f'src/generated/resources/data/farmersdelight/advancement/recipes/combat/{source}.json')
        advancement['rewards']['recipes'] = [f'{NS}:{source}']
        for criterion in advancement['criteria'].values():
            if criterion['trigger'] == 'minecraft:recipe_unlocked':
                criterion['conditions'] = {'recipes':[f'{NS}:{source}']}
        addon.json(f'data/{NS}/advancement/recipes/{source}.json', advancement)
        image = Raster.open(CNK/f'cnk/assets/cnk/textures/item/{target}.png')
        Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/{target}.png')
        character = chr(0xed20+index)
        font_path = addon.rp/f'assets/{NS}/font/icons.json'
        font = read_json(font_path)
        font['providers'].append({'type':'bitmap','file':f'{NS}:book/{target}.png','ascent':15,'height':16,'chars':[character]})
        write_json(font_path,font)
        path = addon.rp/f'assets/{NS}/lang/en_us.json'
        language = read_json(path)
        language[f'book.item.cnk.{target}'] = character
        if 'fallback' in base['result']['components']['minecraft:item_name']:
            language[f'item.cnk.{target}'] = base['result']['components']['minecraft:item_name']['fallback']
        write_json(path,language)
        book.added_icons.update(language)
        material = {'flint_knife':'flint','iron_knife':'iron_ingot','golden_knife':'gold_ingot','diamond_knife':'diamond'}[source]
        book.register(source,'cnk:'+target,[frozenset({'minecraft:'+material}),frozenset({'minecraft:stick'})],'crafting_table','staple',1)
        component = base['result']['components']
        addon.json(f'data/{NS}/advancement/cookbook/{target}/item.json', {'parent':'cnk:cookbook/root',
            'criteria':{'requirement':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{
                'items':base['result']['id'],'components':{'minecraft:item_model':component['minecraft:item_model']},
                'predicates':{'minecraft:custom_data':{'cnk':{'knife':True}}}}]}}},
            'rewards':{'function':f'{NS}:cookbook/grant/{target}'}})
        addon.function(f'cookbook/grant/{target}', [f'function farmstead_feast:cookbook/database/set {{flag:"item.cnk.{target}"}}',
            f'execute unless score $set_success cnk.dummy matches 1 run advancement revoke @s only {NS}:cookbook/{target}/item'])
        addon.changes.append({'path':f'assets/{NS}/textures/book/{target}.png','kind':'canonical_item_book_icon',
            'source':'Original CNK knife texture, name, recipe-page template and generated crafting-table illustration',
            'detail':'Add the small canonical result icon with alpha=1 outside visible pixels. Reuse source ingredient names, existing station art, layout and discovery state. No newly drawn item/station artwork or authored prose.'})
        routes.append({'source_recipe':'farmersdelight:'+source,'recipe':f'{NS}:{source}','canonical_output':'cnk:'+target,
            'discovery':advancement['criteria'],'requirements':advancement['requirements'],
            'adaptation':'Keep CNK item identity, stats, durability and repair material; preserve FD vertical ingredient pattern as an alternative to the original CNK recipe.'})
    addon.changes.append({'path':'data/cnk/recipe/*_knife.json','kind':'canonical_tool_recipe_grouping','source':'Original CNK knife recipes, FD alternative patterns and equipment category.',
        'detail':'Group each of the four duplicated knife outputs with its matching alternative in the equipment tab. Preserve canonical item components, source ingredient patterns and all unlocks.'})
    source=read_json(FD/'src/generated/resources/data/farmersdelight/recipe/netherite_knife_smithing.json')
    smithing={'source_recipe':'farmersdelight:netherite_knife_smithing','recipe':'minecraft:netherite_sword_smithing',
        'template':source['template']['item'],'base':'cnk:diamond_knife','addition':source['addition']['item'],'canonical_output':'cnk:netherite_knife','quantity':source['result']['count']}
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/KnifeSmithing.java','kind':'canonical_knife_smithing',
        'source':'FD netherite_knife_smithing recipe; CNK Netherite Knife loot, upgrade modifier and inventory-change advancement; native 26.3 sword smithing recipe.',
        'detail':'Use the existing native upgrade template + canonical Diamond Knife + Netherite Ingot route. Complete CNK tier conversion in the preview/result slot instead of waiting for inventory discovery. Retain canonical 3660 durability, enchantability, repair material, model and combat stats. Preserve damage, enchantments, custom names, repair cost and unrelated custom data; clear only the obsolete diamond tier flag. Ordinary swords and all other smithing routes retain native behavior. No duplicate knife, recipe or nonfood cookbook page.'})
    return {'recipes':routes,'smithing':[smithing],'flint_merge':'FD basic flint tier maps to the existing CNK Stone Knife; no duplicate knife item. CNK durability 235 and cobblestone repair remain canonical.'}
