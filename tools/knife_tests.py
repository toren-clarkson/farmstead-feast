"""Exercise actual recipe matching and ingredient consumption with native crafters."""
from catalog import NS


def install_knife_tests(test_data):
    setup, checks, verification = ['kill @e[type=minecraft:item]'], [], []
    for x, source, target, material in [(0,'flint_knife','stone_knife','flint'),(3,'iron_knife','iron_knife','iron_ingot'),(6,'golden_knife','golden_knife','gold_ingot'),(9,'diamond_knife','diamond_knife','diamond')]:
        setup += [f'setblock {x} 66 14 minecraft:air', f'setblock {x} 65 14 minecraft:air', f'setblock {x} 65 14 minecraft:crafter',
            f'data merge block {x} 65 14 {{Items:[{{Slot:0b,id:"minecraft:{material}",count:1}},{{Slot:3b,id:"minecraft:stick",count:1}}]}}',
            f'setblock {x} 66 14 minecraft:redstone_block']
        label = source + '_native_crafter_outputs_canonical_tool'
        checks.append(label)
        verification.append(f'execute unless entity @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:item_model":"cnk:{target}"}}}}}}] run say FF_TEST_FAIL {label}')
        label = source + '_native_crafter_consumes_source_inputs'
        checks.append(label)
        verification.append(f'execute if items block {x} 65 14 container.* * run say FF_TEST_FAIL {label}')
    verification.append('say FF_TEST_COMPLETE')
    path = test_data/'function/knives/check.mcfunction'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('\n'.join(verification)+'\n',encoding='utf-8')
    setup.append('schedule function farmstead_feast_test:knives/check 12t replace')
    return checks, setup
