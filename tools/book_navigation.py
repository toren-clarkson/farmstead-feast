"""Keep discovery navigation available and refresh stale completed-book caches."""
from catalog import CNK


def book_navigation(addon):
    root = CNK / 'cnk/data/cnk/function/cookbook'
    relative = 'cookbook/incomplete_recipe/buttons.mcfunction'
    addon.bridge(relative, '')
    destination = addon.dp / 'data/cnk/function' / relative
    destination.write_text('\n'.join(line.split(' run ', 1)[1] for line in
        (root / 'incomplete_recipe/buttons.mcfunction').read_text(encoding='utf-8').splitlines() if line) + '\n', encoding='utf-8')
    for direction in ('next', 'previous'):
        relative = f'cookbook/buttons/{direction}_incomplete_recipe.mcfunction'
        addon.bridge(relative, '')
        # The paired main functions can recurse when both cached results are -1.
        scan = [
            'data remove storage cnk:temp incomplete',
            'scoreboard players operation $incomplete_page cnk.dummy = @s cnk.cookbook_current_page',
            f'function cnk:cookbook/incomplete_recipe/calculate_{direction}/loop',
            f'execute unless score @s cnk.{direction}_incomplete_recipe matches 5.. run return 0',
        ]
        destination = addon.dp / 'data/cnk/function' / relative
        destination.write_text('\n'.join(scan) + '\n' + (root / f'buttons/{direction}_incomplete_recipe.mcfunction').read_text(encoding='utf-8'), encoding='utf-8')
    # Re-resolve for the clicking player: cnk:temp is shared between players.
    addon.function('cookbook/references/resolve', [
        'data modify storage cnk:temp cookbook.current_page set from storage cnk:temp cookbook.current_page_data',
        'function cnk:cookbook/database/get/main',
        'data modify storage cnk:temp cookbook.data set value {' + ','.join(f'slot_{n}:"item.cnk.unknown"' for n in range(1,20)) + '}',
        'execute store result score $ingredient_count cnk.dummy run data get storage cnk:temp cookbook.current_page.ingredients',
        'function cnk:cookbook/resolve_ingredients',
    ])
    reference = (root / 'buttons/reference_1.mcfunction').read_text(encoding='utf-8')
    reference = reference.replace('data modify storage cnk:temp cookbook.reference set from storage cnk:temp cookbook.current_page_data.ingredients[0].key',
        'function farmstead_feast:cookbook/references/resolve\n'
        'data remove storage cnk:temp cookbook.reference\n'
        'data modify storage cnk:temp cookbook.reference set from storage cnk:temp cookbook.current_page.ingredients[0].key')
    addon.bridge('cookbook/buttons/switch.mcfunction', '')
    switch = (root / 'buttons/switch.mcfunction').read_text(encoding='utf-8')
    extra = []
    for position in range(1,20):
        if position <= 5:addon.bridge(f'cookbook/buttons/reference_{position}.mcfunction', '')
        path = addon.dp / f'data/cnk/function/cookbook/buttons/reference_{position}.mcfunction'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(reference.replace('ingredients[0]',f'ingredients[{position-1}]'),encoding='utf-8')
        if position > 5:
            extra.append(f'execute if score @s cnk.cookbook_buttons matches 991{position} run function cnk:cookbook/buttons/reference_{position}')
    switch = switch.replace('scoreboard players reset @s cnk.cookbook_buttons', '\n'.join(extra) + '\n\nscoreboard players reset @s cnk.cookbook_buttons')
    (addon.dp/'data/cnk/function/cookbook/buttons/switch.mcfunction').write_text(switch,encoding='utf-8')
    addon.changes.append({'path':'data/cnk/function/cookbook/incomplete_recipe',
        'kind':'user_requested_persistent_discovery_buttons','source':'Original CNK navigation links and directional discovery loops.',
        'detail':'Always retain previous/next undiscovered-recipe trigger links. Scan the requested direction on every click so completed-book caches cannot hide newly added recipes. No result returns zero without changing the page, opening a dialog or issuing feedback; avoid the mutually recursive cached main functions.'})
