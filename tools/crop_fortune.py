"""Preserve FD's native binomial crop bonus through CNK harvest callbacks."""

from catalog import FD, NS, read_json


def crop_fortune(addon):
    parameters = {}
    for crop, block in [('onion', 'onions'), ('cabbage', 'cabbages')]:
        source = read_json(FD / f'src/generated/resources/data/farmersdelight/loot_table/blocks/{block}.json')
        bonus = source['pools'][1]['entries'][0]['functions'][0]
        if bonus['formula'] != 'minecraft:binomial_with_bonus_count':
            raise ValueError('FD crop bonus formula changed: ' + crop)
        parameters[crop] = bonus['parameters']
    extras = {row['extra'] for row in parameters.values()}
    if len(extras) != 1:
        raise ValueError('Crop-specific trial offsets need separate dispatch')
    extra = extras.pop()
    for crop, params in parameters.items():
        path = addon.dp / f'data/{NS}/loot_table/crops/{crop}.json'
        table = read_json(path)
        count = table['pools'][1]['entries'][0]['modifier'][0]['count']
        count['n'] = {'type': 'minecraft:score', 'target': {'type': 'minecraft:fixed', 'name': '$ff_crop_trials'},
                      'score': 'cnk.dummy', 'fallback': extra}
        count['p'] = params['probability']
        addon.json(f'data/{NS}/loot_table/crops/{crop}.json', table)
        path = addon.dp / f'data/{NS}/function/crops/{crop}/break.mcfunction'
        source = path.read_text(encoding='utf-8')
        original = f'loot spawn ~ ~0.5 ~ loot {NS}:crops/{crop}'
        if original not in source:
            raise ValueError('Crop harvest callback changed: ' + crop)
        path.write_text(source.replace(original, '\n'.join([
            f'function {NS}:crops/fortune/prepare', original,
            f'scoreboard players set $ff_crop_trials cnk.dummy {extra}'])), encoding='utf-8')
    addon.function('crops/fortune/load', [f'scoreboard players set $ff_crop_trials cnk.dummy {extra}',
        'scoreboard players set $ff_villager_harvest cnk.dummy 0',
        'scoreboard players set $ff_villager_plant cnk.dummy 0',
        'scoreboard players set $ff_villager_fertilize cnk.dummy 0',
        'scoreboard players set $ff_crop_fortune cnk.dummy 0'])
    addon.tag('minecraft', 'function', 'load', [f'{NS}:crops/fortune/load'])
    addon.function('crops/fortune/prepare', [
        f'scoreboard players set $ff_crop_trials cnk.dummy {extra}',
        'scoreboard players set $ff_crop_fortune cnk.dummy 0',
        'execute if score $ff_villager_harvest cnk.dummy matches 1 run return 1',
        f'execute as @p[tag=cnk.scythe_use,distance=..20] run return run function {NS}:crops/fortune/from_scythe',
        f'execute as @p[tag=cnk.interact_crop,distance=..20] run return run function {NS}:crops/fortune/from_interaction',
        f'execute as @p[tag=cnk.hit_crop,distance=..20] run return run function {NS}:crops/fortune/from_main'])
    for hand in ['mainhand', 'offhand']:
        addon.json(f'data/{NS}/loot_table/technical/get_slot/{hand}.json', {'pools':[{'rolls':1,'entries':[{'type':'minecraft:slots','slot_source':{'type':'minecraft:slot_range','slots':'weapon.'+hand,'source':'this'}}]}]})
        addon.function('crops/fortune/from_' + ('main' if hand == 'mainhand' else 'offhand'), [
            'scoreboard players set $ff_crop_fortune cnk.dummy 0',
            f'scoreboard players set $ff_crop_trials cnk.dummy {extra}',
            f'execute unless items entity @s weapon.{hand} * run return 0',
            f'function cnk:loot_table/to_data {{loot_table:"{NS}:technical/get_slot/{hand}"}}',
            f'function {NS}:crops/fortune/read'])
    select = [
        f'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{cnk:{{scythe:true}}}}] run return run function {NS}:crops/fortune/from_main',
        f'execute if items entity @s weapon.offhand *[minecraft:custom_data~{{cnk:{{scythe:true}}}}] run return run function {NS}:crops/fortune/from_offhand',
        f'function {NS}:crops/fortune/from_main']
    addon.function('crops/fortune/from_scythe', select)
    addon.function('crops/fortune/from_interaction', select)
    addon.function('crops/fortune/read', [
        'scoreboard players set $ff_crop_fortune cnk.dummy 0',
        'execute store result score $ff_crop_fortune cnk.dummy run data get storage cnk:temp loot_table.output.components."minecraft:enchantments"."minecraft:fortune"',
        'execute if score $ff_crop_fortune cnk.dummy matches ..-1 run scoreboard players set $ff_crop_fortune cnk.dummy 0',
        'scoreboard players operation $ff_crop_trials cnk.dummy = $ff_crop_fortune cnk.dummy',
        f'scoreboard players add $ff_crop_trials cnk.dummy {extra}'])
    return {'crops': parameters, 'formula': 'Keep the native binomial count: one bonus item plus Binomial(Fortune + extra, probability), in addition to the original first pool.',
        'actor': 'Use CNK active harvester tags; main hand for breaking, the actual main/offhand scythe for bulk/right-click harvesting. No active harvester gives Fortune zero.',
        'integration': 'Keep original crop identities, mature predicates, seed/head distinction, scythe replanting, bonemeal and cleanup. Reset trial state before and after each harvest.'}


def farmer_bridges(addon):
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/CampOvens.java','kind':'source_cooking_experience',
        'source':'FD CookingPotBlockEntity.usedRecipeTracker, splitAndSpawnExperience, awardUsedRecipes and CookingPotBlock.onRemove.',
        'detail':'Persist completed cooking counts per source recipe; round each recipe fractional XP independently on collection or breaking. Spawn native experience orbs for pickup, Mending and XP events. Preserve accumulated experience from older saved ovens; claiming clears it once. No new assets or wording.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/KnifeInteractions.java','kind':'source_knife_actions',
        'source':'FD KnifeItem.useOn, KnifeEvents.onCakeInteraction/onKnifeKnockback and drops_cake_slice tag; native Paper pumpkin shearing protection and cake states.',
        'detail':'Canonical knives carve pumpkins with source facing, four seeds and one durability; preserve Paper shearing protection. Slice all seven vanilla cake portions and all seventeen candle cakes, returning their candle and canonical Cake Slice without knife wear. Keep source sound, item-use stats, both hands and native adventure/protection checks. Source knockback strength minus0.1 applies before resistance, preserving native airborne/grounded velocity and other listeners. Original canonical CNK tool stats remain unchanged; no new assets or wording.'})
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Soils.java','kind':'source_rich_soil_tree_preservation',
        'source':'FD KeepRichSoilTreeMixin and KeepRichSoilGiantTreeMixin.',
        'detail':'Remove only owned Rich Soil dirt/podzol substitutions from native StructureGrowEvent changes; retain ordinary tree growth, event cancellation and all other ground changes. Persistent original soil/name survives ordinary and giant-tree ground preparation. No new assets or wording.'})
    for namespace,relative in [(NS,'crops/onion/place.mcfunction'),(NS,'crops/cabbage/place.mcfunction'),('cnk','seeds/tomato/place.mcfunction'),(NS,'trails_tales/seeds/place.mcfunction')]:
        path=addon.dp/f'data/{namespace}/function/{relative}'
        content=path.read_text(encoding='utf-8')
        sound='playsound minecraft:item.crop.plant'
        if sound not in content:raise ValueError('Canonical planting sound changed: '+str(path))
        path.write_text(content.replace(sound,'execute unless score $ff_villager_plant cnk.dummy matches 1 run '+sound),encoding='utf-8')
    for relative in ['soil/boost_crop','tomato/bonemeal','trails_tales/tomato/bonemeal']:
        path=addon.dp/f'data/{NS}/function/{relative}.mcfunction'
        content=path.read_text(encoding='utf-8');particles='function cnk:bone_meal_crop/particle/main'
        if particles not in content:raise ValueError('Canonical crop particles changed: '+str(path))
        path.write_text(content.replace(particles,'execute unless score $ff_villager_fertilize cnk.dummy matches 1 run '+particles),encoding='utf-8')
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Farmers.java','kind':'canonical_farmer_work',
        'source':'FD villager_plantable_seeds tag and VillagersTargetRichSoilMixin; pinned NeoForge21.1.219 HarvestFarmland patch; target native HarvestFarmland/UseBonemeal weighted behavior and CNK canonical crop callbacks.',
        'detail':'Extend actual native work controls for cabbage seeds, tomato seeds and onions. Keep native schedule/navigation, task weights, timings, pickup, protection and existing villager-food components. During a synchronous native work check only, adapt matching seed stacks and owned crop sensors; restore original counts/components/backing in finally. Accepted planting/harvest/bonemeal use canonical crop callbacks and source FD crop growth/yields. Check actual carrier protection too; automated harvest cannot borrow a nearby player Fortune level. Native planting sounds and bonemeal particles replace duplicate callback feedback. No global shared-carrier seed tag, added item, artwork or wording.'})
