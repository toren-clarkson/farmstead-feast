"""Original rope-family assets and five native source recipes."""
from catalog import FD,NS,read_json,write_json
from source_assets import block_item,names

NAMES={'rope','rope_fence','rope_fence_gate','safety_net'}

def ropes(addon):
    states={name:block_item(addon,name,fuel=200) for name in sorted(NAMES)}
    names(addon,NAMES)
    source=read_json(FD/'src/generated/resources/assets/farmersdelight/sounds.json');path=addon.rp/f'assets/{NS}/sounds.json';sounds=read_json(path) if path.exists() else {}
    keys=['block.rope_fence_gate.open','block.rope_fence_gate.close']
    for key in keys:
        sounds[key]=source[key];sounds[key]['subtitle']=sounds[key]['subtitle'].replace('farmersdelight',NS)
    write_json(path,sounds)
    for path in (FD/'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        source=read_json(path);target=addon.rp/f'assets/{NS}/lang/{path.name}';language=read_json(target) if target.exists() else {}
        for key in keys:
            subtitle='subtitles.farmersdelight.'+key
            if subtitle in source:language[subtitle.replace('farmersdelight',NS)]=source[subtitle]
        write_json(target,language)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Ropes.java','kind':'native_rope_carriers',
        'source':'Original FD rope, rope fence/gate, safety net models and mechanics.',
        'detail':'Retain original visible models and source connection/spool/reel/bell/gate/bounce rules. Dry rope uses a noncolliding climbable vine; submerged rope uses a waterlogged ladder with a thin native collision strip. Native wooden carriers retain server fence/gate collision; conservative invisible client envelopes prevent movement corrections. Full-height interaction targets precede those envelopes, and removal publishes cleared masks before restoring upper air. Safety Net uses a bottom slab collision at 8/16 rather than the source thin 7..9/16 sheet and rejects piston movement to prevent a cached slab becoming a ghost block. Native carrier particles/mining/sounds and client prediction are platform adaptations.'})
    return {'available':sorted(NAMES),'states':states}
