"""Original Canvas Rug and Tatami mat models, names, fuels and recipes."""
from catalog import FD,read_json
from source_assets import block_item,names

NAMES={'canvas_rug','full_tatami_mat','half_tatami_mat'}

def mats(addon):
    fuels=read_json(FD/'src/generated/resources/data/neoforge/data_maps/item/furnace_fuels.json')['values']
    states={name:block_item(addon,name,fuel=fuels['farmersdelight:'+name]['burn_time']) for name in sorted(NAMES)}
    names(addon,NAMES)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Mats.java','kind':'source_rugs_and_mats','source':'FD CanvasRugBlock, TatamiMatBlock, TatamiHalfMatBlock; original blockstates/models/textures, loot, recipes and fuel map.',
        'detail':'Keep floating Canvas Rugs, opposite-facing half mats, paired full mats, both support checks, protected two-block placement, canonical named single drops and original source model rotations. Native carpet backing gives 1/16 collision; FD mats are 2/16. Native carpet mining, sounds/particles and piston response remain explicit carrier adaptations. No redundant nonfood cookbook pages or new artwork.'})
    return {'available':sorted(NAMES),'states':states,'limitations':['Tatami mat collision is native carpet 1/16 rather than source 2/16; native carpet mining, sounds/particles and piston response.']}
