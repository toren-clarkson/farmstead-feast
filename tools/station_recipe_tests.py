"""Craft every plank variant and verify the canonical station components."""
from catalog import ROOT,NS,read_json


def install_station_recipe_tests(test_data):
    setup=['fill 0 73 0 15 73 15 minecraft:stone']
    checks,verify=[],[]
    def check(condition,label):
        checks.append(label);verify.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    report=read_json(ROOT/'reports/food-integrations.json')['station_recipes']['implemented']
    cutting=next(r for r in report if r['canonical_output']=='cnk:cutting_board')
    cases=[(cutting,plank) for plank in cutting['accepted_keys']['#']]
    cases += [(r,None) for r in report if r['canonical_output']!='cnk:cutting_board']
    for index,(row,plank) in enumerate(cases):
        x,z=(index%5)*3,2+(index//5)*4
        if x>15 or z>15:raise ValueError('Station test fixture escaped its ticking chunk')
        setup += [f'setblock {x} 75 {z} minecraft:air',f'setblock {x} 74 {z} minecraft:air',f'setblock {x} 74 {z} minecraft:crafter']
        # Catch outputs before item velocity can carry them out of the fixture.
        setup += [f'setblock {x} 74 {z-1} minecraft:air',f'setblock {x} 74 {z-1} minecraft:barrel']
        for y,line in enumerate(row['pattern']):
            for column,key in enumerate(line):
                if key==' ':continue
                item=plank if key=='#' and plank else row['accepted_keys'][key][0]
                setup.append(f'item replace block {x} 74 {z} container.{y*3+column} with {item} 1')
        setup.append(f'setblock {x} 75 {z} minecraft:redstone_block')
        name=row['canonical_output'].split(':')[1]
        result=read_json(ROOT/f'build/data-pack/data/{NS}/recipe/stations/{name}.json')['result']
        label=name+'_'+(plank.split(':')[1] if plank else 'source_pattern')
        area=f'x={x-1},y=73,z={z-2},dx=2,dy=4,dz=3'
        check(f'items block {x} 74 {z-1} container.* {result["id"]}[minecraft:item_model="{result["components"]["minecraft:item_model"]}"]',label+'_canonical_placeable_output')
        for key in row['accepted_keys']:
            material=plank if key=='#' and plank else row['accepted_keys'][key][0]
            checks.append(label+'_consumes_'+key.replace('/','sticks').replace('#','planks'))
            verify.append(f'execute if items block {x} 74 {z} container.* {material} run say FF_TEST_FAIL {checks[-1]}')
        if name=='camp_oven':
            verify += ['scoreboard players set $station_bucket ff.test 0',
                f'execute if items block {x} 74 {z} container.* minecraft:bucket run scoreboard players set $station_bucket ff.test 1',
                f'execute if items block {x} 74 {z-1} container.* minecraft:bucket run scoreboard players set $station_bucket ff.test 1',
                f'execute if entity @e[type=minecraft:item,{area},nbt={{Item:{{id:"minecraft:bucket"}}}}] run scoreboard players set $station_bucket ff.test 1']
            check('score $station_bucket ff.test matches 1','cooking_pot_source_recipe_returns_empty_bucket')
    p=test_data/'function/stations/verify.mcfunction';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('\n'.join(verify)+'\n')
    setup.append('schedule function farmstead_feast_test:stations/verify 60t replace')
    return checks,setup
