"""Keep cabbage distinct from lettuce while reusing CNK's crop lifecycle."""

import shutil

from catalog import CNK, FD, NS, read_json, write_json
from png_image import Image, Raster
from food_content import add_discovery


def cabbage(addon):
    seed = read_json(CNK / 'cnk/data/cnk/loot_table/seeds/lettuce_seeds.json')
    components = seed['pools'][0]['entries'][0]['modifier'][0]['components']
    components['minecraft:item_name'] = {'translate': f'item.{NS}.cabbage_seeds'}
    components['minecraft:item_model'] = f'{NS}:cabbage_seeds'
    components['minecraft:custom_data']['cnk']['ingredient']['type'] = f'{NS}.cabbage_seeds'
    components['minecraft:custom_data'][NS] = {'id': 'cabbage_seeds'}
    addon.json(f'data/{NS}/loot_table/seeds/cabbage_seeds.json', seed)
    addon.tag('cnk', 'loot_table', 'grass_seeds', [f'{NS}:seeds/cabbage_seeds'])
    addon.json(f'data/{NS}/predicate/cabbage_mature.json', {'type': 'minecraft:entity_scores', 'entity': 'this', 'scores': {'cnk.age': {'min': 7}}})
    mature = f'{NS}:cabbage_mature'
    addon.json(f'data/{NS}/loot_table/crops/cabbage.json', {'pools': [
        {'rolls': 1, 'entries': [{'type': 'minecraft:alternatives', 'children': [
            {'type': 'minecraft:loot_table', 'value': f'{NS}:food/cabbage', 'condition': mature},
            {'type': 'minecraft:loot_table', 'value': f'{NS}:seeds/cabbage_seeds'}]}]},
        {'rolls': 1, 'condition': mature, 'entries': [{'type': 'minecraft:loot_table', 'value': f'{NS}:seeds/cabbage_seeds',
            'modifier': [{'type': 'minecraft:set_count', 'count': {'type': 'minecraft:binomial', 'n': 3, 'p': 0.5714286}, 'add': True}]}]},
    ]})
    for name in ['place', 'setup', 'tick', 'replace']:
        source = (addon.dp / f'data/{NS}/function/crops/onion/{name}.mcfunction').read_text(encoding='utf-8')
        addon.function(f'crops/cabbage/{name}', source.replace('onion', 'cabbage'))
    particles = [f'execute if score @s cnk.age matches {age} run particle minecraft:item{{item:{{id:"minecraft:barrier",components:{{"minecraft:item_model":"{NS}:cabbage_crop","minecraft:custom_model_data":{{floats:[{age}]}}}}}}}} ~ ~0.2 ~ 0.28 0.3 0.28 0.07 70 force' for age in range(8)]
    addon.function('crops/cabbage/break', particles + [f'loot spawn ~ ~0.5 ~ loot {NS}:crops/cabbage', 'function cnk:crops/break/pumpkin'])
    hooks = {'plant': f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"cabbage_seeds"}}}}] run return run function {NS}:crops/cabbage/place',
             'tick': f'execute if entity @s[tag={NS}.cabbage_crop] run return run function {NS}:crops/cabbage/tick',
             'break': f'execute if entity @s[tag={NS}.cabbage_crop] run return run function {NS}:crops/cabbage/break',
             'harvest': f'execute if entity @s[tag={NS}.cabbage_crop] run return run function {NS}:crops/cabbage/replace'}
    for name, code in hooks.items():
        addon.function('crops/cabbage_hooks/' + name, code)
    for tag, hook in [('place_seed', 'plant'), ('crops/base_pumpkin', 'tick'), ('hit_crop', 'break'), ('interact_crop', 'harvest'), ('use_scythe', 'harvest')]:
        addon.tag('cnk', 'function', 'addons/' + tag, [f'{NS}:crops/cabbage_hooks/{hook}'])
    addon.bridge('cleanup/crop/base_pumpkin.mcfunction', f'function {NS}:crops/cabbage_hooks/break')
    addon.bridge('bone_meal_crop/switch.mcfunction', f'function {NS}:crops/cabbage_hooks/tick')

    model = read_json(CNK / 'cnk/assets/cnk/items/lettuce_crop.json')
    model['model']['cases'][0]['model']['model'] = f'{NS}:item/cabbage_seeds'
    model['model']['fallback']['entries'] = []
    for stage in range(8):
        template = read_json(CNK / f'cnk/assets/cnk/models/block/lettuce/{min(3, stage // 2)}.json')
        template['textures'] = {'crop': f'{NS}:block/cabbages_stage{stage}', 'particle': f'{NS}:block/cabbages_stage{stage}'}
        addon.json(f'assets/{NS}/models/block/cabbages_stage{stage}.json', template, asset=True)
        target = addon.rp / f'assets/{NS}/textures/block/cabbages_stage{stage}.png'
        shutil.copyfile(FD / f'src/main/resources/assets/farmersdelight/textures/block/cabbages_stage{stage}.png', target)
        model['model']['fallback']['entries'].append({'threshold': stage, 'model': {'type': 'minecraft:model', 'model': f'{NS}:block/cabbages_stage{stage}'}})
    addon.json(f'assets/{NS}/items/cabbage_crop.json', model, asset=True)
    source = FD / 'src/main/resources/assets/farmersdelight/textures/item/cabbage_seeds.png'
    shutil.copyfile(source, addon.rp / f'assets/{NS}/textures/item/cabbage_seeds.png')
    addon.json(f'assets/{NS}/models/item/cabbage_seeds.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{NS}:item/cabbage_seeds'}}, asset=True)
    addon.json(f'assets/{NS}/items/cabbage_seeds.json', {'model': {'type': 'minecraft:model', 'model': f'{NS}:item/cabbage_seeds'}}, asset=True)
    icon = Raster.open(source)
    Image.alpha_composite(Image.new('RGBA', icon.size, (0, 0, 0, 1)), icon).save(addon.rp / f'assets/{NS}/textures/book/cabbage_seeds.png')
    path = addon.rp / f'assets/{NS}/font/icons.json'
    font = read_json(path)
    font['providers'].append({'type': 'bitmap', 'file': f'{NS}:book/cabbage_seeds.png', 'height': 16, 'ascent': 15, 'chars': ['\ue200']})
    write_json(path, font)
    for language_file in (FD / 'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        path = addon.rp / f'assets/{NS}/lang/{language_file.name}'
        language = read_json(path) if path.exists() else {}
        original = read_json(language_file)
        for key in ['item.farmersdelight.cabbage_seeds', 'block.farmersdelight.cabbages']:
            if key in original:
                language[key.replace('farmersdelight', NS)] = original[key]
        if language_file.stem == 'en_us':
            language[f'book.item.{NS}.cabbage_seeds'] = '\ue200'
            language[f'book.{NS}.cabbage_seeds'] = language[f'book.{NS}.crop_seeds']
        write_json(path, language)
    for name in ['page', 'register']:
        source = (addon.dp / f'data/{NS}/function/cookbook/pages/onion_seeds/{name}.mcfunction').read_text(encoding='utf-8')
        source = source.replace('onion_seeds', 'cabbage_seeds').replace(f'item.{NS}.onion', f'item.{NS}.cabbage_seeds').replace(f'{NS}.crop_seeds', f'{NS}.cabbage_seeds')
        addon.function(f'cookbook/pages/cabbage_seeds/{name}', source)
    addon.tag('cnk', 'function', 'addons/cookbook/front', [f'{NS}:cookbook/pages/cabbage_seeds/register'])
    add_discovery(addon, NS + ':cabbage_seeds')
    # Reuse CNK's seed-specific toast artwork and wording.
    path = addon.dp / f'data/{NS}/advancement/cookbook/cabbage_seeds/toast.json'
    toast = read_json(path)
    toast['display']['title'][1]['translate'] = 'book.cnk.toast.unlock.seed'
    write_json(path, toast)
    addon.changes.append({'path': f'assets/{NS}/textures/book/cabbage_seeds.png', 'kind': 'alignment_background',
                          'source': 'Farmer\'s Delight cabbage seed icon', 'detail': 'Original visible pixels with the CNK alpha=1 alignment background; the seed page reuses the repaired CNK seed template.'})
