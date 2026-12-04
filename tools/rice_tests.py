"""Real crop-loot preparation states, maturity and canonical rice seed preservation."""
from catalog import NS


def rice_commands():
    checks,commands=[],[]
    crop='@e[type=minecraft:item_display,tag=ff.rice_preparation,limit=1]'
    for age,tool in [(0,0),(5,0),(5,1)]:
        prefix=f'rice_preparation_{age}_{tool}'
        commands+=['kill @e[type=minecraft:item]',f'kill {crop}','summon minecraft:item_display 13.5 66 12.5 {Tags:["ff.rice_preparation"]}',
            f'scoreboard players set {crop} cnk.max_age 5',f'scoreboard players set {crop} cnk.age {age}',f'scoreboard players set $ff_straw_tool cnk.dummy {tool}',
            f'execute as {crop} at @s run loot spawn ~ ~ ~ loot cnk:drops/crop/rice/break']
        for item,wanted in [('cnk:rice',age==5 and tool==1),(NS+':rice_panicle',age==5 and tool==0)]:
            label=prefix+'_'+item.split(':')[1];checks.append(label)
            condition=f'entity @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:item_model":"{item}"}}}}}}]'
            commands.append(f'execute {"unless" if wanted else "if"} {condition} run say FF_TEST_FAIL {label}')
        label=prefix+'_seed_pool';checks.append(label)
        commands.append(f'execute unless entity @e[type=minecraft:item,nbt={{Item:{{components:{{"minecraft:item_model":"cnk:rice_seeds"}}}}}}] run say FF_TEST_FAIL {label}')
    commands+=['scoreboard players set $ff_straw_tool cnk.dummy 0',f'kill {crop}','kill @e[type=minecraft:item]']
    return checks,commands
