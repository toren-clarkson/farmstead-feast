"""Original mushroom colony stages, items and soil-growth rules."""
from catalog import NS
from source_assets import block_item,names,block_tag,book_icon

NAMES={'brown_mushroom_colony','red_mushroom_colony'}


def colonies(addon):
    states={name:block_item(addon,name) for name in sorted(NAMES)}
    names(addon,NAMES)
    for index,name in enumerate(sorted(NAMES)):book_icon(addon,name,'farmersdelight:block/'+name+'_stage3',chr(0xf110+index))
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Colonies.java','kind':'source_mushroom_colonies',
        'source':'FD MushroomColonyBlock and original colony stages/items, soil tag, loot tables and cutting recipes.',
        'detail':'Rich Soil converts planted red/brown mushrooms into their distinct colony. Preserve ages0..3, one-in-four random growth only on tagged Rich Soil, bonemeal +1..2, source 2..5 ordinary mushroom drops, mature shears block harvest, and live shears/knife harvesting with native tool durability. Keep source light/ground rules and suppress native backing mushroom spread. Original textures/names are reused; native plant carriers and interaction hitboxes preserve no-collision behavior. Rendered/client edge cases remain separately validated.'})
    return {'available':sorted(NAMES),'states':states,'growable_on':block_tag('mushroom_colony_growable_on')}
