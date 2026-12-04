"""Cooking-focused Trails & Tales content, using the existing FSF integrations."""
import re
import shutil
import json

from catalog import ROOT, CNK, FD, NS, read_json, write_json
from food_content import add_discovery
from ingredients import ingredient_pattern
from png_image import Image, Raster
from source_assets import _path

SOURCE = ROOT / 'full repos/Trail-And-Tales-Delight'
ASSETS = SOURCE / 'src/main/resources/assets/trailandtales_delight'
JAVA = SOURCE / 'src/main/java/show/tatd/mod'
PREFIX = 'trailandtales_delight:'
MERGES = {
    'cheese_slice': 'cnk:cheese', 'curd_block': 'cnk:cheese',
    'pottery_bowl': 'minecraft:bowl', 'pottery_cooking_pot': NS + ':camp_oven',
    'mud_stove': 'cnk:stove', 'cherry_iron_knife': 'cnk:iron_knife',
    'sniffer_eggshell_knife': 'cnk:iron_knife', 'pitcher_plant': 'minecraft:pitcher_plant',
}
OMITTED = {'lantern_fruit_crate', 'pitcher_taro_crate'}


def available_names():
    registry = (JAVA / 'init/ModItem.java').read_text(encoding='utf-8')
    return sorted(set(re.findall(r'ITEMS.register\("([a-z_]+)"', registry)) - set(MERGES) - OMITTED)


def target(name):
    return MERGES.get(name, NS + ':' + name)


def model(addon, identifier):
    if identifier.startswith('farmersdelight:'):
        from source_assets import model as fd_model
        identifier = identifier.replace('farmersdelight:block/', 'farmersdelight:block/template_')
        fd_model(addon, identifier)
        return identifier.replace('farmersdelight:', NS + ':')
    if not identifier.startswith(PREFIX):
        return identifier
    name = _path(identifier.replace(PREFIX, 'farmersdelight:', 1))
    data = read_json(ASSETS / f'models/{name}.json')
    if 'parent' in data:
        data['parent'] = model(addon, data['parent'])
    for key, value in data.get('textures', {}).items():
        if value.startswith('farmersdelight:'):
            relative = _path(value)
            destination = addon.rp / f'assets/{NS}/textures/{relative}.png'
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(FD / f'src/main/resources/assets/farmersdelight/textures/{relative}.png', destination)
            data['textures'][key] = NS + ':' + relative
            continue
        if not value.startswith(PREFIX):
            continue
        relative = _path(value.replace(PREFIX, 'farmersdelight:', 1))
        destination = addon.rp / f'assets/{NS}/textures/{relative}.png'
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ASSETS / f'textures/{relative}.png', destination)
        data['textures'][key] = NS + ':' + relative
    addon.json(f'assets/{NS}/models/{name}.json', data, asset=True)
    return NS + ':' + name


def metadata():
    text = (JAVA / 'TATDFoodValues.java').read_text(encoding='utf-8')
    durations = {k: int(v) for k, v in re.findall(r'int (\w+) = (\d+);', text)}
    names = {'CHEESE_PIE_SLICE': 'cherry_cheese_pie_slice', 'PITCHER_POD': 'baked_pitcher_pod',
             'TORCHFLOWER_SEEDS': 'baked_torchflower_seeds', 'TARO': 'pitcher_taro',
             'COOKED_TARO': 'cooked_pitcher_taro'}
    effects = {'DAMAGE_RESISTANCE': 'resistance', 'SLOW_FALLING': 'slow_falling',
               'FIRE_RESISTANCE': 'fire_resistance', 'ABSORPTION': 'absorption', 'REGENERATION': 'regeneration'}
    result = {}
    for key, body in re.findall(r'FoodProperties (\w+) = (.*?);', text, re.S):
        name = names.get(key, key.lower())
        nutrition = re.search(r'\.nutrition\((\d+)\)', body)
        saturation = re.search(r'\.saturationMod\(([\d.]+)f\)', body)
        n = int(nutrition[1]) if nutrition else 0
        row = {'nutrition': n, 'saturation': round(2 * n * float(saturation[1]), 6) if saturation else 0,
               'always': '.alwaysEat()' in body, 'effects': [], 'consumer': {}}
        for vanilla, custom, duration, amplifier in re.findall(r'MobEffectInstance\((?:MobEffects\.(\w+)|ModEffects\.(\w+)\.get\(\)), (\w+), (\d+)\)', body):
            if vanilla:
                row['effects'].append({'type': 'minecraft:apply_effects', 'effects': [{'id': 'minecraft:' + effects[vanilla], 'duration': durations[duration], 'amplifier': int(amplifier)}], 'probability': 1.0})
            elif custom == 'NOURISHMENT':
                row['consumer']['nourishment_ticks'] = durations[duration]
        result[name] = row
    return result


def install(addon, book, report):
    from assembly import compile_mix
    from recipe_compiler import compile_pot
    from camp_oven import register_page
    registry = (JAVA / 'init/ModItem.java').read_text(encoding='utf-8')
    registered = re.findall(r'ITEMS.register\("([a-z_]+)"', registry)
    info = metadata()
    names = available_names()
    language_path = addon.rp / f'assets/{NS}/lang/en_us.json'
    language = read_json(language_path)
    source_language = read_json(ASSETS / 'lang/en_us.json')
    font_path = addon.rp / f'assets/{NS}/font/icons.json'
    font = read_json(font_path)
    vanilla_book_icons(addon, font, language)
    consumers = {}
    for index, name in enumerate(names):
        food = info.get(name)
        components = {'minecraft:item_name': {'translate': f'item.{NS}.{name}'},
                      'minecraft:item_model': NS + ':' + name,
                      'minecraft:custom_data': {NS: {'id': name}, 'cnk': {'ingredient': {'type': NS + '.' + name}},
                                                'smithed': {'ignore': {'functionality': True, 'crafting': True}}}}
        if food:
            components['minecraft:food'] = {'nutrition': food['nutrition'], 'saturation': food['saturation'], 'can_always_eat': food['always']}
            components['minecraft:consumable'] = {'consume_seconds': 1.6}
            if food['effects']:
                components['minecraft:consumable']['on_consume_effects'] = food['effects']
            if food['consumer']:
                consumers[target(name)] = food['consumer']
        else:
            components.update({'!minecraft:food': {}, '!minecraft:consumable': {}})
        if name.endswith('_tea') or name == 'ancient_coffee':
            components['minecraft:consumable'].update(animation='drink', sound='minecraft:entity.generic.drink', has_consume_particles=False)
            components['minecraft:max_stack_size'] = 16
            components['minecraft:use_remainder'] = {'id': 'minecraft:glass_bottle', 'count': 1}
        if name == 'stuffed_sniffer_egg':
            components['minecraft:max_stack_size'] = 16
            components['minecraft:use_remainder'] = {'id': 'minecraft:bowl', 'count': 1}
        if name == 'golden_lantern_fruit':
            components['minecraft:rarity'] = 'rare'
        if name == 'ancient_coffee':
            components['minecraft:item_name']['color'] = 'gold'
        if name == 'lantern_fruit_seeds':
            components['minecraft:custom_data']['cnk']['seed'] = True
            seed = read_json(CNK / 'cnk/data/cnk/loot_table/seeds/tomato_seeds.json')['pools'][0]['entries'][0]['modifier'][0]['components']
            components.pop('!minecraft:food', None)
            components.pop('!minecraft:consumable', None)
            for key, value in seed.items():
                if key not in {'minecraft:item_name', 'minecraft:item_model', 'minecraft:custom_data'}:
                    components[key] = value
        if name in {'cherry_cake', 'cooked_sniffer_egg_block', 'stuffed_sniffer_egg_block'}:
            components['minecraft:max_stack_size'] = 1
        if name == 'pitcher_taro':
            components['minecraft:custom_data']['cnk']['ingredient']['generic'] = ['vegetable']
        if name in {'lantern_fruit', 'golden_lantern_fruit'}:
            components['minecraft:custom_data']['cnk']['ingredient']['generic'] = ['fruit']
        addon.json(f'data/{NS}/loot_table/food/{name}.json', {'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'minecraft:poisonous_potato', 'modifier': [{'type': 'minecraft:set_components', 'components': components}, 'cnk:tooltip']}]}]})
        item_model = model(addon, PREFIX + 'item/' + name)
        addon.json(f'assets/{NS}/items/{name}.json', {'model': {'type': 'minecraft:model', 'model': item_model}}, asset=True)
        texture = ASSETS / f'textures/item/{name}.png'
        image = Raster.open(texture)
        Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 1)), image).save(addon.rp / f'assets/{NS}/textures/book/{name}.png')
        char = chr(0xf000 + index)
        font['providers'].append({'type': 'bitmap', 'file': f'{NS}:book/{name}.png', 'height': 16, 'ascent': 15, 'chars': [char]})
        label = source_language.get('item.trailandtales_delight.' + name, source_language.get('block.trailandtales_delight.' + name))
        if not label:
            raise ValueError('Missing original name: ' + name)
        language[f'item.{NS}.{name}'] = label
        language[f'book.item.{NS}.{name}'] = char
        add_discovery(addon, target(name))
    write_json(font_path, font)
    write_json(language_path, language)
    book.added_icons.update(language)
    book.food_filter.food.update(target(n) for n in names)
    recipes = []

    def recipe(name, output, inputs, station='mixing_bowl', count=1, ticks=200, source=None, container=None):
        groups = [{target(v) if ':' not in v else v} if isinstance(v, str) else set(v) for v in inputs]
        output = target(output) if ':' not in output else output
        row = {'source_recipe': source or NS + ':trails_tales/' + name, 'canonical_output': output,
               'ingredient_groups': [sorted(g) for g in groups], 'quantity': count, 'station': station,
               'provenance': 'source_exact_after_canonical_mapping' if source else 'user_authorized_missing_recipe'}
        recipe_id = 'trails_tales/' + name
        row['book_recipe'] = recipe_id
        category = 'desserts' if any(part in output for part in ['cake', '_pie', 'cherry_cheese']) else 'feasts' if output.endswith('_block') else 'light' if output.endswith('_tea') or output.endswith(':ancient_coffee') else 'staple'
        if source == PREFIX + 'cutting/pitcher_plant':
            row['provenance'] = 'source_recipe_adapted'
        if station == 'mixing_bowl':
            compile_mix(addon, recipe_id, groups, output, count)
            book.register(recipe_id, output, groups, station, category, count, compress=True)
        elif station == 'cutting_board':
            pools = [{'rolls': 1, 'entries': [{'type': 'minecraft:loot_table', 'value': output.split(':')[0] + ':food/' + output.split(':')[1], 'modifier': [{'type': 'minecraft:set_count', 'count': count}]}]}]
            addon.json(f'data/{NS}/loot_table/recipe_drops/{recipe_id}.json', {'pools': pools})
            addon.function(f'recipes/{recipe_id}/cut', [f'loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{recipe_id}', 'function cnk:cutting_board/cut/finish'])
            addon.function(f'recipes/{recipe_id}/check', [f'execute if data storage cnk:temp cutting_board.item{ingredient_pattern(next(iter(groups[0])))} run return run function {NS}:recipes/{recipe_id}/cut'])
            addon.tag('cnk', 'function', 'addons/recipes/cutting_board', [f'{NS}:recipes/{recipe_id}/check'])
            book.register(recipe_id, output, groups, station, category, count)
        elif station == 'camp_oven':
            row.update(cooking_ticks=ticks, experience=.8, serving_container=container, distinct_slots=True)
            report['camp_oven']['implemented_definitions'].append(row.copy())
            register_page(addon, book, recipe_id, output, groups, container, count, category)
            if len(groups) <= 5:
                compile_pot(addon, recipe_id, groups + ([{container}] if container else []), output.split(':')[0] + ':food/' + output.split(':')[1], count, ticks, serving_container=container)
        else:
            row.update(recipe=NS + ':paper/' + recipe_id, type='minecraft:' + station, cooking_ticks=ticks, experience=.2,
                       special_always_known=True, discovery={'criteria': {}})
            report['paper_recipes']['implemented'].append(row.copy())
        recipes.append(row)

    recipe('cherry_petal', 'cherry_petal', ['minecraft:pink_petals'], count=1)
    recipe('dried_cherry_petal', 'dried_cherry_petal', ['cherry_petal'], 'smelting')
    recipe('baked_pitcher_pod', 'baked_pitcher_pod', ['minecraft:pitcher_pod'], 'smelting')
    recipe('baked_torchflower_seeds', 'baked_torchflower_seeds', ['minecraft:torchflower_seeds'], 'smelting')
    recipe('pitcher_taro', 'pitcher_taro', ['minecraft:pitcher_plant'], 'cutting_board', source=PREFIX + 'cutting/pitcher_plant')
    recipe('cooked_pitcher_taro', 'cooked_pitcher_taro', ['pitcher_taro'], 'smelting')
    recipe('lantern_fruit_seeds', 'lantern_fruit_seeds', ['minecraft:torchflower_seeds', 'minecraft:glow_berries'])
    recipe('lantern_fruit_seed_recovery', 'lantern_fruit_seeds', ['lantern_fruit'], 'cutting_board', count=2)
    recipe('golden_lantern_fruit', 'golden_lantern_fruit', ['lantern_fruit'] + ['minecraft:gold_ingot'] * 8)
    recipe('cheese_wheel', 'cheese_wheel', ['cnk:cheese'] * 4, station='crafting_shaped', source=PREFIX + 'cheese_wheel')
    report['paper_recipes']['implemented'][-1].update(pattern=['##', '##'], keys={'#': ['cnk:cheese']})
    recipe('cheese_slices', 'cnk:cheese', ['cheese_wheel'], 'cutting_board', count=4, source=PREFIX + 'cutting/cheese_wheel')
    recipe('curd', 'cnk:cheese', ['minecraft:milk_bucket'] * 4 + [{'minecraft:sugar', 'minecraft:honey_bottle'}] * 2,
           'camp_oven', ticks=600, source=PREFIX + 'cooking/curd_block')
    recipe('cherry_cheese_slice', 'cherry_cheese_slice', ['cnk:cheese', 'cherry_petal'])
    recipe('cherry_cake', 'cherry_cake', ['minecraft:cake', 'cherry_petal', 'cherry_petal'])
    recipe('cherry_cheese_pie', 'cherry_cheese_pie', ['cnk:dough', 'cnk:cheese', 'cherry_petal', 'minecraft:sugar'])
    for whole, part in [('cherry_cake', 'cherry_cake_slice'), ('cherry_cheese_pie', 'cherry_cheese_pie_slice')]:
        recipe(whole + '_slices', part, [whole], 'cutting_board', count=4, source=PREFIX + 'cutting/' + whole)
    for tea, inputs in [('cherry_petal_tea', ['dried_cherry_petal']), ('torchflower_tea', ['minecraft:torchflower']),
                        ('pitcher_plant_tea', ['minecraft:pitcher_plant']), ('ancient_coffee', ['baked_pitcher_pod', 'baked_torchflower_seeds'])]:
        recipe(tea, tea, inputs + ['minecraft:sugar'], 'camp_oven', container='minecraft:glass_bottle')
    recipe('cooked_sniffer_egg', 'cooked_sniffer_egg_block', ['minecraft:sniffer_egg'], 'smelting', ticks=600)
    recipe('fried_sniffer_egg', 'fried_sniffer_egg', ['minecraft:sniffer_egg'], 'camp_oven', count=4, ticks=600)
    recipe('stuffed_sniffer_egg', 'stuffed_sniffer_egg_block', ['sniffer_eggshell', 'fried_sniffer_egg', 'cooked_pitcher_taro', 'farmstead_feast:cabbage', 'cnk:rice'], 'camp_oven', ticks=400)
    feasts(addon, report)
    lantern_crop(addon)
    report['food_definitions'] = sorted(set(report['food_definitions']) | set(names))
    report['summary']['food_definitions'] = len(report['food_definitions'])
    report['summary']['trails_tales_recipes'] = len(recipes)
    report['trails_tales'] = {'available': names, 'recipes': recipes, 'consumers': consumers,
        'items': [{'source': PREFIX + n, 'target': target(n), 'status': 'omitted_storage_decoration' if n in OMITTED else 'merged' if n in MERGES else 'implemented'} for n in registered],
        'adaptations': ['Canonical CNK cheese removes the need for a separate curd-aging mechanic.', 'Pitcher taro consumes the vanilla plant; returning the merged plant as well would allow unlimited taro.', 'The optional Comfort buff is omitted; original vanilla effects and existing Nourishment remain.', 'Missing source recipes are authored with user approval. Optional mod compatibility and decorative storage crates are excluded.']}
    rename_duplicates(addon, language_path)
    for source in (ASSETS / 'lang').glob('*.json'):
        if source.name == 'en_us.json':
            continue
        translations = read_json(source)
        path = addon.rp / f'assets/{NS}/lang/{source.name}'
        language = read_json(path) if path.exists() else {}
        for name in names:
            label = translations.get('item.trailandtales_delight.' + name, translations.get('block.trailandtales_delight.' + name))
            if label:
                language[f'item.{NS}.{name}'] = label
        write_json(path, language)
    addon.changes.append({'path': 'tools/trails_tales.py', 'kind': 'trails_tales_cooking_port', 'source': str(SOURCE.relative_to(ROOT)),
        'detail': 'Original source item/block textures, models, English labels and food properties. Reuse existing stations, feasts, tomato crop lifecycle and discovery. Missing recipes authored with explicit user approval; see trails_tales recipe provenance. Icons receive only the existing one-alpha alignment background. Canonical mappings and excluded decoration are enumerated in the report.'})


def feasts(addon, report):
    for name, serving, count, pie in [('cheese_wheel', 'cnk:cheese', 4, True), ('cherry_cake', target('cherry_cake_slice'), 4, True),
                                      ('cherry_cheese_pie', target('cherry_cheese_pie_slice'), 4, True),
                                      ('cooked_sniffer_egg_block', target('fried_sniffer_egg'), 4, False),
                                      ('stuffed_sniffer_egg_block', target('stuffed_sniffer_egg'), 4, False)]:
        variants = read_json(ASSETS / f'blockstates/{name}.json')['variants']
        states = {}
        for remaining in range(count + 1):
            states[str(remaining)] = {}
            for face in ['north', 'east', 'south', 'west']:
                key = f'bites={4-remaining},facing={face}' if pie else f'servings={remaining}' if name.startswith('stuffed') else ''
                value = variants.get(key, variants.get(f'bites=0,facing={face}', next(iter(variants.values()))))
                source = PREFIX + 'block/sniffer_eggshell' if not pie and remaining == 0 else value['model']
                converted = model(addon, source)
                identifier = f'trails_tales/feasts/{name}/{remaining}'
                addon.json(f'assets/{NS}/items/{identifier}.json', {'model': {'type': 'minecraft:model', 'model': converted}}, asset=True)
                states[str(remaining)][face] = {'model': NS + ':' + identifier, 'yaw': value.get('y', 0)}
        row = {'source': name, 'item': target(name), 'pie': pie, 'servings': [serving] * count,
               'containers': ['minecraft:bowl' if name.startswith('stuffed') else None] * count,
               'leftovers': not pie, 'models': states,
               'drops': {str(i): [target(name)] if i == count else [target('sniffer_eggshell')] if not pie else [] for i in range(count + 1)}, 'sneak_place': False}
        report['feasts']['definitions'].append(row)


def lantern_crop(addon):
    """Reuse the canonical tomato hooks and scheduler with a second crop identity."""
    def convert(text):
        text = '\n'.join(line for line in text.splitlines() if ':main/harvest_ropelogged_tomato' not in line)
        return (text.replace('farmstead_feast:tomato/', 'farmstead_feast:trails_tales/tomato/')
                .replace('cnk:crops/tomato/', 'farmstead_feast:trails_tales/crops/')
                .replace('cnk:seeds/tomato/', 'farmstead_feast:trails_tales/seeds/')
                .replace('cnk:tomato_crop', 'farmstead_feast:lantern_fruit_crop')
                .replace('farmstead_feast:tomato_rope_crop', 'farmstead_feast:lantern_fruit_rope_crop')
                .replace('cnk:drops/crop/tomato/break', 'farmstead_feast:trails_tales/tomato/break')
                .replace('"cnk.tomato_crop","cnk.crop"', '"cnk.tomato_crop","farmstead_feast.lantern_crop","cnk.crop"')
                .replace('block.cnk.tomato_crops', 'item.farmstead_feast.lantern_fruit_seeds')
                .replace('cnk:tomato_crops', 'farmstead_feast:lantern_fruit_crop')
                .replace('Tomato Crops', 'Lantern Fruit Vine'))
    for directory, destination in [('seeds/tomato', 'seeds'), ('crops/tomato', 'crops')]:
        for source in (CNK / 'cnk/data/cnk/function' / directory).glob('*.mcfunction'):
            override = addon.dp / 'data/cnk/function' / directory / source.name
            code = (override if override.exists() else source).read_text(encoding='utf-8')
            addon.function('trails_tales/' + destination + '/' + source.stem, convert(code))
            if directory.startswith('crops/'):
                override.parent.mkdir(parents=True, exist_ok=True)
                override.write_text(f'execute if entity @s[tag={NS}.lantern_crop] run return run function {NS}:trails_tales/crops/{source.stem}\n' + code, encoding='utf-8')
    for source in list((addon.dp / f'data/{NS}/function/tomato').glob('*.mcfunction')):
        code = source.read_text(encoding='utf-8')
        addon.function('trails_tales/tomato/' + source.stem, convert(code))
        source.write_text(f'execute if entity @s[tag={NS}.lantern_crop] run return run function {NS}:trails_tales/tomato/{source.stem}\n' + code, encoding='utf-8')
    for name in ['harvest', 'break']:
        data = read_json(addon.dp / f'data/{NS}/loot_table/tomato/{name}.json')
        text = json.dumps(data).replace('cnk:food/tomato', NS + ':food/lantern_fruit').replace('cnk:food/rotten_tomato', NS + ':food/golden_lantern_fruit').replace('cnk:seeds/tomato_seeds', NS + ':food/lantern_fruit_seeds')
        addon.json(f'data/{NS}/loot_table/trails_tales/tomato/{name}.json', json.loads(text))
    for hanging in [False, True]:
        entries = []
        for age in range(8):
            crop = 'lantern_fruits' if hanging or age >= 4 else 'budding_lantern_fruit'
            states = read_json(ASSETS / f'blockstates/{crop}.json')['variants']
            key = f'age={max(age-4, 0) if hanging else age if age<4 else age-4}' + (',ropelogged=' + str(hanging).lower() if crop == 'lantern_fruits' else '')
            converted = model(addon, states[key]['model'])
            wrapper = f'lantern_{"rope" if hanging else "root"}_{age}'
            addon.json(f'assets/{NS}/models/block/{wrapper}.json', {'parent': converted, 'display': {'ground': {'rotation': [0, 0, 0], 'translation': [0, 8, 0], 'scale': [1, 1, 1]}}}, asset=True)
            entries.append({'threshold': age, 'model': {'type': 'minecraft:model', 'model': f'{NS}:block/{wrapper}'}})
        name = 'lantern_fruit_rope_crop' if hanging else 'lantern_fruit_crop'
        addon.json(f'assets/{NS}/items/{name}.json', {'model': {'type': 'minecraft:range_dispatch', 'property': 'minecraft:custom_model_data', 'index': 0, 'fallback': entries[0]['model'], 'entries': entries}}, asset=True)
    addon.function('trails_tales/plant', [f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"lantern_fruit_seeds"}}}}] run return run function {NS}:trails_tales/seeds/place'])
    addon.tag('cnk', 'function', 'addons/place_seed', [NS + ':trails_tales/plant'])


def vanilla_book_icons(addon, font, language):
    client = ROOT / 'config/trails-tales-vanilla-icons.json'
    # Pinned original vanilla pixels are stored alongside the other ingredient icons.
    import base64
    for index, row in enumerate(read_json(client)):
        name = row['name']
        destination = addon.rp / f'assets/{NS}/textures/book/trails_tales/{name}.png'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(base64.b64decode(row['base64']))
        raster = Raster.open(destination)
        Image.alpha_composite(Image.new('RGBA', raster.size, (0, 0, 0, 1)), raster).save(destination)
        char = chr(0xf300 + index)
        font['providers'].append({'type': 'bitmap', 'file': f'{NS}:book/trails_tales/{name}.png', 'height': 16, 'ascent': 15, 'chars': [char]})
        key = ('block' if name in {'pink_petals', 'pitcher_plant', 'torchflower', 'sniffer_egg'} else 'item') + '.minecraft.' + name
        language['book.' + key] = char
        addon.changes.append({'path': str(destination.relative_to(addon.rp)), 'kind': 'original_vanilla_ingredient_icon', 'source': row['source'], 'detail': 'Original 26.3 pixels; the existing one-alpha transparent background preserves the cookbook icon advance.'})


def rename_duplicates(addon, path):
    language = read_json(path)
    language.update({f'item.{NS}.shepherds_pie': 'Rustic Shepherd\'s Pie',
                     f'block.{NS}.shepherds_pie_block': 'Rustic Shepherd\'s Pie',
                     f'item.{NS}.whole_shepherds_pie_block': 'Rustic Shepherd\'s Pie',
                     f'item.{NS}.stuffed_pumpkin': 'Harvest Stuffed Pumpkin',
                     f'block.{NS}.stuffed_pumpkin_block': 'Harvest Stuffed Pumpkin',
                     f'item.{NS}.whole_stuffed_pumpkin_block': 'Harvest Stuffed Pumpkin'})
    write_json(path, language)
    addon.changes.append({'path': str(path.relative_to(addon.rp)), 'kind': 'distinct_retained_dish_names',
        'source': 'User request to distinguish legitimate FD/CNK duplicate dish names.',
        'detail': 'English FD variants become Rustic Shepherd\'s Pie and Harvest Stuffed Pumpkin (whole and portions). CNK names, all IDs, recipes, discoveries and saved items remain unchanged.'})
