"""Preserve CNK's real native-recipe Fried Egg; migrate the earlier duplicate."""
from copy import deepcopy
from catalog import CNK,NS,read_json,write_json
from png_image import Raster,Image


def native_egg(addon):
    result=read_json(CNK/'cnk/data/cnk/recipe/fried_egg/smelt.json')['result']
    addon.json('data/cnk/loot_table/food/fried_egg.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':result['id'],
        'modifier':[{'type':'minecraft:set_components','components':deepcopy(result['components'])}]}]}]})
    # A compatibility model is an alias only; no second item definition/texture.
    addon.json(f'assets/{NS}/items/fried_egg.json',{'model':{'type':'minecraft:model','model':'cnk:item/fried_egg'}},asset=True)
    components=deepcopy(result['components'])
    # Replace the old poisonous-potato food defaults with baked-potato defaults.
    components.update({'minecraft:food':{'nutrition':5,'saturation':6.0},'minecraft:consumable':{}})
    addon.json(f'data/{NS}/item_modifier/legacy_egg.json',{'type':'minecraft:filtered',
        'item_filter':{'predicates':{'minecraft:custom_data':{NS:{'id':'fried_egg'}}}},
        'on_pass':{'type':'minecraft:sequence','functions':[{'type':'minecraft:set_item','item':result['id']},
            {'type':'minecraft:set_components','components':components}]}})
    addon.json(f'data/{NS}/advancement/migrate/legacy_egg.json',{'criteria':{'egg':{'trigger':'minecraft:inventory_changed',
        'conditions':{'items':[{'predicates':{'minecraft:custom_data':{NS:{'id':'fried_egg'}}}}]}}},
        'rewards':{'function':f'{NS}:migrate/legacy_egg'}})
    addon.function('migrate/legacy_egg',[
        *[f'item modify entity @s {slot} {NS}:legacy_egg' for slot in ['hotbar.*','inventory.*','weapon.offhand']],
        f'advancement revoke @s only {NS}:migrate/legacy_egg'])
    addon.function('migrate/eggs_on_load',f'execute as @a run function {NS}:migrate/legacy_egg')
    addon.tag('minecraft','function','load',[f'{NS}:migrate/eggs_on_load'])
    addon.changes.append({'path':f'assets/{NS}/items/fried_egg.json','kind':'canonical_identity_correction',
        'source':'Actual CNK native fried_egg/smelt.json, smoke.json, campfire.json and cnk:item/fried_egg model',
        'detail':'Remove the duplicate FF Fried Egg definition. All routes use canonical CNK identity, name, model and baked-potato food properties. Keep an old-model alias and inventory migration without replacing custom names. Native CNK egg variants remain accepted; source FD station durations are restored.'})


def egg_book(addon,book):
    image=Raster.open(CNK/'cnk/assets/cnk/textures/item/fried_egg.png')
    Image.alpha_composite(Image.new('RGBA',image.size,(0,0,0,1)),image).save(addon.rp/f'assets/{NS}/textures/book/canonical_fried_egg.png')
    path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(path)
    font['providers'].append({'type':'bitmap','file':f'{NS}:book/canonical_fried_egg.png','height':16,'ascent':15,'chars':['\ued07']});write_json(path,font)
    path=addon.rp/f'assets/{NS}/lang/en_us.json';language=read_json(path)
    language['book.item.cnk.fried_egg']='\ued07';write_json(path,language);book.added_icons.update(language)
    addon.json(f'data/{NS}/advancement/cookbook/canonical_fried_egg/item.json',{'parent':'cnk:cookbook/root',
        'criteria':{'egg':{'trigger':'minecraft:inventory_changed','conditions':{'items':[{'items':'minecraft:baked_potato',
            'predicates':{'minecraft:custom_data':{'cnk':{'ingredient':{'type':'fried_egg'}}}}}]}}},
        'rewards':{'function':f'{NS}:cookbook/grant/canonical_fried_egg'}})
    addon.function('cookbook/grant/canonical_fried_egg',['function farmstead_feast:cookbook/database/set {flag:"item.cnk.fried_egg"}',
        f'execute unless score $set_success cnk.dummy matches 1 run advancement revoke @s only {NS}:cookbook/canonical_fried_egg/item'])
    addon.changes.append({'path':f'assets/{NS}/textures/book/canonical_fried_egg.png','kind':'canonical_item_book_icon',
        'source':'Original CNK fried_egg.png, existing CNK item name and discovery templates',
        'detail':'Use the existing canonical item sprite as a small book result icon with alpha=1 padding. Preserve per-player discovery and page geometry; no new prose or item artwork.'})
