"""Rice panicles retain their processing state on the canonical CNK rice crop."""
from copy import deepcopy
from catalog import CNK,FD,NS,read_json


def rice_items(addon,book):
    from materials import nonfood_material
    nonfood_material(addon,'rice_panicle',0,'\uf100')
    book.food_filter.food.add(NS+':rice_panicle')
    # The seed pool and crop lifecycle stay canonical; only unthreshed harvests change.
    table=read_json(CNK/'cnk/data/cnk/loot_table/drops/crop/rice/break.json')
    grain=table['pools'][1]['entries'][0]
    panicle=deepcopy(grain);panicle['value']=NS+':materials/rice_panicle'
    # Actor state is prepared by the shared harvest callback before the loot runs.
    for entry,minimum in [(grain,1),(panicle,0)]:
        entry['condition']={'type':'minecraft:all_of','terms':['cnk:is_max_age/rice',{'type':'minecraft:int_value_check','value':{'type':'minecraft:score','target':{'type':'minecraft:fixed','name':'$ff_straw_tool'},'score':'cnk.dummy','fallback':0},'test':minimum}]}
    table['pools'][1]['entries']=[{'type':'minecraft:alternatives','children':[grain,panicle]}]
    addon.json('data/cnk/loot_table/drops/crop/rice/break.json',table)
    addon.changes.append({'path':'data/cnk/loot_table/drops/crop/rice/break.json','kind':'source_rice_panicles',
        'source':'FD rice_panicles block loot, rice and cutting/rice_panicle recipes, original panicle texture/name; canonical CNK rice harvest/replant callbacks.',
        'detail':'Mature bare-hand harvests produce unthreshed Rice Panicles; knife/scythe harvests still produce canonical rice plus Straw. Panicles craft into rice or cut into rice plus Straw. Preserve CNK seed drops, mature 3..5 harvest quantity, scythe bulk replanting and water lifecycle rather than creating a duplicate rice crop. Panicle processing is a distinct state; no self-conversion or multiplication. Rice Bales pack nine panicles, retain six face directions and native hay fall/fire behavior. All source pixels/names are reused.'})
    return {'items':['rice_panicle'],'variants':read_json(FD/'src/generated/resources/assets/farmersdelight/blockstates/rice_bale.json')['variants'],
        'canonical_crop':'cnk:rice_crop','harvest_adaptation':'Retain canonical CNK rice seed drops and mature 3..5 quantity; native FD mature upper plant yields one.'}
