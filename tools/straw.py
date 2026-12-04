"""FD Straw harvesting with CNK's canonical knives, scythes and rice crop."""

from copy import deepcopy

from catalog import CNK, NS, ROOT, read_json, write_json


def install_straw(addon, register_material):
    register_material(addon, 'straw', 100, '\ued01')
    baseline = read_json(ROOT / 'config/vanilla-straw-loot.json')
    tools = {'type': 'minecraft:any_of', 'terms': [
        {'type': 'minecraft:match_tool', 'predicate': {'predicates': {'minecraft:custom_data': {'cnk': {tool: True}}}}}
        for tool in ['knife', 'scythe']]}
    for name, entry in baseline['tables'].items():
        relative = f'data/minecraft/loot_table/blocks/{name}.json'
        if (CNK / 'cnk' / relative).exists():
            raise ValueError('Merge CNK native block loot before adding Straw: ' + relative)
        table = deepcopy(entry['table'])
        conditions = [deepcopy(tools)]
        if name == 'wheat':
            conditions.append({'type': 'minecraft:match_block', 'blocks': 'minecraft:wheat', 'state': {'age': '7'}})
        else:
            conditions.append({'type': 'minecraft:random_chance', 'chance': 0.2})
        table['pools'].append({'rolls': 1, 'condition': {'type': 'minecraft:all_of', 'terms': conditions},
                               'entries': [{'type': 'minecraft:loot_table', 'value': f'{NS}:materials/straw'}]})
        addon.json(relative, table)
        addon.bridges.append({'path': relative, 'base_sha256': entry['sha256'],
            'source': 'Official Minecraft 26.3 server JAR; config/vanilla-straw-loot.json',
            'replacement': 'Keep every vanilla pool/modifier and append one FD Straw bonus pool. Reuse canonical CNK knives and include CNK scythes for consistent harvesting.'})
    addon.function('straw/is_harvester', [
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{cnk:{knife:true}}] run return 1',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{cnk:{scythe:true}}] run return 1',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{cnk:{scythe:true}}] run return 1',
        'return 0'])
    addon.function('straw/read_actor', ['scoreboard players set $ff_straw_tool cnk.dummy 0',
        *[f'execute as @p[tag={tag},distance=..20] store result score $ff_straw_tool cnk.dummy run function {NS}:straw/is_harvester'
          for tag in ['cnk.scythe_use', 'cnk.interact_crop', 'cnk.hit_crop']]])
    addon.function('straw/rice', [
        f'function {NS}:straw/read_actor',
        'execute unless score @s cnk.age >= @s cnk.max_age run return fail',
        f'function {NS}:straw/rice_with_tool'])
    addon.function('straw/rice_with_tool', [
        'execute unless score @s cnk.age >= @s cnk.max_age run return fail',
        'execute unless score $ff_straw_tool cnk.dummy matches 1 run return fail',
        f'loot spawn ~ ~0.5 ~ loot {NS}:materials/straw'])
    # Insert before the original break function kills the canonical crop entity.
    source = CNK / 'cnk/data/cnk/function/crops/rice/break.mcfunction'
    addon.bridge('crops/rice/break.mcfunction', '')
    target = addon.dp / 'data/cnk/function/crops/rice/break.mcfunction'
    target.write_text(f'function {NS}:straw/rice\n' + source.read_text(encoding='utf-8'), encoding='utf-8')
    addon.bridges[-1]['replacement'] = 'Add one Straw only for a mature canonical rice crop harvested by an active CNK knife/scythe user; keep original rice drops, cleanup and replanting.'
    return {'item': NS + ':straw', 'fuel_ticks': 100, 'compost_chance': 0.3,
        'sources': [{'block':'minecraft:short_grass','chance':0.2}, {'block':'minecraft:tall_grass','chance':0.2},
                    {'block':'minecraft:wheat','mature_age':7,'count':1}, {'crop':'cnk:rice','mature':'cnk.max_age','count':1}],
        'canonical_integration': 'Reuse the CNK rice crop and seed lifecycle, adding the unthreshed panicle processing state for bare-hand harvests. Reuse CNK knives and extend the source harvester category to CNK scythes, including offhand scythes and native bulk wheat harvest/replant.',
        'pending': ['Sandy shrub source requires its distinct plant integration', 'Straw crafting and block recipes']}
