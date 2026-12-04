"""Source material preparations on the canonical CNK Cutting Board."""

import json
import shutil

from catalog import CNK, FD, NS, ROOT, canonical, generated_resources, read_json, write_json
from food_content import add_discovery
from ingredients import Ingredients, ingredient_pattern
from png_image import Image, Raster


TOOLS = {'c:tools/knife': ('knife', 'item.cnk.iron_knife'),
         'minecraft:axes': ('axe', 'item.minecraft.iron_axe'),
         'minecraft:shovels': ('shovel', 'item.minecraft.iron_shovel'),
         'minecraft:hoes': ('hoe', 'item.minecraft.iron_hoe'),
         'minecraft:pickaxes': ('pickaxe', 'item.minecraft.iron_pickaxe'),
         'c:tools/shear': ('shears', 'item.minecraft.shears')}
TOOL_IDS = {'knife': 1, 'axe': 2, 'shovel': 3, 'hoe': 4, 'pickaxe': 5, 'shears': 6}
TOOL_SELECTORS = {'axe': '#minecraft:axes', 'shovel': '#minecraft:shovels',
                  'hoe': '#minecraft:hoes', 'pickaxe': '#minecraft:pickaxes', 'shears': 'minecraft:shears'}


def material_routes(aliases):
    from cabinets import NAMES
    from colonies import NAMES as COLONIES
    from baskets import NAMES as BASKETS
    from wild_plants import NAMES as WILD
    routes = []
    resolver = Ingredients(aliases)
    for identifier, path in sorted(generated_resources('recipe').items()):
        source = read_json(path)
        if source['type'] != 'farmersdelight:cutting' or not any(prefix in identifier for prefix in [':cutting/', ':salvaging/']):
            continue
        inputs = sorted(set().union(*(resolver.resolve(entry) for entry in source['ingredients'])))
        outputs = []
        for entry in source['result']:
            value = entry['item']
            outputs.append({'item': canonical(value['id'], aliases), 'count': value.get('count', 1), 'chance': entry.get('chance', 1)})
        if not all(value.startswith('minecraft:') or value in {NS+':'+name for name in NAMES|COLONIES|WILD|BASKETS|{'rice_panicle'}} for value in inputs):
            continue
        if not any(value in {NS+':'+name for name in WILD} for value in inputs) and not all(value['item'].startswith('minecraft:') or value['item'] in {NS + ':tree_bark', NS + ':straw',NS+':canvas','cnk:rice'} for value in outputs):
            continue
        tool = next((entry['tag'] for entry in source['tool'] if entry.get('tag') in TOOLS), None)
        if tool:
            routes.append({'source_recipe': identifier, 'accepted_ingredients': inputs, 'outputs': outputs,
                           'tool': TOOLS[tool][0], 'tool_name': TOOLS[tool][1],
                           'sound': source.get('sound', {}).get('sound_id')})
    return routes


def nonfood_material(addon, name, burn_ticks, character):
    components = {'minecraft:item_name': {'translate': f'item.{NS}.{name}'}, 'minecraft:item_model': f'{NS}:{name}',
                  '!minecraft:food': {}, '!minecraft:consumable': {},
                  'minecraft:cooking_fuel': {'burn_time': burn_ticks, 'speed_multiplier': 1.0},
                  'minecraft:compostable': {'layers': 'minecraft:compostable/low'},
                  'minecraft:custom_data': {NS: {'id': name}, 'smithed': {'ignore': {'functionality': True, 'crafting': True}}}}
    if not burn_ticks:
        components.pop('minecraft:cooking_fuel');components.pop('minecraft:compostable')
    elif name not in {'tree_bark','straw'}:
        components.pop('minecraft:compostable')
    addon.json(f'data/{NS}/loot_table/materials/{name}.json', {'pools': [{'rolls': 1, 'entries': [
        {'type': 'minecraft:item', 'name': 'minecraft:poisonous_potato', 'modifier': [
            {'type': 'minecraft:set_components', 'components': components}, 'cnk:tooltip']}]}]})
    source = FD / f'src/main/resources/assets/farmersdelight/textures/item/{name}.png'
    shutil.copyfile(source, addon.rp / f'assets/{NS}/textures/item/{name}.png')
    addon.json(f'assets/{NS}/models/item/{name}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{NS}:item/{name}'}}, asset=True)
    addon.json(f'assets/{NS}/items/{name}.json', {'model': {'type': 'minecraft:model', 'model': f'{NS}:item/{name}'}}, asset=True)
    image = Raster.open(source)
    Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 1)), image).save(addon.rp / f'assets/{NS}/textures/book/{name}.png')
    font_path = addon.rp / f'assets/{NS}/font/icons.json'
    font = read_json(font_path)
    font['providers'].append({'type': 'bitmap', 'file': f'{NS}:book/{name}.png', 'ascent': 15, 'height': 16, 'chars': [character]})
    write_json(font_path, font)
    for path in (FD / 'src/main/resources/assets/farmersdelight/lang').glob('*.json'):
        target = addon.rp / f'assets/{NS}/lang/{path.name}'
        language = read_json(target) if target.exists() else {}
        upstream = read_json(path)
        if f'item.farmersdelight.{name}' in upstream:
            language[f'item.{NS}.{name}'] = upstream[f'item.farmersdelight.{name}']
        if path.name == 'en_us.json':
            language[f'book.item.{NS}.{name}'] = character
        write_json(target, language)
    add_discovery(addon, NS + ':' + name)
    addon.changes.append({'path': f'assets/{NS}/textures/book/{name}.png', 'kind': 'alignment_background',
                          'source': str(source.relative_to(FD)), 'detail': 'Keep visible source pixels; add alpha=1 only outside the item, following the original book icon convention. Item name and texture are unchanged upstream assets.'})


def install_materials(addon, aliases, book):
    nonfood_material(addon, 'tree_bark', 200, '\ued00')
    nonfood_material(addon, 'canvas', 400, '\ued02')
    from straw import install_straw
    straw = install_straw(addon, nonfood_material)
    book.added_icons.update(read_json(addon.rp / f'assets/{NS}/lang/en_us.json'))
    routes = material_routes(aliases)
    checks = []
    for route in routes:
        recipe_id = route['source_recipe'].split(':', 1)[1]
        prefix = 'materials/' + recipe_id
        pools = []
        descriptions = []
        bonuses = []
        for number, part in enumerate(route['outputs']):
            item = part['item']
            if item.startswith('minecraft:'):entry={'type':'minecraft:item','name':item}
            else:
                namespace,name=item.split(':',1)
                root=addon.dp if namespace==NS else ROOT/'.cache/compiled-cnk/data-pack'
                path=next((root/f'data/{namespace}/loot_table/{folder}/{name}.json' for folder in ['food','materials','seeds'] if (root/f'data/{namespace}/loot_table/{folder}/{name}.json').exists()),None)
                if path is None:raise ValueError('Missing canonical cutting output: '+item)
                entry={'type':'minecraft:loot_table','value':namespace+':'+path.relative_to(root/f'data/{namespace}/loot_table').as_posix().removesuffix('.json')}
            entry['modifier'] = [{'type': 'minecraft:set_count', 'count': part['count']}]
            if part['chance'] < 1:
                # FD rolls each result unit independently and adds 10% per
                # Fortune level. A single whole-stack random_chance loses both.
                entry['modifier'][0]['count'] = 1
                bonus = prefix + '/bonus_' + str(number)
                addon.json(f'data/{NS}/loot_table/{bonus}.json', {'pools': [{'rolls': 1, 'entries': [entry]}]})
                bonuses.append(f'function {NS}:materials/cutting/chance {{base:{round(part["chance"] * 100000)}}}')
                bonuses += [f'function {NS}:materials/cutting/roll {{loot:"{NS}:{bonus}"}}'] * part['count']
            else:
                pools.append({'rolls': 1, 'entries': [entry]})
            if not book.food_filter.includes(route['outputs'][0]['item'], [frozenset(route['accepted_ingredients'])]):
                continue
            # Secondary outputs need a discovered hover name, not an extra icon.
            if number > 0 and item.startswith('minecraft:'):
                name=item.split(':')[1]
                label_type='block' if name in read_json(ROOT/'config/vanilla-block-labels.json')['block_items'] else 'item'
                output_key=label_type+'.minecraft.'+name
                add_discovery(addon, item, vanilla=True, key=output_key)
            else:
                output_key = book.entry(item)['key']
            descriptions.append({'check': output_key, 'count': part['count'], 'percent': int(round(part['chance'] * 100))})
        addon.json(f'data/{NS}/loot_table/{prefix}.json', {'pools': pools})
        commands = [f'loot spawn ~ ~-0.3 ~ loot {NS}:{prefix}'] + bonuses
        if route['sound']:
            commands.append(f'playsound {route["sound"]} block @a ~ ~ ~ 1 1')
        commands.append('function cnk:cutting_board/cut/finish')
        addon.function(prefix + '/finish', commands)
        for item in route['accepted_ingredients']:
            checks.append(f'execute if score $ff_material_tool cnk.dummy matches {TOOL_IDS[route["tool"]]} if data storage cnk:temp cutting_board.item{ingredient_pattern(item)} run return run function {NS}:{prefix}/finish')
        if not book.register(prefix, route['outputs'][0]['item'], [frozenset(route['accepted_ingredients'])], 'cutting_board', 'staple', route['outputs'][0]['count']):
            continue
        path = addon.dp / f'data/{NS}/function/cookbook/recipes/{prefix}/register.mcfunction'
        content = path.read_text(encoding='utf-8')
        content = content.replace('function cnk:cookbook/pages/register', '\n'.join([
            f'data modify storage cnk:temp register.material_tool_name set value "{route["tool_name"]}"',
            'data modify storage cnk:temp register.material_outputs set value ' + json.dumps(descriptions),
            f'data modify storage cnk:temp register.dialog_function set value "{NS}:materials/book/open"',
            'function cnk:cookbook/pages/register']))
        path.write_text(content, encoding='utf-8')
        # Give the new ingredient its own discoverable book page/link as well
        # as listing it in each wood-stripping recipe's secondary outputs.
        if recipe_id == 'cutting/oak_log':
            book.register('materials/tree_bark', NS + ':tree_bark', [frozenset(route['accepted_ingredients'])], 'cutting_board', 'staple', 1)
            bark_page = addon.dp / f'data/{NS}/function/cookbook/recipes/materials/tree_bark/register.mcfunction'
            bark_content = bark_page.read_text(encoding='utf-8')
            bark_content = bark_content.replace('function cnk:cookbook/pages/register', '\n'.join([
                f'data modify storage cnk:temp register.material_tool_name set value "{route["tool_name"]}"',
                'data modify storage cnk:temp register.material_outputs set value ' + json.dumps(descriptions),
                f'data modify storage cnk:temp register.dialog_function set value "{NS}:materials/book/open"',
                'function cnk:cookbook/pages/register']))
            bark_page.write_text(bark_content, encoding='utf-8')
    payload_guards = [
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:container"[0] run return fail',
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:bundle_contents"[0] run return fail',
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:charged_projectiles"[0] run return fail',
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:bees"[0] run return fail',
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:entity_data" run return fail',
        'execute if data storage cnk:temp cutting_board.item.components."minecraft:block_entity_data" run return fail',
    ]
    addon.function('materials/cutting/check', payload_guards + checks + ['return fail'])
    # Knife entry is invoked only after all original food routes failed.
    addon.function('materials/cutting/knife', ['execute if score $cut_check cnk.dummy matches 1 run return fail',
        'scoreboard players set $ff_material_tool cnk.dummy 1', f'function {NS}:materials/cutting/fortune', f'function {NS}:materials/cutting/check'])
    addon.tag('cnk', 'function', 'addons/recipes/cutting_board', [f'{NS}:materials/cutting/knife'])
    # Non-knife tools have a separate path, so an axe never runs a food recipe.
    addon.function('materials/cutting/nonknife', ['scoreboard players set $cut_check cnk.dummy 0',
        'data remove storage cnk:temp data', 'data modify storage cnk:temp data append from entity @s item',
        'function cnk:data_sanitiser/main', 'data modify storage cnk:temp cutting_board.item set from storage cnk:temp data[0]',
        f'function {NS}:materials/cutting/fortune', f'function {NS}:materials/cutting/check',
        'execute if score $cut_check cnk.dummy matches 1 as @p[tag=cnk.interact_cutting_board,distance=..20] unless entity @s[gamemode=creative] run function cnk:durability/mainhand/main',
        'execute if score $cut_check cnk.dummy matches 1 run swing @p[tag=cnk.interact_cutting_board,distance=..20] mainhand'])
    path = CNK / 'cnk/data/cnk/function/cutting_board/interact/on_interaction.mcfunction'
    source = path.read_text(encoding='utf-8')
    additions = []
    for name, selector in TOOL_SELECTORS.items():
        kind = TOOL_IDS[name]
        condition = f'if items entity @p[tag=cnk.interact_cutting_board,distance=..20] weapon.mainhand {selector}'
        additions += [f'execute {condition} run scoreboard players set $ff_material_tool cnk.dummy {kind}',
                      f'execute {condition} on vehicle on passengers if entity @s[type=minecraft:item_display,tag=cnk.cutting_board_item] at @s run return run function {NS}:materials/cutting/nonknife',
                      f'execute {condition} if items entity @p[tag=cnk.interact_cutting_board,distance=..20] weapon.offhand * run return run function cnk:cutting_board/item/offhand']
    addon.bridge('cutting_board/interact/on_interaction.mcfunction', '')
    addon.bridges[-1]['replacement'] = 'Dispatch axes, shovels, hoes, pickaxes and shears to tool-restricted material routes before the original knife interaction; preserve all food routes, offhand insertion, actor validation and existing durability handling.'
    target = addon.dp / 'data/cnk/function/cutting_board/interact/on_interaction.mcfunction'
    target.write_text(source.replace('data remove entity @s interaction', 'data remove entity @s interaction\n' + '\n'.join(additions)), encoding='utf-8')
    addon.function('materials/cutting/fortune', [
        'execute if score $ff_board_automation cnk.dummy matches 1 run return 1',
        f'data remove storage {NS}:temp material.tool',
        f'data modify storage {NS}:temp material.tool set from entity @p[tag=cnk.interact_cutting_board,distance=..20] SelectedItem',
        f'function {NS}:materials/cutting/read_fortune'])
    for relative in ['cutting_board/cut/main.mcfunction', 'cutting_board/cut/finish.mcfunction']:
        addon.bridge(relative, '')
        target = addon.dp / 'data/cnk/function' / relative
        content = target.read_text(encoding='utf-8')
        if relative.endswith('/main.mcfunction'):
            content = 'execute if entity @s[tag=farmstead_feast.board_carved] run return fail\n'+content
        if relative.endswith('/finish.mcfunction'):
            content = content.replace('kill @s', '\n'.join([
                'scoreboard players set $ff_board_count cnk.dummy 1',
                'execute if entity @s[tag=farmstead_feast.board_stack] store result score $ff_board_count cnk.dummy run data get entity @s item.count',
                'execute if score $ff_board_count cnk.dummy matches 2.. run item modify entity @s contents {"type":"minecraft:set_count","count":-1,"add":true}',
                'execute unless score $ff_board_count cnk.dummy matches 2.. run kill @s']))
        content = content.replace('execute if score $cut_check cnk.dummy matches 0 run function cnk:cutting_board/item/remove',
                                  'execute if score $cut_check cnk.dummy matches 0 run return fail')
        content = content.replace('as @p[tag=cnk.interact_cutting_board',
                                  'unless score $ff_board_automation cnk.dummy matches 1 as @p[tag=cnk.interact_cutting_board')
        content = content.replace('run swing @p[tag=cnk.interact_cutting_board',
                                  'unless score $ff_board_automation cnk.dummy matches 1 run swing @p[tag=cnk.interact_cutting_board')
        target.write_text(content, encoding='utf-8')
    # Non-knife automation must not select a nearby player's tool or award them a cut.
    target = addon.dp / f'data/{NS}/function/materials/cutting/nonknife.mcfunction'
    content = 'execute if entity @s[tag=farmstead_feast.board_carved] run return fail\n'+target.read_text(encoding='utf-8').replace('as @p[tag=cnk.interact_cutting_board',
        'unless score $ff_board_automation cnk.dummy matches 1 as @p[tag=cnk.interact_cutting_board').replace('run swing @p[tag=cnk.interact_cutting_board',
        'unless score $ff_board_automation cnk.dummy matches 1 run swing @p[tag=cnk.interact_cutting_board')
    target.write_text(content, encoding='utf-8')
    addon.bridge('cutting_board/hit/on_display.mcfunction', '')
    hit = addon.dp / 'data/cnk/function/cutting_board/hit/on_display.mcfunction'
    hit.write_text('execute if items entity @p[tag=cnk.hit_cutting_board,distance=..20] weapon.mainhand *[minecraft:custom_data~{cnk:{knife:true}}] if data entity @s Passengers[{Tags:["cnk.cutting_board_item"]}] run return run function '+NS+':materials/cutting/knife_hit\n'+hit.read_text(encoding='utf-8'),encoding='utf-8')
    addon.function('materials/cutting/knife_hit', [
        'tag @p[tag=cnk.hit_cutting_board,distance=..20] add cnk.interact_cutting_board',
        'execute on passengers if entity @s[type=minecraft:item_display,tag=cnk.cutting_board_item] at @s run function cnk:cutting_board/cut/main',
        'tag @p[tag=cnk.hit_cutting_board,distance=..20] remove cnk.interact_cutting_board'])
    addon.bridge('cutting_board/item/place.mcfunction', '')
    target = addon.dp / 'data/cnk/function/cutting_board/item/place.mcfunction'
    content = target.read_text(encoding='utf-8').replace('Tags:["cnk.cutting_board_item"]', 'Tags:["cnk.cutting_board_item","farmstead_feast.board_stack"]')
    content = content.replace('{"type":"minecraft:set_count","count":-1,"add":true}', '{"type":"minecraft:set_count","count":0}')
    content = content.replace('run item modify entity @p[tag=cnk.interact_cutting_board', 'unless entity @p[tag=cnk.interact_cutting_board,distance=..20,gamemode=creative] run item modify entity @p[tag=cnk.interact_cutting_board')
    target.write_text(content, encoding='utf-8')
    addon.bridge('cutting_board/item/remove.mcfunction', '')
    target = addon.dp / 'data/cnk/function/cutting_board/item/remove.mcfunction'
    content = target.read_text(encoding='utf-8')
    start=content.index('execute if data entity @s item.components')
    end=content.index('kill @s',start)
    content=content[:start]+f'function {NS}:materials/cutting/return_stack\n'+content[end:]
    target.write_text(content, encoding='utf-8')
    addon.function('materials/cutting/return_stack', [
        'data modify storage cnk:temp board_return set from entity @s item',
        'execute unless entity @s[tag=farmstead_feast.board_stack] run data modify storage cnk:temp board_return.count set value 1',
        'execute unless data storage cnk:temp board_return.count run data modify storage cnk:temp board_return.count set value 1',
        'execute if data storage cnk:temp board_return.components run function cnk:cutting_board/item/item_macro_components with storage cnk:temp board_return',
        'execute unless data storage cnk:temp board_return.components run function cnk:cutting_board/item/item_macro with storage cnk:temp board_return'])
    addon.bridge('cutting_board/break/break.mcfunction', '')
    target = addon.dp / 'data/cnk/function/cutting_board/break/break.mcfunction'
    content = target.read_text(encoding='utf-8')
    content = content[content.index('execute on passengers run kill @s'):]
    target.write_text(f'execute on passengers if entity @s[type=minecraft:item_display,tag=cnk.cutting_board_item] run function {NS}:materials/cutting/return_stack\n'+content, encoding='utf-8')
    for relative in ['cutting_board/item/item_macro.mcfunction','cutting_board/item/item_macro_components.mcfunction']:
        addon.bridge(relative, '')
        target = addon.dp / 'data/cnk/function' / relative
        content = target.read_text(encoding='utf-8')
        if '$(components)' in content:
            content = content.replace('"modifier": [', '"modifier": [{"type":"minecraft:set_count","count":$(count)},')
        else:
            content = content.replace('"name": "$(id)"', '"name": "$(id)", "modifier":[{"type":"minecraft:set_count","count":$(count)}]')
        target.write_text(content, encoding='utf-8')
    addon.function('materials/cutting/read_fortune', ['scoreboard players set $ff_material_fortune cnk.dummy 0',
        f'execute store result score $ff_material_fortune cnk.dummy run data get storage {NS}:temp material.tool.components."minecraft:enchantments"."minecraft:fortune"'])
    addon.function('materials/cutting/chance', ['$scoreboard players set $ff_material_chance cnk.dummy $(base)',
        'scoreboard players operation $ff_material_bonus cnk.dummy = $ff_material_fortune cnk.dummy',
        'scoreboard players set $ff_fortune_step cnk.dummy 10000',
        'scoreboard players operation $ff_material_bonus cnk.dummy *= $ff_fortune_step cnk.dummy',
        'scoreboard players operation $ff_material_chance cnk.dummy += $ff_material_bonus cnk.dummy'])
    addon.function('materials/cutting/roll', ['execute store result score $ff_material_roll cnk.dummy run random value 1..100000',
        '$execute if score $ff_material_roll cnk.dummy <= $ff_material_chance cnk.dummy run loot spawn ~ ~-0.3 ~ loot $(loot)'])
    material_book(addon,max(len(route["outputs"]) for route in routes))
    addon.changes.append({'path':f'data/{NS}/function/materials/cutting/bamboo_block/finish.mcfunction','kind':'source_bamboo_stripping','source':'FD generated cutting/bamboo_block recipe.','detail':'An axe on the canonical Cutting Board converts one bamboo block into one stripped bamboo block and one Straw, using the original axe-strip sound. Wrong tools leave the input intact. Non-food processing adds no cookbook page.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/CuttingBoards.java','kind':'canonical_board_automation',
        'source':'FD CuttingBoardBlock/BlockEntity, CuttingBoardDispenseBehavior and CuttingBoardRenderer; original CNK cutting-board functions and item display.',
        'detail':'Keep the canonical board and all existing recipes. Store one physical item as requested; reject further insertion while occupied, preserve names, process knife cuts on left-click and axe stripping on right-click. Return surplus from old physical stacks as world drops without deleting items. Normalize old visual-only copied counts to the single item originally charged. A transient invisible native container entity supplies vanilla hopper transfers and protection events; its inventory is saved in the original item display rather than duplicated in a second persistent store. Dispensers retain the selected tool, use its Fortune, wear it once on success and honor cancellation. Sneaking can embed a tool using the source carved position/angle. The canonical single-display presentation remains instead of FD multiple scattered stack copies; no new wording/artwork.'})
    imported = {row['source_recipe'] for row in routes}
    unavailable = []
    resolver = Ingredients(aliases)
    for identifier, path in sorted(generated_resources('recipe').items()):
        if ':salvaging/' not in identifier or identifier in imported:
            continue
        source = read_json(path)
        inputs = set().union(*(resolver.resolve(entry) for entry in source['ingredients']))
        unavailable.append({'source_recipe': identifier, 'unavailable_inputs': sorted(item for item in inputs if not item.startswith('minecraft:')),
                            'reason': 'Retain the entire source ingredient group; corresponding FD cabinets need their storage/block behavior first.'})
    return {'implemented': routes, 'material_items': ['tree_bark', 'straw', 'canvas','rice_panicle'], 'straw': straw, 'fuel': {'tree_bark_ticks': 200},
            'compostable': {'tree_bark_chance': 0.3},
            'fortune': {'chance_bonus_per_level': 0.1, 'rolls': 'Independently per output unit, using the FD default configuration; probability resolution 1/100000.'},
            'salvaging': {'implemented_count': sum(':salvaging/' in row['source_recipe'] for row in routes), 'pending': unavailable},
            'payload_protection': 'Leave nonempty stored-item/bee/projectile payloads and configured entity/block-entity items intact instead of discarding their contents. Other datapack identities retain the existing CNK sanitizer protection.',
            'pending': []}


def material_book(addon,max_outputs):
    path = addon.dp / f'data/{NS}/function/cookbook/recipe_template.mcfunction'
    template = path.read_text(encoding='utf-8')
    template = template.replace('{"translate":"book.$(tool)","font":"$(tool_font)"}',
                                '{"translate":"book.$(tool)","font":"$(tool_font)","hover_event":{"action":"show_text","value":{"translate":"$(material_tool_name)"}}}')
    start = '{"translate":"book.$(page_name)","font":"$(recipe_icon_font)","hover_event":'
    old = start + '{"action":"show_text","value":[{"translate":$(page_name)},{"text":" x$(result_count)"}]}}'
    if old not in template:
        raise ValueError('Original cookbook result hover changed')
    template = template.replace(old, start + '{"action":"show_text","value":$(material_output_hover)}}')
    addon.function('materials/book/template', template)
    addon.function('materials/book/open', [f'function {NS}:cookbook/build_layout with storage cnk:temp cookbook.data',
        'data modify storage cnk:temp cookbook.data.material_tool_name set from storage cnk:temp cookbook.current_page.material_tool_name',
        'data modify storage cnk:temp cookbook.data.material_output_hover set value []',
        *[line for index in range(max_outputs) for line in [
            f'execute if data storage cnk:temp cookbook.current_page.material_outputs[{index}] run data modify storage farmstead_feast:temp material.output set from storage cnk:temp cookbook.current_page.material_outputs[{index}]',
            f'execute if data storage cnk:temp cookbook.current_page.material_outputs[{index}] run function {NS}:materials/book/output with storage {NS}:temp material.output']],
        f'function {NS}:materials/book/template with storage cnk:temp cookbook.data'])
    addon.function('materials/book/output', [
        '$data modify storage farmstead_feast:temp material.check set value {check:"$(check)"}',
        f'execute store result score $ff_output_known cnk.dummy run function cnk:cookbook/check_flag with storage {NS}:temp material.check',
        'execute if data storage cnk:temp cookbook.current_page{discoverable:false} run scoreboard players set $ff_output_known cnk.dummy 1',
        'execute if data storage cnk:temp cookbook.data.material_output_hover[0] run data modify storage cnk:temp cookbook.data.material_output_hover append value {text:"\\n"}',
        '$execute if score $ff_output_known cnk.dummy matches 1 run data modify storage cnk:temp cookbook.data.material_output_hover append value {translate:"$(check)"}',
        'execute unless score $ff_output_known cnk.dummy matches 1 run data modify storage cnk:temp cookbook.data.material_output_hover append value {translate:"item.cnk.unknown"}',
        '$data modify storage cnk:temp cookbook.data.material_output_hover append value {text:" x$(count)"}',
        '$execute unless data storage farmstead_feast:temp material.output{percent:100} run data modify storage cnk:temp cookbook.data.material_output_hover append value {text:" ($(percent)%)"}',
    ])
    addon.changes.append({'path': f'data/{NS}/function/materials/book/template.mcfunction', 'kind': 'derived_material_recipe_tooltips',
                          'source': 'Original CNK page layout, vanilla tool translations and FD material recipe outputs/chances',
                          'detail': 'Keep the cutting-board illustration, page geometry, tabs and discovery. Station hover names the required tool; result hover lists source output quantities and chance percentages, hiding undiscovered output names with the original unknown translation.'})
