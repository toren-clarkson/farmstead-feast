"""FD knife-harvest ham drops without replacing another pack's mob loot table."""

from catalog import NS


def knife_harvest(addon):
    for mob in ['pig', 'hoglin']:
        for burning, food in [(False, 'ham'), (True, 'smoked_ham')]:
            name = mob + ('_burning' if burning else '')
            addon.json(f'data/{NS}/advancement/harvest/{name}.json', {'criteria': {'kill': {'trigger': 'minecraft:player_killed_entity', 'conditions': {
                'player': {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:equipment': {'mainhand': {'predicates': {'minecraft:custom_data': {'cnk': {'knife': True}}}}}}},
                'entity': {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'entity_type': 'minecraft:' + mob, 'minecraft:flags': {'is_on_fire': burning}}}}}}, 'rewards': {'function': f'{NS}:harvest/{name}'}})
            lines = [f'advancement revoke @s only {NS}:harvest/{name}']
            if mob == 'pig':
                lines += ['scoreboard players set $ff_looting cnk.dummy 0', 'execute store result score $ff_looting cnk.dummy run data get entity @s SelectedItem.components."minecraft:enchantments"."minecraft:looting"',
                          f'function {NS}:harvest/pig_chance', 'execute store result score $ff_roll cnk.dummy run random value 1..100',
                          'execute if score $ff_roll cnk.dummy > $ff_ham_chance cnk.dummy run return fail']
            lines += [f'execute at @s run loot spawn ~ ~ ~ loot {NS}:food/{food}']
            addon.function('harvest/' + name, lines)
    addon.function('harvest/pig_chance', ['scoreboard players operation $ff_ham_chance cnk.dummy = $ff_looting cnk.dummy',
        'scoreboard players set $ff_ten cnk.dummy 10', 'scoreboard players operation $ff_ham_chance cnk.dummy *= $ff_ten cnk.dummy',
        'scoreboard players add $ff_ham_chance cnk.dummy 50'])
    return {'items': ['ham', 'smoked_ham'], 'source': 'FD scavenging_ham/scavenging_smoked_ham loot modifiers',
            'pig_chance': '50% + 10% per Looting level', 'hoglin_chance': '100%',
            'conditions': 'Player knife kill; burning victim gives smoked ham, otherwise raw ham.',
            'adaptation': 'Drop at the killer\'s position through a hidden advancement; preserve existing mob loot tables and other loot-pack behavior.'}
