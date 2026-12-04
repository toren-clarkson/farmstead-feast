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
    addon.changes.append({'path':'data/cnk/function/cookbook/incomplete_recipe',
        'kind':'user_requested_persistent_discovery_buttons','source':'Original CNK navigation links and directional discovery loops.',
        'detail':'Always retain previous/next undiscovered-recipe trigger links. Scan the requested direction on every click so completed-book caches cannot hide newly added recipes. No result returns zero without changing the page, opening a dialog or issuing feedback; avoid the mutually recursive cached main functions.'})
