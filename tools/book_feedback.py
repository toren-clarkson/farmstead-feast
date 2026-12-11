"""Enable CNK's dialog feedback guard and restore the prior gamerule afterward."""

import hashlib

from catalog import CNK, NS, ROOT, read_json


def feedback(addon):
    (addon.dp/'data/cnk/function/cookbook/database/get/main.mcfunction').unlink(missing_ok=True)
    addon.function('cookbook/database/set', [
        '$function cnk:cookbook/database/set/main {flag:"$(flag)"}',
        'scoreboard players set $set_success cnk.dummy 0',
        f'function {NS}:cookbook/database/confirm with storage cnk:temp database'])
    addon.function('cookbook/database/confirm', '$execute if data storage cnk:cookbook database.$(key){"$(flag)":true} run scoreboard players set $set_success cnk.dummy 1')
    addon.bridge('cookbook/database/get/macro.mcfunction','')
    path=addon.dp/'data/cnk/function/cookbook/database/get/macro.mcfunction'
    aliases=[]
    for name in read_json(ROOT/'config/vanilla-block-labels.json')['block_items']:
        aliases.append(f'$execute if data storage cnk:cookbook database.$(key){{"item.minecraft.{name}":true}} run data modify storage cnk:cookbook database.$(key)."block.minecraft.{name}" set value true')
    path.write_text('$execute unless data storage cnk:cookbook database.$(key) run data modify storage cnk:cookbook database.$(key) set value {}\n'+'\n'.join(aliases)+'\n'+path.read_text(),encoding='utf-8')
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/BookInteractions.java','kind':'native_book_interaction_bridge','source':'Original CNK cookbook/check and per-book dialog/discovery functions.','detail':'Route native right-clicks to the existing renderer, including repeat opens. No new book text, layout or textures.'})
    # Keep the public DCF entry points used by every original cookbook page.
    for relative, target in [('open', 'open'), ('check_open/tick', 'check'), ('toggle', 'toggle')]:
        source = CNK / f'cnk/data/dcf/function/{relative}.mcfunction'
        destination = addon.dp / f'data/dcf/function/{relative}.mcfunction'
        destination.parent.mkdir(parents=True, exist_ok=True)
        command = (f'$function {NS}:cookbook/feedback/toggle {{enabled:$(enabled)}}'
                   if target == 'toggle' else f'function {NS}:cookbook/feedback/{target}')
        destination.write_text(command + '\n', encoding='utf-8')
        addon.bridges.append({'path': f'data/dcf/function/{relative}.mcfunction',
                              'base_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                              'replacement': f'{NS}:cookbook/feedback/{target}'})
    addon.function('cookbook/feedback/open', [
        f'execute unless data storage {NS}:feedback active run function {NS}:cookbook/feedback/save',
        'gamerule send_command_feedback false',
        'execute if entity @s[tag=dcf.open] run return 1',
        'tag @s add dcf.ready',
        'execute store result score @s dcf.timer run schedule function dcf:player_setup/main 20t',
    ])
    addon.function('cookbook/feedback/save', [
        f'execute store result storage {NS}:feedback previous_rule byte 1 run gamerule send_command_feedback',
        f'data modify storage {NS}:feedback active set value true',
    ])
    addon.function('cookbook/feedback/restore', [
        f'execute unless data storage {NS}:feedback active run return fail',
        f'execute if data storage {NS}:feedback {{previous_rule:1b}} run gamerule send_command_feedback true',
        f'execute if data storage {NS}:feedback {{previous_rule:0b}} run gamerule send_command_feedback false',
        f'data remove storage {NS}:feedback active',
    ])
    addon.function('cookbook/feedback/check', [
        'execute as @a[tag=dcf.open] run function dcf:check_open/main',
        f'execute unless entity @a[tag=dcf.open] unless entity @a[tag=dcf.ready] run function {NS}:cookbook/feedback/restore',
    ])
    addon.function('cookbook/feedback/toggle', [
        '$data modify storage dcf:settings enabled set value $(enabled)b',
        # The extension always guards cookbook triggers, including when the optional
        # upstream setting is switched off in the original administration panel.
        'data modify storage dcf:settings enabled set value true',
    ])
    addon.function('load', [
        'data modify storage dcf:settings enabled set value true',
        f'function {NS}:cookbook/feedback/check',
    ])
    addon.tag('minecraft', 'function', 'load', [f'{NS}:load'])
    addon.bridge('cookbook/buttons/close.mcfunction', 'tag @s remove dcf.open\ntag @s remove dcf.ready\n')
