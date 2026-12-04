"""Resolve every manifest stack against the loaded game's full data registries."""
from catalog import ROOT,read_json,write_json


def install_manifest_tests(test_data):
    manifest=read_json(ROOT/'plugin/src/main/resources/recipes.json')
    checks=[]
    display='@e[type=minecraft:item_display,tag=ff.manifest_codec,limit=1]'
    commands=['summon minecraft:item_display 1 65 1 {Tags:["ff.manifest_codec"]}']
    stacks=list(manifest['items'].items())+[("camp_oven/"+row['source_recipe'],row) for row in manifest['camp_oven']]
    for index,(identifier,value) in enumerate(stacks):
        stack=value['stack']
        entry={'type':'minecraft:item','name':stack['id'],'modifier':[{'type':'minecraft:set_components','components':stack.get('components',{})}]}
        write_json(test_data/f'loot_table/manifest/{index}.json',{'pools':[{'rolls':1,'entries':[entry]}]})
        label='manifest_stack_'+identifier.replace(':','_').replace('/','_')
        checks.append(label)
        commands += [f'item replace entity {display} contents with minecraft:air',
            f'loot replace entity {display} contents loot farmstead_feast_test:manifest/{index}',
            f'execute unless items entity {display} contents {stack["id"]} run say FF_TEST_FAIL {label}']
    commands.append(f'kill {display}')
    return checks,commands
