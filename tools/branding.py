"""Brand extension items without changing the base pack's tooltip translation."""

from catalog import NS, read_json, write_json


def branding(addon):
    def stamp(node):
        if isinstance(node, dict):
            components = node.get('components', {})
            custom = components.get('minecraft:custom_data', {}) if isinstance(components, dict) else {}
            if NS in custom or custom.get('cnk', {}).get('pan'):
                custom.setdefault(NS, {})['brand_version'] = '1'
            # The tooltip modifier ID is namespaced; its existing font is not.
            # Preserve CNK's font in literal recipe-result lore as well.
            if node.get('font') == f'{NS}:tooltip':
                node['font'] = 'cnk:tooltip'
            for value in node.values():
                stamp(value)
        elif isinstance(node, list):
            for value in node:
                stamp(value)
    for root, suffix in [(addon.dp, '.json')]:
        for path in root.rglob('*' + suffix):
            content = path.read_text(encoding='utf-8')
            if '"cnk:tooltip"' in content:
                path.write_text(content.replace('"cnk:tooltip"', f'"{NS}:tooltip"'), encoding='utf-8')
            if '"minecraft:custom_data"' in content:
                data = read_json(path)
                stamp(data)
                write_json(path, data)
    addon.json(f'data/{NS}/item_modifier/tooltip.json', {'type': 'minecraft:set_lore', 'mode': 'append', 'lore': [{'translate': f'{NS}.tooltip', 'font': 'cnk:tooltip', 'color': 'white', 'italic': False}]})
    # The enhanced canonical Pan is also the extension item shown by the user.
    path = addon.dp / f'data/{NS}/recipe/pan.json'
    recipe = read_json(path)
    for lore in recipe['result']['components'].get('minecraft:lore', []):
        if lore.get('translate') == 'cnk.tooltip':
            lore['translate'] = f'{NS}.tooltip'
    write_json(path, recipe)
    for path in (addon.rp / f'assets/{NS}/lang').glob('*.json'):
        language = read_json(path)
        language[f'{NS}.tooltip'] = '\ua001\ub001FARMSTEAD FEAST'
        write_json(path, language)
    # Migrate old copies once when their inventory changes. A version marker
    # keeps subsequent changes from rewriting already-correct items.
    line = {'translate': f'{NS}.tooltip', 'font': 'cnk:tooltip', 'color': 'white', 'italic': False}
    addon.json(f'data/{NS}/item_modifier/apply_brand.json', {'type': 'minecraft:sequence', 'functions': [
        {'type': 'minecraft:set_lore', 'mode': 'replace_section', 'offset': 0, 'size': 1, 'lore': [line]},
        {'type': 'minecraft:set_custom_data', 'tag': {NS: {'brand_version': '1'}}},
    ]})
    upgrade = {'type': 'minecraft:filtered', 'item_filter': {'predicates': {'minecraft:custom_data': {NS: {'brand_version': '1'}}}}, 'on_fail': f'{NS}:apply_brand'}
    addon.json(f'data/{NS}/item_modifier/brand_existing.json', {'type': 'minecraft:sequence', 'functions': [
        {'type': 'minecraft:filtered', 'item_filter': {'predicates': {'minecraft:custom_data': predicate}}, 'on_pass': upgrade}
        for predicate in [{NS: {}}, {'cnk': {'pan': True}}]
    ]})
    addon.json(f'data/{NS}/advancement/branding/refresh.json', {'criteria': {
        label: {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'predicates': {'minecraft:custom_data': predicate}}]}}
        for label, predicate in [('extension', {NS: {}}), ('pan', {'cnk': {'pan': True}})]},
        'requirements': [['extension', 'pan']], 'rewards': {'function': f'{NS}:branding/refresh'}})
    addon.function('branding/refresh', [*[f'item modify entity @s {slots} {NS}:brand_existing' for slots in ['hotbar.*', 'inventory.*', 'weapon.offhand', 'armor.head']], f'advancement revoke @s only {NS}:branding/refresh'])
    addon.function('branding/load', f'execute as @a run function {NS}:branding/refresh')
    addon.tag('minecraft', 'function', 'load', [f'{NS}:branding/load'])
    addon.changes.append({'path': f'assets/{NS}/lang/*.json', 'key': f'{NS}.tooltip', 'kind': 'user_requested_branding',
                          'source': 'User-provided name FARMSTEAD FEAST and original CNK tooltip font/icon',
                          'detail': 'Extension item lore says FARMSTEAD FEAST; retain the existing pixel font, icon and gold styling. The base cnk.tooltip translation stays unchanged.'})
