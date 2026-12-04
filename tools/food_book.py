"""Keep cooking/food preparation pages; never remove gameplay recipes."""
from catalog import ROOT,CNK,NS,read_json
from ingredients import MUSHROOMS

# Vanilla foods plus ordinary culinary ingredients/drinks that are not edible
# directly (raw eggs, grain, cocoa, milk). Tools and serving containers are not food.
VANILLA_FOOD=set(('apple baked_potato beef beetroot beetroot_soup bread carrot chicken chorus_fruit cod cooked_beef cooked_chicken cooked_cod cooked_mutton cooked_porkchop cooked_rabbit cooked_salmon cookie dried_kelp enchanted_golden_apple glow_berries golden_apple golden_carrot honey_bottle melon_slice mushroom_stew mutton poisonous_potato porkchop potato pufferfish pumpkin_pie rabbit rabbit_stew rotten_flesh salmon spider_eye suspicious_stew sweet_berries tropical_fish wheat sugar egg blue_egg brown_egg cocoa_beans milk_bucket red_mushroom brown_mushroom pumpkin').split())


class FoodBook:
    def __init__(self,addon):
        from food_content import food_metadata
        self.food={NS+':'+name for name in food_metadata()}|{NS+':onion',NS+':onion_soup'}
        self.food.update('minecraft:'+name for name in VANILLA_FOOD)
        self.food.update(MUSHROOMS)
        for root in [ROOT/'.cache/compiled-cnk/data-pack/data/cnk/loot_table/food',addon.dp/'data/cnk/loot_table/food']:
            for p in root.glob('*.json'):
                data=read_json(p)
                for pool in data.get('pools',[]):
                    for entry in pool.get('entries',[]):
                        for modifier in entry.get('modifier',[]):
                            if not isinstance(modifier,dict):continue
                            c=modifier.get('components',{})
                            edible='minecraft:food' in c or ('!minecraft:food' not in c and entry.get('name','').removeprefix('minecraft:') in VANILLA_FOOD)
                            drink=c.get('minecraft:consumable',{}).get('animation')=='drink'
                            if edible or drink:self.food.add('cnk:'+p.stem)
        self.food.update('cnk:'+name for name in ['any_meat','any_fish','any_vegetable','any_mushroom','any_fruit','any_egg','any_milk','any_cooking_oil'])
        self.removed=[]

    def includes(self,result,groups):
        return result in self.food or any(item in self.food for group in groups for item in group)

    def keep(self,recipe,result,groups):
        if self.includes(result,groups):return True
        self.removed.append({'recipe':recipe,'output':result,'ingredients':[sorted(g) for g in groups],
            'reason':'No food/culinary ingredient or food output; hide only the cookbook page.'})
        return False


def filter_original_pages(addon,filter):
    for p in (CNK/'cnk/data/cnk/cnk_recipe').glob('*.json'):
        definition=read_json(p)
        ingredients=[{v} for v in definition['ingredients']]
        if not filter.keep('cnk:'+definition['id'],'cnk:'+definition['id'],ingredients):
            destination=addon.dp/f'data/cnk/function/cookbook/pages/{definition["id"]}/register.mcfunction'
            destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_text('# Hidden from cookbook only: no food ingredient or output.\n',encoding='utf-8')

    # Cover original CNK and addon pages, including hand-authored registrations.
    import re
    source_root=CNK/'cnk/data/cnk/function/cookbook'
    for source in source_root.rglob('register.mcfunction'):
        text=source.read_text(encoding='utf-8')
        if re.search(r'register.tool set value "cnk\.(?:crafting_table|furnace|smoker)"',text):
            destination=addon.dp/'data/cnk/function/cookbook'/source.relative_to(source_root)
            destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_text('# Uses the native recipe book; hide only this cookbook page.\n',encoding='utf-8')

    addon.changes.append({'path':f'data/{NS}/function/cookbook','kind':'user_requested_page_filter','source':'User instructions and native crafting-table/furnace/smoker recipe books.','detail':'Omit native recipe-book station pages and the Straw explanation page; retain all gameplay recipes/unlocks and alternate CNK station pages.'})
