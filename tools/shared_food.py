"""FD preparation alternatives for existing CNK dishes, without duplicate items."""
from catalog import CNK, ROOT, NS, canonical, generated_resources, read_json,write_json
from recipe_compiler import compile_pot
from png_image import Raster,Image


def cider_book_icon(addon,book):
    image=Raster.open(CNK/'cnk/assets/cnk/textures/item/apple_cider.png')
    Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/apple_cider.png')
    p=addon.rp/f'assets/{NS}/font/icons.json'
    font=read_json(p)
    font['providers'].append({'type':'bitmap','file':f'{NS}:book/apple_cider.png','ascent':15,'height':16,'chars':['\ued06']})
    write_json(p,font)
    p=addon.rp/f'assets/{NS}/lang/en_us.json'
    language=read_json(p);language['book.item.cnk.apple_cider']='\ued06'
    write_json(p,language);book.added_icons.update(language)
    addon.json(f'data/{NS}/advancement/cookbook/shared_apple_cider/item.json',{'parent':'cnk:cookbook/root',
        'criteria':{'requirement':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':'minecraft:poisonous_potato',
            'components':{'minecraft:item_model':'cnk:apple_cider'},'predicates':{'minecraft:custom_data':{'cnk':{'ingredient':{'type':'apple_cider'}}}}}]}}},
        'rewards':{'function':f'{NS}:cookbook/grant/shared_apple_cider'}})
    addon.function('cookbook/grant/shared_apple_cider',['function farmstead_feast:cookbook/database/set {flag:"item.cnk.apple_cider"}',
        f'execute unless score $set_success cnk.dummy matches 1 run advancement revoke @s only {NS}:cookbook/shared_apple_cider/item'])
    addon.changes.append({'path':f'assets/{NS}/textures/book/apple_cider.png','kind':'canonical_item_book_icon',
        'source':'Original CNK apple_cider.png and existing item.cnk.apple_cider translation',
        'detail':'Small ingredient/result icon with alpha=1 outside original visible pixels. Add the existing canonical drink to per-player cookbook discovery; no new prose or station drawing.'})


def shared_food(addon, aliases, resolver, book, available):
    cider_book_icon(addon,book)
    active, pending, dispatch = [], [], []
    for identifier, path in sorted(generated_resources('recipe').items()):
        source = read_json(path)
        if source['type'] != 'farmersdelight:cooking':
            continue
        original = source.get('result',{}).get('id','')
        if source['type'] != 'farmersdelight:cooking' or original.split(':')[-1] not in aliases:
            continue
        target = canonical(original,aliases)
        name = target.split(':')[1]
        try:
            if original.endswith('_block'):
                raise ValueError('Feast block and serving behavior remain required; do not flatten to one meal.')
            groups = [resolver.resolve(value) for value in source['ingredients']]
            container = 'minecraft:glass_bottle' if source.get('recipe_book_tab') == 'drinks' else 'minecraft:bowl'
            groups.append(frozenset({container}))
            if len(groups) > 6 or any(v.startswith(NS+':') and v.split(':')[1] not in available for g in groups for v in g):
                raise ValueError('Requires unimplemented ingredient behavior or a larger source station capacity')
            for group in groups:
                book.group(group)
            book.entry(target)
            # Only a serving made with a container gets that container back.
            # Original CNK recipes do not charge a bowl and remain unchanged.
            loot = f'{NS}:shared_food/{name}'
            addon.json(f'data/{NS}/loot_table/shared_food/{name}.json', {'pools':[{'rolls':1,'entries':[{
                'type':'minecraft:loot_table','value':'cnk:food/'+name,'modifier':[{'type':'minecraft:set_components','components':{
                    'minecraft:use_remainder':{'id':container,'count':1}}}]}]}]})
            recipe_id = 'shared/'+identifier.split(':')[1]
            compile_pot(addon,recipe_id,groups,loot,source['result'].get('count',1),source.get('cookingtime',200),container)
            book.register(recipe_id,target,groups,'cooking_pot','light' if container.endswith('bottle') else 'hearty',source['result'].get('count',1),compress=True)
            dispatch += [f'function {NS}:recipes/pot/{recipe_id}/check',
                         'execute if score $cooking_pot_lock cnk.dummy matches 1 run return 1']
            active.append({'source_recipe':identifier,'canonical_output':target,'accepted_ingredients':[sorted(g) for g in groups],
                'serving_container':container,'cooking_ticks':source.get('cookingtime',200),'quantity':source['result'].get('count',1),
                'adaptation':'Preserve CNK identity, name, model, nutrition and existing special behavior. FD alternative charges and returns its own serving container; original CNK recipes remain unchanged. Canonical apple cider retains CNK fermentation; hot chocolate retains CNK consumption rather than adding a second drink.'})
        except (KeyError,ValueError) as error:
            pending.append({'source_recipe':identifier,'reason':str(error)})
    addon.function('shared_food/check',dispatch+['return fail'])
    relative = 'data/cnk/function/cooking_pot/cook.mcfunction'
    p = addon.dp/relative
    source = p.read_text()
    reset = 'scoreboard players set $cooking_pot_lock cnk.dummy 0'
    # Let an exact shared-dish preparation claim the lock before broad native
    # CNK categories, while allowing unmatched original recipes to run normally.
    guard=f'execute if function {NS}:shared_food/check run return 1'
    source = source.replace(guard+'\n','').replace(reset,reset+'\n'+guard,1)
    p.write_text(source)
    addon.bridges.append({'path':relative,'replacement':'After resetting the lock, try exact FD alternatives for shared dishes before the existing skillet and native recipe checks. Preserve every original fallback command.'})
    return {'implemented':active,'pending':pending}
