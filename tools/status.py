"""Keep implementation and player-facing ledgers tied to the built payload."""

import json
import hashlib

from catalog import ROOT, inventory, read_json, write_json
from validation import pack_digest


def verified_features(paper,artifact,data_digest):
    if paper.get('status')!='passed' or not artifact.exists() or paper.get('plugin_sha256')!=hashlib.sha256(artifact.read_bytes()).hexdigest() or paper.get('data_pack_content_sha256')!=data_digest:return []
    return paper.get('validated_features',[])


def main():
    project = read_json(ROOT / 'project.json')
    food = read_json(ROOT / 'reports/food-integrations.json')
    from coverage import recipe_coverage
    coverage=recipe_coverage(food)
    runtime_path = ROOT / 'reports/crop-runtime-tests.json'
    unit_path = ROOT / 'reports/unit-tests.json'
    runtime = read_json(runtime_path) if runtime_path.exists() else {}
    unit = read_json(unit_path) if unit_path.exists() else {}
    plugin=read_json(ROOT/'reports/plugin-build.json') if (ROOT/'reports/plugin-build.json').exists() else {}
    paper=read_json(ROOT/'reports/paper-runtime-tests.json') if (ROOT/'reports/paper-runtime-tests.json').exists() else {}
    codec=read_json(ROOT/'reports/manifest-codec-tests.json') if (ROOT/'reports/manifest-codec-tests.json').exists() else {}
    digests = {kind: pack_digest(ROOT / f'dist/Farmstead-Feast-{project["version"]}-{name}.zip') for kind, name in [('data', 'Data-Pack'), ('resource', 'Resource-Pack')]}
    artifact=ROOT/f'dist/Farmstead-Feast-{project["version"]}-Paper-26.3.jar'
    features=verified_features(paper,artifact,digests['data'])
    from features import feature_coverage
    audit=feature_coverage(bool(features))
    core_complete=bool(features) and read_json(ROOT/'reports/recipe-coverage.json')['remaining_applicable_recipes']==0
    generation=read_json(ROOT/'reports/world-generation.json')
    generation['wild_patch_runtime']={'status':'native_validated' if 'farmstead_feast:wild_patch_generation' in features else 'pending_matching_native_validation',
        'features':sorted(generation['source_generation']['worldgen/placed_feature']) if 'farmstead_feast:wild_patch_generation' in features else [],
        'population':'Paper bounded population after native decoration, using original source filters and patch geometry; cross-version chunk RNG/order is an explicit adaptation.',
        'plugin_sha256':paper.get('plugin_sha256') if features else None,'data_pack_content_sha256':digests['data']}
    village_validated='farmstead_feast:village_structures_and_crops' in features
    generation['village_runtime']={'status':'native_validated' if village_validated else 'pending_matching_native_validation','plugin_sha256':paper.get('plugin_sha256') if village_validated else None,'data_pack_content_sha256':digests['data'],'checks':'Five native house pools and original compost-pile structures in four rotations; ordered crop rules; canonical crop setup; original compost stages. STARTUP loading installs rules before first world generation.'}
    for row in generation['village_pools']:row['status']='native_validated' if village_validated else 'pending_matching_native_validation'
    for row in generation['structures']:row['status']='native_validated' if village_validated else 'pending_matching_native_validation'
    generation['status']='Wild patches and original village compost structures/crop processors implemented; matching native validation is recorded separately for both systems.'
    write_json(ROOT/'reports/world-generation.json',generation)
    status = dict(name=project['name'], namespace=project['namespace'], version=project['version'],
                  status='applicable_core_implemented_with_adaptations' if core_complete else 'development_partial',
                  complete_applicable_core=core_complete,
                  complete_farmer_delight_port=False, full_runtime_validation=False,
                  source_totals=inventory()['totals'], food=food['summary'], recipe_coverage=coverage,
                  implemented=['Onion and distinct cabbage crop lifecycles, scythe replanting, bonemeal and cleanup',
                               'Source-exact Fortune binomial bonuses for onions and cabbage seeds with actual main/offhand tool selection',
                               'Seed acquisition and per-player discovery pages',
                               'Persistent dimension registry for added crop growth/cleanup and placed Pan ticking outside vanilla dimensions',
                               'Measured seed-page tab alignment and automatic command-feedback guard',
                               'Generic ingredient membership and discovery; per-player valid-alternative icons',
                               'Native 26.3 Shelf Mushroom accepted in Any Mushroom and the existing mushroom-as-vegetable categories, with source-specific mushroom requirements preserved',
                               'Capacity-aware pot recipes, source cooking durations and yields, containers and remainders',
                               'External serving container on a full pot preserves all five-food combinations',
                               'Knife cutting routes and existing CNK cuts with FD secondary drops',
                               'Tool-aware material cutting on the same board, including log stripping, dyes, clay and gravel',
                               'Source salvaging recipes with hoes, pickaxes and shears, including independent rare-output rolls',
                               'Eleven FD cabinet variants with original open/closed assets and native storage, hoppers, comparators, names and persistent contents',
                               'Six FD crop crates with source nine-to-one packing/unpacking, original cube assets, persistent placement, native mining and piston movement',
                               'Rice Bags and axis-aware Straw Bales with nine-unit packing/unpacking, native wool/hay behavior and source 1000-tick Straw Bale fuel',
                               'Source-exact composting chances for implemented canonical foods, crops, seeds and materials, with native composter/hopper behavior and old-inventory refresh',
                               'Canonical Netherite Knife smithing with native result-slot tier conversion, source ingredients, retained enchantments/damage/names and unrelated custom data',
                               'Full-block Tatami with source two-material crafting, original twelve facing/pairing variants, sneak-separated placement, persistent state and 400-tick fuel',
                               'FD onion/cabbage farmer purchases and four native wandering-trader offers, retaining canonical CNK tomato/rice trades and repairing stale crop-cost components',
                               'FD animal foods and native temptation for canonical seeds/crops/raw fish: chicken/parrot, pig, rabbit and cat interactions with retained native growth/breeding/taming/healing',
                               'Six source placement/cutting/planting milestones with the nineteen-crop checklist and successful player-only callbacks',
                               'Portable Camp Oven serving through native crafting, returning the original oven with one fewer stored meal and preserving metadata',
                               'Unthreshed Rice Panicles, knife threshing, six-facing Rice Bales and canonical rice processing with CNK seed/yield adaptation',
                               'Eight source wild plants, paired waterlogged wild rice, original shears/Fortune/rare loot, seven cutting routes, native wild-flower interactions and source world generation',
                               'Organic Compost stages and comparator output, Rich Soil/Farmland environmental growth, native moisture/trample/hoe behavior and mushroom colony conversion/harvesting',
                               'Source tree bark item with native 200-tick furnace fuel behavior',
                               'Straw from native grass/wheat loot and canonical CNK rice, including existing scythes and bulk replanting',
                               'Source food assembly in the expanded nine-unit Mixing Bowl with repeat support',
                               'Raw and smoked ham from player knife harvesting, with source Looting and fire rules',
                               'Source FD additions to ten existing structure chest tables, preserving native loot and canonical items',
                               'Generated cookbook station art, item branding and a separate advancement tab',
                               'Canonical CNK Pan crafting, placed skillet cooking and held-use implementation',
                               'All skillet cooking routes on CNK stoves with attached pans; excluded from pots and panless stoves',
                               'Four FD basic knife recipes with canonical CNK tool outputs and source unlock conditions',
                               'Eight FD shared-dish preparation alternatives, preserving canonical CNK outputs and charged-container returns',
                               'Four native food crafting routes and furnace/smoker/campfire fried eggs with original unlocks, timing and XP',
                               'FD Nourishment exhaustion protection and always-eat behavior; source durations, milk/death cleanup and original advancement',
                               'Milk Bottle single-effect cure, Hot Cocoa harmful-effect cure, Melon Juice healing and Apple Cider Absorption',
                               'Ten placeable whole feast/pie definitions with original stage assets, source serving/cutting/eating/leftover/drop rules and persisted state',
                               'Horse Feed source feeding targets/buffs and complete Hay Block/Rice Bale crafting alternatives',
                               'Source wild patches, five village house pools, original compost structures and ordered crop processors',
                               'Canvas rugs, full/half tatami mats, all source canvas signs and their native editing/copying behavior',
                               'Ropes, rope fences/gates, source climbing/spooling/reeling/bells and safety-net bounce/fall rules',
                               'Source tomato budding/fruiting/hanging lifecycles, rope recovery and rotten projectiles',
                               'Native board dispensers, true stack storage, selected tools and native hopper transfers; Camp Oven sided native hopper access',
                               'Source analog comparators for boards, Camp Ovens, feasts and pies with native compare/subtract/scheduling/protection',
                               'Canonical villager pickup/planting/harvesting/bonemeal through native work schedules and protection',
                               'Source pumpkin carving, vanilla/candle cake slicing, reduced knife knockback and Backstabbing acquisition/combat',
                               'Vanilla soup stacks and Rabbit Stew food buff; Rich Soil tree preservation',
                               'Camp Oven raised handle, portable meal preview/fill bar and per-recipe native XP orbs',
                               'All twenty-one visible FD advancements and all applicable core recipe routes'],
                  feature_audit={'report':'reports/feature-coverage.json','source_behavior_classes':audit['source_behavior_classes'],'matching_native_validation':bool(features)},
                  adaptations=audit['adaptations'],
                  pending=['Broad multiplayer and long-duration soak testing remain outside the isolated acceptance checks',
                           'Exact client-mod parity and conditional third-party loader integrations remain platform/applicability exceptions; see adaptations',
                           'Connected-client observations and their artifact hashes are recorded separately in reports/client-validation.json'],
                  automated_validation={'headless_runtime': runtime.get('status', 'not_run'),
                                        'runtime_checks': len(runtime.get('checks', [])),
                                        'manifest_component_codec':codec.get('status','not_run'),
                                        'headless_manifest_stacks':sum(s.startswith('manifest_stack_') for s in runtime.get('checks',[])),
                                        'paper_companion_build':plugin.get('status','not_run'),
                                        'paper_runtime':paper.get('status','not_run'),
                                        'paper_runtime_checks':paper.get('checks',0),
                                        'runtime_matches_current_data': runtime.get('data_pack_content_sha256') == digests['data'],
                                        'source_asset_layout_tests': unit.get('status', 'not_run'),
                                        'unit_checks': unit.get('checks', 0),
                                        'unit_matches_current_data': unit.get('data_pack_content_sha256') == digests['data'],
                                        'unit_matches_current_assets': unit.get('resource_pack_content_sha256') == digests['resource']},
                  content_sha256=digests)
    if food.get('trails_tales'):
        expansion=food['trails_tales']
        status['expansions']={'trails_tales':{'implementation':'cooking_scope_implemented',
            'registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),
            'recipes':len(expansion['recipes']),'scope_and_adaptations':'TRAILS-AND-TALES.md',
            'item_dispositions':expansion['items']}}
    if food.get('nethers_delight'):
        expansion=food['nethers_delight']
        status.setdefault('expansions',{})['nethers_delight']={'implementation':'cooking_scope_implemented','registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'NETHERS-DELIGHT.md','item_dispositions':expansion['items']}
    if food.get('moredelight'):
        expansion=food['moredelight']
        status.setdefault('expansions',{})['moredelight']={'implementation':'cooking_scope_implemented','registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'MORE-DELIGHT.md','item_dispositions':expansion['items']}
    if food.get('ends_delight'):
        expansion=food['ends_delight']
        status.setdefault('expansions',{})['ends_delight']={'implementation':'cooking_scope_implemented','registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'ENDS-DELIGHT.md','item_dispositions':expansion['items']}
    if food.get('vintage_delight'):
        expansion=food['vintage_delight']
        status.setdefault('expansions',{})['vintage_delight']={'implementation':'cooking_scope_implemented','registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'VINTAGE-DELIGHT.md','item_dispositions':expansion['items']}
    if food.get('veggies_delight'):
        expansion=food['veggies_delight']
        status.setdefault('expansions',{})['veggies_delight']={'implementation':'cooking_scope_implemented','registered_source_items':len(expansion['items']),'new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'VEGGIES-DELIGHT.md','item_dispositions':expansion['items']}
    if food.get('dumplings_delight'):
        expansion=food['dumplings_delight'];status.setdefault('expansions',{})['dumplings_delight']={'implementation':'cooking_scope_implemented','new_items':len(expansion['available']),'recipes':len(expansion['recipes']),'scope_and_adaptations':'DUMPLINGS-DELIGHT.md','item_dispositions':expansion['items']}
    write_json(ROOT / 'reports/implementation-status.json', status)
    lines = ['# Implemented integrations', '', f'Current checkpoint: **{project["version"]}**, Minecraft Java/Paper 26.3. Applicable core systems and recipes are implemented with the explicit CNK/platform adaptations below; this is not exact client-mod parity.', '',
             '| Integration | Current behavior |', '| --- | --- |',
             '| Crops | Onion plus separate cabbage and cabbage seeds; eight growth stages, scythe replanting, bonemeal and cleanup through CNK patterns. |',
             '| World generation | No added playable dimension. Wild patches use original filters, rarity and attempt geometry through bounded Paper population. Native validation status and its hashes are in reports/world-generation.json; village structures, weighted house-pool additions and ordered canonical crop processors are included. |',
             f'| Structure loot | All {food["summary"].get("structure_loot_tables",0)} FD bonus tables extend existing vanilla chest loot. Native pools remain intact; equipment and plantable seed loot use canonical CNK items. |',
             '| Crop Fortune | Preserve FD\'s one-plus-binomial bonus, using Fortune + 3 trials at probability 0.5714286. Mature onions gain onions; mature cabbages keep one head and gain seeds. Main/offhand scythe priority follows CNK. Tool-less cleanup resets to Fortune zero; immature drops remain unchanged. |',
             '| Cabbage and lettuce | Separate items and crops. Both may fill a leafy-green ingredient group; cabbage cuts into its own leaves. Cabbage rolls remain separate from lettuce wraps. |',
             f'| Food definitions | {food["summary"]["food_definitions"]} original FD food definitions, with complete applicable source preparation routes and consumer effects. Canonical CNK dishes retain their explicit integrations. |',
             f'| Cooking pot | {food["summary"]["new_pot_recipes"]} source recipes, real ingredient capacity, alternatives, original yields and cooking durations. |',
             '| Serving containers | Place a bowl/bottle in the pot, or drop it onto a full pot. This keeps all five food slots available. Consume one serving container per output and return ingredient containers. |',
             f'| Cutting | {food["summary"]["cutting_recipes"]} new cutting routes; base cuts keep their primary output and gain applicable FD secondary drops. |',
             f'| Material processing | {food["summary"].get("material_cutting_recipes",0)} source routes on the same CNK Cutting Board. Knives process dyes/melon, axes strip wood, shovels process clay/gravel, hoes dismantle container vehicles, pickaxes reclaim minerals and shears salvage leather. Tool requirements and yields are preserved. Rare drops gain the source default +10 percentage points per Fortune level, with independent rolls per unit. |',
             f'| Salvaging | {food["summary"].get("salvaging_recipes",0)} complete source recipes. All four leather-armor alternatives are accepted. All eleven furniture families include their implemented FD cabinets and every original alternative; no ingredient group is narrowed. |',
             '| Cabinets | All eleven FD wood types, original open/closed textures and native 27-slot barrel storage. Source horizontal placement, custom names, mining, contents scattering, persistence, hoppers and comparators. Nine woods burn for 300 ticks; crimson/warped do not. Display shell scale 1.002 covers the backing barrel; native barrel particles, wood-specific block sounds and subtitles are cosmetic adaptations. |',
             '| Tree bark | Original FD item, name and texture; source cutting/crafting routes, 200 ticks of native furnace fuel and 30% composting chance. |',
             '| Straw | Original FD item, name and texture; 100 ticks of fuel and 30% composting. Canonical knives/scythes yield it from grass (20%), mature wheat and mature CNK rice (one each). Native bulk wheat harvesting/replanting uses the same bonus pool. The original native loot pools remain intact. |',
             f'| Assembly | {food["summary"].get("assembly_recipes",0)} FD recipes through the existing Mixing Bowl, including source quantities, cooked states, yields and remainders. The bowl accepts nine reserved units and supports empty-hand stirring and recipe repeat. |',
             '| Quantities | Repeated identical ingredient groups share an existing book icon with xN on hover. Valid alternatives retain their quantities and individual discovery flags. |',
             '| Ham | Player knife kills yield raw ham, or smoked ham for burning victims. Pigs use 50% + 10% per Looting level; hoglins always drop it. Drops appear at the killer without replacing other packs\' mob loot tables. |',
             f'| Advancements | Separate Farmstead Feast tab with {food.get("advancements",{}).get("visible_nodes",0)} source milestones. Hidden book flags/toasts have separate invisible roots; book reset/unlock includes them. |',
             '| Branding | Extension items and the enhanced Pan show FARMSTEAD FEAST in the existing tooltip style. Migration keeps item identity, names and additional lore. |',
             '| Station art | Generated Pan and crafting-table drawings replace the enlarged item/block sprites. Transparent 64Ã—64 textures use the original book palette and fit within the original station area. |',
             f'| Pan / skillet | One CNK Pan, original FD crafting pattern and brick discovery. {len(food["pan"]["recipes"])} FD/vanilla campfire recipes cook in it, with source heat and Fire Aspect duration rules. |',
             '| Stove skillet | All 16 skillet routes also use CNK stove hopper inputs, source skillet durations, canonical outputs and original stove finish behavior. Pot, panless stove and oven variants are excluded. No duplicate stove or skillet is added. |',
             '| Recycling and milk recovery | Blast canonical iron/golden knives into one nugget in 100 ticks for 0.1 XP. Four milk bottles plus one bucket return one milk bucket and all four glass bottles. Axe-strip bamboo blocks on the Cutting Board for a stripped bamboo block and Straw. Native recipe-book routes add no cookbook pages. |',
             '| Knife crafting | Four FD vertical crafting patterns produce existing CNK knives. Flint Knife maps to Stone Knife; its CNK name, 235 durability and cobblestone repair remain unchanged. Source ingredient unlock conditions are retained. |',
             '| Netherite Knife smithing | Upgrade the canonical Diamond Knife with a Netherite Upgrade template and Netherite Ingot in a real smithing table. Preview/output immediately use CNK Netherite Knife stats, 3660 durability, model and repair material. Preserve absolute damage, enchantments, custom names/lore, repair cost and unrelated custom data; replace the obsolete diamond tier flag. Reuse the original native/CNK route, with no duplicate recipe or tool. |',
             '| Villager trading | Native pools gain novice onion purchases (26 for one emerald) and apprentice cabbage purchases (16 for one emerald), with source uses/XP/discounts. Wandering traders may sell one cabbage seed, tomato seed, rice or onion for one emerald: source one use, 12 XP. Preserve canonical CNK tomato/rice novice offers at 12 crops per emerald; no duplicate purchases. Old farmer crop costs are normalized on open without changing prices, uses, demand, discounts, XP or results. Crop identity uses native carrier/model/item-name requirements so food/compost changes and custom player names do not invalidate trades. Existing saved offers retain their stock; new pool entries are selected natively for new/unlocked offers. |',
             '| Animal foods | FD tag memberships use canonical ingredients: raw fish fillets for cats; cabbage/tomato seeds and rice for chickens/parrots; whole cabbage and tomatoes for pigs; whole cabbage for rabbits. Native interactions retain breeding, growth, tame/heal chances, ownership, cooldowns, sounds, event cancellation and creative rules. Existing temptation goals gain a canonical-item predicate while retaining vanilla foods and species behavior; parrots retain their native lack of a temptation goal. Canonical hand items/counts are restored after the accepted-food bridge. Internal goal hooks require revalidation when changing the tested 26.3 version. |',
             '| Tatami | Full blocks, full/half mats and reclaiming recipes are implemented with original models. Preserve source facing/pairing, sneak-separated placement, partner cleanup, persistence and 400-tick block fuel. Native wool/carpet collision, particles/fire influence and display shells remain documented adaptations. |',
             '| Shared-dish alternatives | Eight FD pot recipes produce the existing CNK dish: cider, stew, stock, egg fried rice, hot chocolate, mushroom risotto, ratatouille and vegetable soup. Preserve source ingredient counts, valid alternatives and cooking time. Charge a serving bowl/bottle and return it only on servings that paid for it. Existing CNK preparations remain unchanged. CNK cider fermentation and hot-chocolate consumption remain canonical. |',
             '| Native cooking / crafting | Honey cookies, sweet berry cookies, Nether Salad and egg-based dough have original native crafting routes alongside the CNK bowl method. Fried eggs cook in actual furnaces (200 ticks), smokers (100) and campfires (600), with source 0.35 XP and original recipe-unlock conditions. Reuse the real CNK egg and its native recipe IDs; remove the earlier FF duplicate and migrate old copies. Adjust serialized smoker time for the target speed multiplier. Native crafting-table/furnace/smoker recipes stay usable but their redundant cookbook pages are omitted. Native recipes never match the shared custom-item carrier broadly. |',
             '| Held Pan | Hold food in the other hand and use the Pan near heat. Reserve one input; cancellation queues that exact stack for its owner, including reconnect recovery. Sneak-use places the Pan. Native tests cover progress, flipping and recovery; selected rendered/sound-subtitle observations are recorded separately. |',
             '| The Craft of Cooking | Original book retained. Seed, recipe and Pan pages reuse original glyphs/artwork. Straw and native recipe-book station pages are omitted; every page is swept for a fresh dialog. Camp Oven and large feast diagrams show a single bottom result and remain within page margins. Known alternatives display without falsely discovering a different plant. |',
             '| Feedback | Cookbook triggers use the existing DCF lifecycle with saved-rule restoration. Movement closes the guard after an escaped dialog; Done clears its open tags. |',
             '| Feasts and pies | Six whole feasts and four pies use original FD stage models, source serving order/containers, knife slices, hungry-player pie eating, leftovers, partial drops, source analog comparator values and persisted state. Native head collision remains an adaptation; Gleaming Salad has particles/display brightness but no world-light emission. |',
             '| Crop crates | Six distinct crates pack nine carrots, potatoes, beetroot, cabbage, tomatoes or onions and unpack into nine exact canonical crops. Original source models and names; full wood collision/mining/blast strength, persistent display identity, piston movement, protected break/placement and source explosion survival. No storage inventory. Native backing particles, nearby fire-spread influence and a 0.2% display shell remain adaptations; rendered checks are separate. |',
             '| Rice Bags and Straw Bales | Nine canonical CNK rice or nine Straw pack into one placeable storage block and unpack losslessly. Original Rice Bag and vertical/horizontal Straw Bale assets. Native wool/hay collision and mining; Straw Bale axes, 80% fall-damage reduction, hay fire behavior and 1000-tick furnace fuel. Original crate keys remain compatible. Backing particles, Rice Bag neighboring fire influence and the display shell remain adaptations; rendered checks are separate. |',
             f'| Composting | {len(food.get("composting",{}).get("implemented",{}))} canonical item types, including wild plants and colonies, use source chances through native providers. Preserve the guaranteed first layer, hopper input, bone-meal output and older-stack refresh without losing names/counts/components. |',
             '| Effects | Source Nourishment prevents exhaustion except during saturation healing, allows eating at full hunger and preserves a longer active duration. Milk and death clear it; offline time is paused. Original CNK feast/alcohol effects remain independent. FD status-effect HUD/icons are not yet reproduced. |', '',
             '| Camp Oven | Distinct six-input station with meal/container/output, source cooking/remainders, source GUI pixels fitted to chest slots, raised handle/tray, native sided hopper transfers, comparator and per-recipe XP orbs. Portable servings persist, show a blue fill bar and native meal-count tooltip. Protection, named drops, recipe pages and native automation have explicit tests. Native waterlogged shape and selective unused-slot hover highlighting require a client mod. |',
             '| Shared bug fixes | Modern offhand NBT reads; clear depleted Pan displays before serialization; retain original icon translations for all CNK books; hide only stems owned by custom crops through the companion. |',
             '## Validation', '',
             f'- Paper companion: {plugin.get("status","not_run")}; full Paper runtime: {paper.get("status","not_run")}, {paper.get("checks",0)} checks. Compilation does not validate server/player interactions.',
             f'- Headless Minecraft assertions: {status["automated_validation"]["headless_runtime"]}; {status["automated_validation"]["runtime_checks"]} checks. Payload match: {status["automated_validation"]["runtime_matches_current_data"]}.',
             f'- Source/asset/layout tests: {status["automated_validation"]["source_asset_layout_tests"]}; {status["automated_validation"]["unit_checks"]} checks. Data/asset payload match: {status["automated_validation"]["unit_matches_current_data"]}/{status["automated_validation"]["unit_matches_current_assets"]}.',
             '- Headless assertions do not validate rendered clients or real player inventory interactions.', '',
             '## Remaining work', ''] + ['- ' + item for item in status['pending']]
    if food.get('trails_tales'):
        expansion=food['trails_tales']
        lines += ['', '## Trails & Tales Delight', '',
            f'{len(expansion["available"])} new items and {len(expansion["recipes"])} preparations reuse the existing cooking, crop, farmer, serving and discovery systems. All {len(expansion["items"])} registered source items have an explicit implementation, merge or scope exclusion. See [TRAILS-AND-TALES.md](TRAILS-AND-TALES.md) and the `trails_tales` section of `reports/food-integrations.json` for source versus authored recipes and intentional omissions.']
    if food.get('nethers_delight'):
        expansion=food['nethers_delight']
        lines += ['', '## Nethers Delight', '', f'{len(expansion["available"])} new ingredients/foods and {len(expansion["recipes"])} source preparations reuse existing stations and discovery. Source hunting/bartering supplies all ingredients. All {len(expansion["items"])} registered items have an explicit implementation, merge or cooking-scope exclusion. Details: [NETHERS-DELIGHT.md](NETHERS-DELIGHT.md).']
    if food.get('moredelight'):
        expansion=food['moredelight']
        lines += ['', '## More Delight', '', f'{len(expansion["available"])} new foods reuse existing cooking stations and native recipes. All {len(expansion["items"])} source item registrations and {len(expansion["recipes"])} applicable source preparations are accounted for. See [MORE-DELIGHT.md](MORE-DELIGHT.md) for canonical knives, optional compatibility exclusions, ingredient acquisition and culinary tab assignments.']
    if food.get('ends_delight'):
        expansion=food['ends_delight']
        lines += ['', '## Endâ€™s Delight', '', f'{len(expansion["available"])} ingredients and dishes, {len(expansion["recipes"])} source preparations, five whole dishes and source hunting/succulent acquisition reuse existing cooking, discovery, feast and plant systems. Every source registration and recipe has a disposition. Scope and adaptations: [ENDS-DELIGHT.md](ENDS-DELIGHT.md).']
    if food.get('barbeques_delight'):
        expansion=food['barbeques_delight']
        lines += ['', '## Barbeque’s Delight', '', f'{len(expansion["available"])} foods and {len(expansion["recipes"])} preparations (23 source recipes and one authored burnt-food route) reuse native crafting, Mixing Bowl, Pan/stove and campfire systems. Optional seasonings are excluded as requested. Correct culinary tabs and the generated Culinary Extravaganza requirements cover the new results. Scope: [BARBEQUES-DELIGHT.md](BARBEQUES-DELIGHT.md).']
    if food.get('vintage_delight'):
        expansion=food['vintage_delight']
        lines += ['', '## Vintage Delight', '', f'{len(expansion["available"])} cooking items, four field crops, Gearo berries, two pizzas and {len(expansion["recipes"])} preparations use the shared stations, crop lifecycle and new timed Fermenting Jar. All 219 source recipes have dispositions; automatic Culinary Extravaganza requirements include the results. Scope: [VINTAGE-DELIGHT.md](VINTAGE-DELIGHT.md).']
    if food.get('veggies_delight'):
        expansion=food['veggies_delight']
        lines += ['', '## Veggies Delight', '', f'{len(expansion["available"])} items and {len(expansion["recipes"])} source recipes reuse cooking, native crafting/heating, cutting, seven crop lifecycles and seven served feasts. Source wild patches and mature dandelions retain biome filters and default rarity. Scope: [VEGGIES-DELIGHT.md](VEGGIES-DELIGHT.md).']
    if food.get('dumplings_delight'):
        expansion=food['dumplings_delight'];lines += ['', '## Dumplings Delight', '', f'{len(expansion["available"])} new items and {len(expansion["recipes"])} recipes reuse cooking, cutting, native crafting and mixing, five crop lifecycles and a seven-serving Dumpling Medley. Source structure loot supplies the seeds. Scope: [DUMPLINGS-DELIGHT.md](DUMPLINGS-DELIGHT.md).']
    (ROOT / 'IMPLEMENTED-INTEGRATIONS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    changes = read_json(ROOT / 'reports/player-facing-changes.json')
    lines = ['# Player-facing changes', '', 'The user requested generated station art, FARMSTEAD FEAST item branding and a separate Farmstead Feast advancement tab. These exceptions appear below. Other item names and milestone wording reuse upstream translations; ingredient/result icons reuse upstream pixels.', '',
             'The station drawings use image generation referenced to the original CNK pot, board and bowl illustrations. Import creates transparent 64Ã—64 nearest-neighbor pixels in the original palette. Seed tabs retain their original advances. Repeated ingredients add derived xN hover quantities.', '']
    for row in changes:
        lines += ['- `' + row['path'] + ('` â€” `' + row['key'] if row.get('key') else '') + '`',
                  '  - Source: ' + row['source'], '  - Change: ' + row['detail']]
    lines += ['', 'Original FD block textures, Pan model geometry, sounds, item names and warning translations are reused. Only resource identifiers change to the addon namespace. Vanilla icon provenance is pinned in `config/vanilla-icons.json`; recipe provenance is in `config/vanilla-campfire-recipes.json`.', '']
    (ROOT / 'PLAYER-FACING-CHANGES.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps(status['automated_validation']))


if __name__ == '__main__':
    main()
