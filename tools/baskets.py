"""Original basket assets, native storage identities and source collection rules."""
from catalog import FD,NS,read_json,write_json
from source_assets import block_item,names

NAMES={'wooden_basket','bamboo_basket'}

def baskets(addon):
    states={name:block_item(addon,name,fuel=300) for name in sorted(NAMES)}
    names(addon,NAMES)
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source=read_json(path);key='container.farmersdelight.basket'
        if key in source:
            target=addon.rp/f'assets/{NS}/lang/{path.name}';data=read_json(target);data[key.replace('farmersdelight',NS)]=source[key];write_json(target,data)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Baskets.java','kind':'source_baskets','source':'FD BasketBlock, BasketBlockEntity, Basket collection areas, BasketInvWrapper; original models, names, crafting/cutting recipes and 300-tick fuel.',
        'detail':'Two distinct baskets retain 27 real native container slots, the source upward collection box, eight loaded-tick cooldown, redstone lock, partial-stack conservation, hopper/comparator integration, waterlogging and named canonical drops. User-requested upward-only placement and collection also migrate saved orientations without replacing storage. Persistent owned displays retain identity. Hide only the owned chest backing; use existing entity interaction/native block protection bridges. Native chest collision, mining/sounds and entity-hit instant breaking are explicit client/platform adaptations; no duplicate storage, artwork or cookbook pages.'})
    return {'available':sorted(NAMES),'states':states,'slots':27,'cooldown':8,
        'limitations':['Native chest collision/mining/sounds and entity-hit instant breaking; original source hollow six-direction collision needs client block support.']}
