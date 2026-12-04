"""Show a discovered valid alternative without discovering a different ingredient."""

import hashlib

from catalog import CNK, NS


def book_groups(addon):
    from book_navigation import book_navigation
    book_navigation(addon)
    relative = 'cookbook/resolve_ingredients.mcfunction'
    source = CNK / 'cnk/data/cnk/function' / relative
    destination = addon.dp / 'data/cnk/function' / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    original=source.read_text(encoding='utf-8')
    seventh=original[original.index('execute if score $ingredient_count cnk.dummy matches ..6'):]
    for number in range(8,20):original+='\n'+seventh.replace('matches ..6',f'matches ..{number-1}').replace('ingredients[6]',f'ingredients[{number-1}]').replace('slot_7',f'slot_{number}').replace('font_7',f'font_{number}')
    destination.write_text(f'function {NS}:cookbook/groups/resolve\n' + original,encoding='utf-8')
    addon.bridge('cookbook/open.mcfunction','')
    path=addon.dp/'data/cnk/function/cookbook/open.mcfunction'
    code=path.read_text(encoding='utf-8').replace('slot_7: "item.cnk.unknown",','slot_7: "item.cnk.unknown", '+''.join(f'slot_{n}: "item.cnk.unknown", ' for n in range(8,20))).replace('font_7: "cnk.book:base",','font_7: "cnk.book:base", '+''.join(f'font_{n}: "cnk.book:base", ' for n in range(8,20)))
    path.write_text(code,encoding='utf-8')
    auto=(CNK/'cnk/data/cnk/function/cookbook/auto_resolve.mcfunction').read_text(encoding='utf-8')
    for number in range(8,20):auto+='\ndata modify storage cnk:temp cookbook.data.slot_'+str(number)+' set from storage cnk:temp cookbook.current_page.ingredients['+str(number-1)+'].key\ndata modify storage cnk:temp cookbook.data.font_'+str(number)+' set from storage cnk:temp cookbook.current_page.ingredients['+str(number-1)+'].font\n'
    path=addon.dp/'data/cnk/function/cookbook/auto_resolve.mcfunction';path.write_text(auto,encoding='utf-8')
    addon.bridges.append({'path': 'data/cnk/function/' + relative,
                          'base_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                          'replacement': 'Resolve per-player ingredient alternatives before the original discovery checks. Never grant another plant or ingredient flag.'})
    lines = []
    for slot in range(9):
        lines.extend([
            f'data remove storage {NS}:temp book.group_representative',
            f'data modify storage {NS}:temp book.group_representative set from storage cnk:temp cookbook.current_page.ingredients[{slot}].representative',
            f'data modify storage {NS}:temp book.group_units set value 1',
            f'data modify storage {NS}:temp book.group_units set from storage cnk:temp cookbook.current_page.ingredients[{slot}].units',
            f'data remove storage {NS}:temp book.group_queue',
            f'data modify storage {NS}:temp book.group_queue set from storage cnk:temp cookbook.current_page.ingredients[{slot}].alternatives',
            f'data modify storage {NS}:temp book.group_slot set value {slot}',
            f'execute if data storage {NS}:temp book.group_queue[0] run function {NS}:cookbook/groups/find',
        ])
    addon.function('cookbook/groups/resolve', lines)
    addon.function('cookbook/groups/find', [
        f'data modify storage cnk:temp cookbook.ingredient.check set from storage {NS}:temp book.group_queue[0].key',
        'execute store result score $ff_group_known cnk.dummy run function cnk:cookbook/check_flag with storage cnk:temp cookbook.ingredient',
        f'execute if score $ff_group_known cnk.dummy matches 1 run return run function {NS}:cookbook/groups/select with storage {NS}:temp book',
        f'data remove storage {NS}:temp book.group_queue[0]',
        f'execute if data storage {NS}:temp book.group_queue[0] run function {NS}:cookbook/groups/find',
    ])
    addon.function('cookbook/groups/select', ['$data modify storage cnk:temp cookbook.current_page.ingredients[$(group_slot)] set from storage farmstead_feast:temp book.group_queue[0]', '$data modify storage cnk:temp cookbook.current_page.ingredients[$(group_slot)].units set from storage farmstead_feast:temp book.group_units', '$execute if data storage farmstead_feast:temp book.group_representative run data modify storage cnk:temp cookbook.current_page.ingredients[$(group_slot)].representative set from storage farmstead_feast:temp book.group_representative'])
    representative_icons(addon)


def representative_icons(addon):
    # Resolve the actual discovered ingredient first; a shared icon never grants another flag.
    destination=addon.dp/'data/cnk/function/cookbook/resolve_ingredients.mcfunction'
    original=destination.read_text(encoding='utf-8')
    if f'function {NS}:cookbook/groups/flags' not in original:
        addon.function('cookbook/groups/flags',original.removeprefix(f'function {NS}:cookbook/groups/resolve\n'))
    destination.write_text(f'function {NS}:cookbook/groups/resolve\nfunction {NS}:cookbook/groups/flags\nfunction {NS}:cookbook/groups/representatives\n',encoding='utf-8')
    commands=[]
    for i in range(9):
        guard=f'execute if data storage cnk:temp cookbook.current_page.ingredients[{i}].representative unless data storage cnk:temp cookbook.data{{slot_{i+1}:"item.cnk.unknown"}} run '
        commands += [guard+f'data modify storage cnk:temp cookbook.data.slot_{i+1} set value "item.minecraft.egg"',guard+f'data modify storage cnk:temp cookbook.data.font_{i+1} set value "cnk.book:icons"',guard+f'data modify storage cnk:temp cookbook.current_page.ingredients[{i}].key set value "item.minecraft.egg"']
    addon.function('cookbook/groups/representatives',commands)
    addon.changes.append({'path':'tools/food_recipes.py','kind':'normal_egg_group_icon','source':'Original CNK normal Egg icon, existing per-player alternative discovery and three compatible vanilla egg identities.','detail':'Prefer the normal Egg for interchangeable egg groups, including when only blue/brown egg is discovered. Keep actual recipe alternatives, strict single-egg requirements and discovery flags unchanged.'})
