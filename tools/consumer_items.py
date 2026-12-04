"""Reuse FD consumption/feeding wording; the Paper companion owns native effects."""
import re,shutil
from catalog import FD,NS,ROOT,read_json,write_json,canonical
from food_content import food_metadata,add_discovery
from png_image import Raster,Image


def consumer_specs(aliases):
    result={}
    actions={'milk_bottle':'milk_one','hot_cocoa':'harmful_one','melon_juice':'heal_two'}
    for name,info in food_metadata().items():
        target=canonical('farmersdelight:'+name,aliases)
        spec={'nourishment_ticks':(info['nourishment_seconds'] or 0)*20}
        if name in actions:spec['action']=actions[name]
        if target.startswith('cnk:') and info['effects']:spec['effects']=info['effects']
        if any(spec.values()):result[target]=spec
    text=(FD/'src/main/java/vectorwing/farmersdelight/common/FoodValues.java').read_text()
    durations={name:int(n) for name,n in re.findall(r'public static final int (\w+) = (\d+);',text)}
    soup=text.split('VANILLA_SOUP_EFFECTS')[1].split('.build();')[0]
    for name,duration in re.findall(r'\.put\(Items\.(\w+),.*?nourishment\((\w+)\)',soup,re.S):
        result['minecraft:'+name.lower()]={'nourishment_ticks':durations[duration]}
    result['minecraft:milk_bucket']={'action':'milk_all','nourishment_ticks':0}
    return result


def horse_feed(addon):
    components={'minecraft:item_name':{'translate':f'item.{NS}.horse_feed'},'minecraft:item_model':f'{NS}:horse_feed',
        'minecraft:custom_data':{NS:{'id':'horse_feed'},'smithed':{'ignore':{'functionality':True,'crafting':True}}},
        'minecraft:max_stack_size':16,'!minecraft:food':{},'!minecraft:consumable':{}}
    components['minecraft:lore']=[{'translate':f'{NS}.tooltip','font':'cnk:tooltip','color':'white','italic':False},
        {'translate':f'tooltip.{NS}.horse_feed.when_feeding','color':'gray','italic':False},
        {'text':' ','extra':[{'translate':'effect.minecraft.speed'},{'text':' '},{'translate':'potion.potency.1'},{'text':' (5:00)'}],'color':'blue','italic':False},
        {'text':' ','extra':[{'translate':'effect.minecraft.jump_boost'},{'text':' (5:00)'}],'color':'blue','italic':False}]
    addon.json(f'data/{NS}/loot_table/food/horse_feed.json',{'pools':[{'rolls':1,'entries':[{'type':'minecraft:item','name':'minecraft:poisonous_potato','modifier':[{'type':'minecraft:set_components','components':components}]}]}]})
    texture=FD/'src/main/resources/assets/farmersdelight/textures/item/horse_feed.png'
    shutil.copyfile(texture,addon.rp/f'assets/{NS}/textures/item/horse_feed.png')
    addon.json(f'assets/{NS}/models/item/horse_feed.json',{'parent':'minecraft:item/generated','textures':{'layer0':f'{NS}:item/horse_feed'}},asset=True)
    addon.json(f'assets/{NS}/items/horse_feed.json',{'model':{'type':'minecraft:model','model':f'{NS}:item/horse_feed'}},asset=True)
    icon=Raster.open(texture);Image.alpha_composite(Image.new('RGBA',icon.size,(0,0,0,1)),icon).save(addon.rp/f'assets/{NS}/textures/book/horse_feed.png')
    path=addon.rp/f'assets/{NS}/font/icons.json';font=read_json(path);font['providers'].append({'type':'bitmap','file':f'{NS}:book/horse_feed.png','height':16,'ascent':15,'chars':['\uea00']});write_json(path,font)
    hay=Raster.open(ROOT/'artwork/ingredients/hay_block.png')
    Image.alpha_composite(Image.new('RGBA',hay.size,(0,0,0,1)),hay).save(addon.rp/f'assets/{NS}/textures/book/hay_block.png')
    font['providers'].append({'type':'bitmap','file':f'{NS}:book/hay_block.png','height':16,'ascent':15,'chars':['\uea01']});write_json(path,font)
    addon.changes.append({'path':f'assets/{NS}/textures/book/hay_block.png','kind':'derived_vanilla_ingredient_icon',
        'source':'Installed Minecraft Java 26.3 hay_block_top/side textures; hashes and transformation in artwork/source/hay-block/provenance.json.',
        'detail':'16x16 orthographic cube, nearest-neighbor native textures and standard face shading 1/.8/.6; one-alpha transparent background follows CNK book icon advance. Ordinary ingredient icon, not station artwork.'})
    add_discovery(addon,f'{NS}:horse_feed')
    from native_food import native_unlock,prototype
    result=prototype(addon,f'{NS}:horse_feed')
    addon.json(f'data/{NS}/recipe/horse_feed.json',{'type':'minecraft:crafting_shapeless','category':'misc','group':f'{NS}:{NS}/horse_feed','ingredients':['minecraft:hay_block','minecraft:apple','minecraft:apple','minecraft:golden_carrot'],'result':result})
    native_unlock(addon,'farmersdelight:horse_feed',f'{NS}:horse_feed')
    return {'source_recipe':'farmersdelight:horse_feed','recipe':f'{NS}:horse_feed','canonical_output':f'{NS}:horse_feed',
        'status':'partial_recipe','remaining':['Rice Bale alternative requires its real block implementation. Hay-block route, quantity and unlock are source-exact.']}


def consumer_items(addon):
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/VanillaFoods.java','kind':'source_vanilla_soup_defaults',
        'source':'FD CommonModBusEvents default-component overrides, Configuration default soupItemList and FoodValues.RABBIT_STEW_BUFF.',
        'detail':'Vanilla mushroom, beetroot and rabbit soups stack to sixteen; Rabbit Stew supplies fourteen nutrition and twenty-one saturation (.75 modifier). Apply per-stack components at crafting, item spawn/pickup/load, inventory open/transfer and player inventory refresh because Paper cannot add client item registrations. Retain names, counts, bowls and other packs custom item models. Source Nourishment remains in the existing consumption bridge. No new assets or wording.'})
    feed=horse_feed(addon)
    p=addon.dp/f'data/{NS}/loot_table/food/dog_food.json';table=read_json(p)
    lore=[{'translate':f'tooltip.{NS}.dog_food.when_feeding','color':'gray','italic':False}]
    for effect in ['speed','strength','resistance']:
        lore.append({'text':' ','extra':[{'translate':'effect.minecraft.'+effect},{'text':' (5:00)'}],'color':'blue','italic':False})
    table['pools'][0]['entries'][0]['modifier'].append({'type':'minecraft:set_lore','mode':'append','lore':lore});write_json(p,table)
    for source in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        original=read_json(source);key='tooltip.farmersdelight.dog_food.when_feeding'
        if key not in original:continue
        p=addon.rp/f'assets/{NS}/lang/{source.name}';language=read_json(p)
        for k,v in original.items():
            if k.startswith('effect.farmersdelight.nourishment') or k in [key,'tooltip.farmersdelight.horse_feed.when_feeding','item.farmersdelight.horse_feed']:
                language[k.replace('farmersdelight',NS)]=v
        if source.name=='en_us.json':
            language[f'book.item.{NS}.horse_feed']='\uea00';language['book.block.minecraft.hay_block']='\uea01'
        write_json(p,language)
    addon.changes.append({'path':f'data/{NS}/loot_table/food/dog_food.json','kind':'source_feeding_tooltip',
        'source':'FD DogFoodItem.appendHoverText and original tooltip.farmersdelight.dog_food.when_feeding translations; vanilla effect names',
        'detail':'Reuse the source feeding heading, three effect names and 6000-tick (5:00) duration format below the existing brand lore. No authored prose or textures.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/ConsumerEffects.java','kind':'native_particle_adaptation',
        'source':'FD DogFoodItem five STAR particles and source sound/effect constants',
        'detail':'Use five native happy-villager particles for feeding feedback because a resource pack cannot register the FD client-only STAR particle type. Full healing, three 6000-tick amplifier-zero buffs, target/taming rules, sound and survival/creative consumption are preserved. Overflow bowls drop safely instead of disappearing.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Nourishment.java','kind':'source_food_mechanics','source':'FD NourishmentEffect, NourishmentAlwaysEatMixin, MilkBottleItem, HotCocoaItem, MelonJuiceItem, HorseFeedItem and FoodValues.',
        'detail':'Replace the old Saturation substitution with exhaustion protection that pauses during saturation healing, plus always-eat eligibility. Timers persist offline, clear on death/milk, and never shorten a longer active duration. Vanilla clients cannot register FD effect/HUD types; source effect name/description are reused in food tooltips. Canonical CNK nutrition, alcohol and existing feast effects remain intact.'})
    addon.changes.append({'path':f'data/{NS}/loot_table/food/horse_feed.json','kind':'source_feeding_tooltip','source':'FD HorseFeedItem.appendHoverText and original feeding/effect translations.',
        'detail':'Source Speed II and Jump Boost I durations, feeding heading, original texture and stack limit 16; existing FARMSTEAD FEAST brand style. The hay-bale recipe preserves source count and golden-carrot unlock; Rice Bale alternative remains pending.'})
    return {'requires':'FarmsteadFeast Paper companion','additional_items':['horse_feed'],'recipes':[feed],
        'horse_feed_users':read_json(FD/'src/generated/resources/data/farmersdelight/tags/entity_type/horse_feed_users.json')['values'],
        'dog_food':{'recipient':'living tamed wolf; any owner, matching FD','heal':'maximum health',
        'effects':{'speed':[6000,0],'strength':[6000,0],'resistance':[6000,0]},'container':'minecraft:bowl','creative_consumes':False},
        'melon_popsicle':{'on_consume':'setFireTicks(0)'},'validation':'Native player/entity event checks are recorded in paper-runtime-tests.json; rendered UI and physical client acceptance remain separate.'}
