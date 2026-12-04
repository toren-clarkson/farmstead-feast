"""Exercise each imported chest entry and real native chest integration."""
from copy import deepcopy
import zipfile
import json
from catalog import ROOT, NS, read_json, write_json


def install_structure_loot_tests(test_data, archive_path):
    rows = read_json(ROOT/'reports/food-integrations.json')['structure_loot']['implemented']
    checks, commands = [], []
    actor = '@e[type=minecraft:item_display,tag=ff.chest_loot_test,limit=1]'
    commands.append('summon minecraft:item_display 14.5 66 14.5 {Tags:["ff.chest_loot_test"]}')
    count = 0
    with zipfile.ZipFile(archive_path) as archive:
        for row in rows:
            table = json.loads(archive.read('data/'+NS+'/loot_table/'+row['addon_table'].split(':')[1]+'.json'))
            for pool in table['pools']:
                for entry in pool['entries']:
                    if entry['type']=='minecraft:empty':
                        continue
                    name = 'structure_loot/forced_'+str(count)
                    write_json(test_data/f'loot_table/{name}.json', {'pools':[{'rolls':1,'entries':[deepcopy(entry)]}]})
                    commands.append(f'loot replace entity {actor} contents loot farmstead_feast_test:{name}')
                    loot = entry['value']
                    ns,path = loot.split(':')
                    if ns==NS:
                        expected = f'items entity {actor} contents *[minecraft:custom_data~{{{NS}:{{id:"{path.split("/")[-1]}"}}}}]'
                    else:
                        prototype = read_json(ROOT/'.cache/compiled-cnk/data-pack/data/cnk/loot_table'/f'{path}.json')
                        components = next(m['components'] for m in prototype['pools'][0]['entries'][0]['modifier'] if isinstance(m,dict) and 'components'in m)
                        model = components['minecraft:item_model']
                        expected = f'items entity {actor} contents *[minecraft:item_model="{model}"]'
                    label = 'structure_loot_entry_'+str(count)
                    checks.append(label)
                    commands.append(f'execute unless {expected} run say FF_TEST_FAIL {label}')
                    if any(m.get('type')=='minecraft:enchant_randomly' for m in entry.get('modifier',[])):
                        label = 'structure_loot_enchanted_knife_'+str(count)
                        checks.append(label)
                        commands.append(f'execute unless data entity {actor} item.components."minecraft:enchantments" run say FF_TEST_FAIL {label}')
                    count += 1
            # Generate the full bridged vanilla table in an actual container.
            commands += ['setblock 14 65 14 minecraft:chest', 'data merge block 14 65 14 {Items:[]}',
                f'loot insert 14 65 14 loot {row["vanilla_table"]}']
            label = 'native_structure_chest_'+row['vanilla_table'].replace(':','_').replace('/','_')
            checks.append(label)
            commands.append(f'execute unless items block 14 65 14 container.* * run say FF_TEST_FAIL {label}')
    return checks, commands
