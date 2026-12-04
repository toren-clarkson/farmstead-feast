"""Original compost/soil block assets and the source environmental growth rules."""
from catalog import NS
from source_assets import block_item,names,block_tag

NAMES={'organic_compost','rich_soil','rich_soil_farmland'}


def soils(addon):
    states={name:block_item(addon,name) for name in sorted(NAMES)}
    names(addon,NAMES)
    rules={name:block_tag(name) for name in ['compost_activators','unaffected_by_rich_soil','planted_from_below']}
    commands=['execute unless score @s cnk.age < @s cnk.max_age run return fail',
        'function cnk:bone_meal_crop/age','function cnk:bone_meal_crop/particle/main']
    for crop in ['rice','tomato','lettuce','coffee','corn','grape','chili_pepper']:
        commands.append(f'execute if entity @s[tag=cnk.{crop}_crop] run return run function cnk:crops/{crop}/tick')
    for crop in ['onion','cabbage']:
        commands.append(f'execute if entity @s[tag={NS}.{crop}_crop] run return run function {NS}:crops/{crop}/tick')
    addon.function('soil/boost_crop',commands)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Soils.java','kind':'source_compost_and_rich_soil',
        'source':'FD OrganicCompostBlock, RichSoilBlock, RichSoilFarmlandBlock, source compost activator/exclusion/hanging plant tags and default richSoilBoostChance 0.2; original models, textures and translations.',
        'detail':'Preserve compost stages 0..7, 8..1 comparator output, source 3x3x3 activators/water/skylight formula, random-tick rate, Rich Soil conversion, hoe tilling, moisture retention, trample resistance and 20% bonemeal boosts for native and canonical crops. Player crop inventories are never touched by automatic boosts. Rich Soil Farmland drops Rich Soil. Preserve saved world state and names. Block-carrier visual, mining and piston differences are tracked separately; no new artwork or cookbook prose.'})
    return {'available':sorted(NAMES),'states':states,'rules':rules,'boost_chance':.2,
        'pending':['Runtime implementation and native/client validation are required before this system is promoted.']}
