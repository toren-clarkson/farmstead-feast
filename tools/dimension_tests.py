"""Registry and duplicate-dispatch checks in the runner's available world."""
from catalog import NS


def install_dimension_tests(test_data):
    commands, checks = [], []
    def check(condition, label):
        checks.append(label)
        commands.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    commands += [f'function {NS}:dimensions/register {{id:"minecraft:overworld"}}',
        f'execute store result score $ff_dim_before ff.test run data get storage {NS}:runtime dimensions',
        f'function {NS}:dimensions/register {{id:"minecraft:overworld"}}',
        f'execute store result score $ff_dim_after ff.test run data get storage {NS}:runtime dimensions']
    check('score $ff_dim_before ff.test = $ff_dim_after ff.test', 'dimension_registration_is_idempotent')
    check(f'data storage {NS}:runtime dimensions[{{id:"minecraft:overworld"}}]', 'valid_dimension_is_registered')
    commands += ['scoreboard players set $ff_dimension_valid cnk.dummy 0',
        f'function {NS}:dimensions/crops_in {{id:"minecraft:overworld"}}']
    check('score $ff_dimension_valid cnk.dummy matches 1', 'dimension_macro_confirms_valid_world')
    pan = '@e[type=minecraft:item_display,tag=ff.dimension_pan,limit=1]'
    commands += ['setblock 12 64 12 minecraft:magma_block',
        'summon minecraft:item_display 12.5 65.5 12.5 {Tags:["ff.dimension_pan","farmstead_feast.pan"],data:{ff:{raw:{id:"minecraft:beef",count:1}}}}',
        f'scoreboard players set {pan} ff.pan_total 120', f'scoreboard players set {pan} ff.pan_time 0',
        f'function {NS}:dimensions/stations_in {{id:"minecraft:overworld"}}']
    check(f'entity {pan}', 'duplicate_dispatch_fixture_exists')
    check(f'score {pan} ff.pan_time matches 0', 'overworld_pan_retains_original_dispatcher')
    commands += ['say FF_TEST_COMPLETE']
    path = test_data / 'function/dimensions/check.mcfunction'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(commands)+'\n', encoding='utf-8')
    return checks
