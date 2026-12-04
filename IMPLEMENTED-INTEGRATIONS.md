# Implemented integrations

Current checkpoint: **0.50.0-dev**, Minecraft Java/Paper 26.3. Applicable core systems and recipes are implemented with the explicit CNK/platform adaptations below; this is not exact client-mod parity.

| Integration | Current behavior |
| --- | --- |
| Crops | Onion plus separate cabbage and cabbage seeds; eight growth stages, scythe replanting, bonemeal and cleanup through CNK patterns. |
| World generation | No added playable dimension. Wild patches use original filters, rarity and attempt geometry through bounded Paper population. Native validation status and its hashes are in reports/world-generation.json; village structures, weighted house-pool additions and ordered canonical crop processors are included. |
| Structure loot | All 17 FD bonus tables extend existing vanilla chest loot. Native pools remain intact; equipment and plantable seed loot use canonical CNK items. |
| Crop Fortune | Preserve FD's one-plus-binomial bonus, using Fortune + 3 trials at probability 0.5714286. Mature onions gain onions; mature cabbages keep one head and gain seeds. Main/offhand scythe priority follows CNK. Tool-less cleanup resets to Fortune zero; immature drops remain unchanged. |
| Cabbage and lettuce | Separate items and crops. Both may fill a leafy-green ingredient group; cabbage cuts into its own leaves. Cabbage rolls remain separate from lettuce wraps. |
| Food definitions | 399 original FD food definitions, with complete applicable source preparation routes and consumer effects. Canonical CNK dishes retain their explicit integrations. |
| Cooking pot | 16 source recipes, real ingredient capacity, alternatives, original yields and cooking durations. |
| Serving containers | Place a bowl/bottle in the pot, or drop it onto a full pot. This keeps all five food slots available. Consume one serving container per output and return ingredient containers. |
| Cutting | 14 new cutting routes; base cuts keep their primary output and gain applicable FD secondary drops. |
| Material processing | 84 source routes on the same CNK Cutting Board. Knives process dyes/melon, axes strip wood, shovels process clay/gravel, hoes dismantle container vehicles, pickaxes reclaim minerals and shears salvage leather. Tool requirements and yields are preserved. Rare drops gain the source default +10 percentage points per Fortune level, with independent rolls per unit. |
| Salvaging | 33 complete source recipes. All four leather-armor alternatives are accepted. All eleven furniture families include their implemented FD cabinets and every original alternative; no ingredient group is narrowed. |
| Cabinets | All eleven FD wood types, original open/closed textures and native 27-slot barrel storage. Source horizontal placement, custom names, mining, contents scattering, persistence, hoppers and comparators. Nine woods burn for 300 ticks; crimson/warped do not. Display shell scale 1.002 covers the backing barrel; native barrel particles, wood-specific block sounds and subtitles are cosmetic adaptations. |
| Tree bark | Original FD item, name and texture; source cutting/crafting routes, 200 ticks of native furnace fuel and 30% composting chance. |
| Straw | Original FD item, name and texture; 100 ticks of fuel and 30% composting. Canonical knives/scythes yield it from grass (20%), mature wheat and mature CNK rice (one each). Native bulk wheat harvesting/replanting uses the same bonus pool. The original native loot pools remain intact. |
| Assembly | 36 FD recipes through the existing Mixing Bowl, including source quantities, cooked states, yields and remainders. The bowl accepts nine reserved units and supports empty-hand stirring and recipe repeat. |
| Quantities | Repeated identical ingredient groups share an existing book icon with xN on hover. Valid alternatives retain their quantities and individual discovery flags. |
| Ham | Player knife kills yield raw ham, or smoked ham for burning victims. Pigs use 50% + 10% per Looting level; hoglins always drop it. Drops appear at the killer without replacing other packs' mob loot tables. |
| Advancements | Separate Farmstead Feast tab with 22 source milestones. Hidden book flags/toasts have separate invisible roots; book reset/unlock includes them. |
| Branding | Extension items and the enhanced Pan show FARMSTEAD FEAST in the existing tooltip style. Migration keeps item identity, names and additional lore. |
| Station art | Generated Pan and crafting-table drawings replace the enlarged item/block sprites. Transparent 64Ã—64 textures use the original book palette and fit within the original station area. |
| Pan / skillet | One CNK Pan, original FD crafting pattern and brick discovery. 45 FD/vanilla campfire recipes cook in it, with source heat and Fire Aspect duration rules. |
| Stove skillet | All 16 skillet routes also use CNK stove hopper inputs, source skillet durations, canonical outputs and original stove finish behavior. Pot, panless stove and oven variants are excluded. No duplicate stove or skillet is added. |
| Recycling and milk recovery | Blast canonical iron/golden knives into one nugget in 100 ticks for 0.1 XP. Four milk bottles plus one bucket return one milk bucket and all four glass bottles. Axe-strip bamboo blocks on the Cutting Board for a stripped bamboo block and Straw. Native recipe-book routes add no cookbook pages. |
| Knife crafting | Four FD vertical crafting patterns produce existing CNK knives. Flint Knife maps to Stone Knife; its CNK name, 235 durability and cobblestone repair remain unchanged. Source ingredient unlock conditions are retained. |
| Netherite Knife smithing | Upgrade the canonical Diamond Knife with a Netherite Upgrade template and Netherite Ingot in a real smithing table. Preview/output immediately use CNK Netherite Knife stats, 3660 durability, model and repair material. Preserve absolute damage, enchantments, custom names/lore, repair cost and unrelated custom data; replace the obsolete diamond tier flag. Reuse the original native/CNK route, with no duplicate recipe or tool. |
| Villager trading | Native pools gain novice onion purchases (26 for one emerald) and apprentice cabbage purchases (16 for one emerald), with source uses/XP/discounts. Wandering traders may sell one cabbage seed, tomato seed, rice or onion for one emerald: source one use, 12 XP. Preserve canonical CNK tomato/rice novice offers at 12 crops per emerald; no duplicate purchases. Old farmer crop costs are normalized on open without changing prices, uses, demand, discounts, XP or results. Crop identity uses native carrier/model/item-name requirements so food/compost changes and custom player names do not invalidate trades. Existing saved offers retain their stock; new pool entries are selected natively for new/unlocked offers. |
| Animal foods | FD tag memberships use canonical ingredients: raw fish fillets for cats; cabbage/tomato seeds and rice for chickens/parrots; whole cabbage and tomatoes for pigs; whole cabbage for rabbits. Native interactions retain breeding, growth, tame/heal chances, ownership, cooldowns, sounds, event cancellation and creative rules. Existing temptation goals gain a canonical-item predicate while retaining vanilla foods and species behavior; parrots retain their native lack of a temptation goal. Canonical hand items/counts are restored after the accepted-food bridge. Internal goal hooks require revalidation when changing the tested 26.3 version. |
| Tatami | Full blocks, full/half mats and reclaiming recipes are implemented with original models. Preserve source facing/pairing, sneak-separated placement, partner cleanup, persistence and 400-tick block fuel. Native wool/carpet collision, particles/fire influence and display shells remain documented adaptations. |
| Shared-dish alternatives | Eight FD pot recipes produce the existing CNK dish: cider, stew, stock, egg fried rice, hot chocolate, mushroom risotto, ratatouille and vegetable soup. Preserve source ingredient counts, valid alternatives and cooking time. Charge a serving bowl/bottle and return it only on servings that paid for it. Existing CNK preparations remain unchanged. CNK cider fermentation and hot-chocolate consumption remain canonical. |
| Native cooking / crafting | Honey cookies, sweet berry cookies, Nether Salad and egg-based dough have original native crafting routes alongside the CNK bowl method. Fried eggs cook in actual furnaces (200 ticks), smokers (100) and campfires (600), with source 0.35 XP and original recipe-unlock conditions. Reuse the real CNK egg and its native recipe IDs; remove the earlier FF duplicate and migrate old copies. Adjust serialized smoker time for the target speed multiplier. Native crafting-table/furnace/smoker recipes stay usable but their redundant cookbook pages are omitted. Native recipes never match the shared custom-item carrier broadly. |
| Held Pan | Hold food in the other hand and use the Pan near heat. Reserve one input; cancellation queues that exact stack for its owner, including reconnect recovery. Sneak-use places the Pan. Native tests cover progress, flipping and recovery; selected rendered/sound-subtitle observations are recorded separately. |
| The Craft of Cooking | Original book retained. Seed, recipe and Pan pages reuse original glyphs/artwork. Straw and native recipe-book station pages are omitted; every page is swept for a fresh dialog. Camp Oven and large feast diagrams show a single bottom result and remain within page margins. Known alternatives display without falsely discovering a different plant. |
| Feedback | Cookbook triggers use the existing DCF lifecycle with saved-rule restoration. Movement closes the guard after an escaped dialog; Done clears its open tags. |
| Feasts and pies | Six whole feasts and four pies use original FD stage models, source serving order/containers, knife slices, hungry-player pie eating, leftovers, partial drops, source analog comparator values and persisted state. Native head collision remains an adaptation; Gleaming Salad has particles/display brightness but no world-light emission. |
| Crop crates | Six distinct crates pack nine carrots, potatoes, beetroot, cabbage, tomatoes or onions and unpack into nine exact canonical crops. Original source models and names; full wood collision/mining/blast strength, persistent display identity, piston movement, protected break/placement and source explosion survival. No storage inventory. Native backing particles, nearby fire-spread influence and a 0.2% display shell remain adaptations; rendered checks are separate. |
| Rice Bags and Straw Bales | Nine canonical CNK rice or nine Straw pack into one placeable storage block and unpack losslessly. Original Rice Bag and vertical/horizontal Straw Bale assets. Native wool/hay collision and mining; Straw Bale axes, 80% fall-damage reduction, hay fire behavior and 1000-tick furnace fuel. Original crate keys remain compatible. Backing particles, Rice Bag neighboring fire influence and the display shell remain adaptations; rendered checks are separate. |
| Composting | 86 canonical item types, including wild plants and colonies, use source chances through native providers. Preserve the guaranteed first layer, hopper input, bone-meal output and older-stack refresh without losing names/counts/components. |
| Effects | Source Nourishment prevents exhaustion except during saturation healing, allows eating at full hunger and preserves a longer active duration. Milk and death clear it; offline time is paused. Original CNK feast/alcohol effects remain independent. FD status-effect HUD/icons are not yet reproduced. |

| Camp Oven | Distinct six-input station with meal/container/output, source cooking/remainders, source GUI pixels fitted to chest slots, raised handle/tray, native sided hopper transfers, comparator and per-recipe XP orbs. Portable servings persist, show a blue fill bar and native meal-count tooltip. Protection, named drops, recipe pages and native automation have explicit tests. Native waterlogged shape and selective unused-slot hover highlighting require a client mod. |
| Shared bug fixes | Modern offhand NBT reads; clear depleted Pan displays before serialization; retain original icon translations for all CNK books; hide only stems owned by custom crops through the companion. |
## Validation

- Paper companion: compiled; full Paper runtime: passed, 29017 checks. Compilation does not validate server/player interactions.
- Headless Minecraft assertions: passed; 2683 checks. Payload match: True.
- Source/asset/layout tests: passed; 186 checks. Data/asset payload match: True/True.
- Headless assertions do not validate rendered clients or real player inventory interactions.

## Remaining work

- Broad multiplayer and long-duration soak testing remain outside the isolated acceptance checks
- Exact client-mod parity and conditional third-party loader integrations remain platform/applicability exceptions; see adaptations
- Connected-client observations and their artifact hashes are recorded separately in reports/client-validation.json

## Trails & Tales Delight

24 new items and 24 preparations reuse the existing cooking, crop, farmer, serving and discovery systems. All 34 registered source items have an explicit implementation, merge or scope exclusion. See [TRAILS-AND-TALES.md](TRAILS-AND-TALES.md) and the `trails_tales` section of `reports/food-integrations.json` for source versus authored recipes and intentional omissions.

## Nethers Delight

18 new ingredients/foods and 12 source preparations reuse existing stations and discovery. Source hunting/bartering supplies all ingredients. All 33 registered items have an explicit implementation, merge or cooking-scope exclusion. Details: [NETHERS-DELIGHT.md](NETHERS-DELIGHT.md).

## More Delight

31 new foods reuse existing cooking stations and native recipes. All 36 source item registrations and 36 applicable source preparations are accounted for. See [MORE-DELIGHT.md](MORE-DELIGHT.md) for canonical knives, optional compatibility exclusions, ingredient acquisition and culinary tab assignments.

## Endâ€™s Delight

57 ingredients and dishes, 68 source preparations, five whole dishes and source hunting/succulent acquisition reuse existing cooking, discovery, feast and plant systems. Every source registration and recipe has a disposition. Scope and adaptations: [ENDS-DELIGHT.md](ENDS-DELIGHT.md).

## Barbeque’s Delight

24 foods and 24 preparations (23 source recipes and one authored burnt-food route) reuse native crafting, Mixing Bowl, Pan/stove and campfire systems. Optional seasonings are excluded as requested. Correct culinary tabs and the generated Culinary Extravaganza requirements cover the new results. Scope: [BARBEQUES-DELIGHT.md](BARBEQUES-DELIGHT.md).

## Vintage Delight

69 cooking items, four field crops, Gearo berries, two pizzas and 82 preparations use the shared stations, crop lifecycle and new timed Fermenting Jar. All 219 source recipes have dispositions; automatic Culinary Extravaganza requirements include the results. Scope: [VINTAGE-DELIGHT.md](VINTAGE-DELIGHT.md).

## Veggies Delight

87 items and 99 source recipes reuse cooking, native crafting/heating, cutting, seven crop lifecycles and seven served feasts. Source wild patches and mature dandelions retain biome filters and default rarity. Scope: [VEGGIES-DELIGHT.md](VEGGIES-DELIGHT.md).

## Dumplings Delight

33 new items and 24 recipes reuse cooking, cutting, native crafting and mixing, five crop lifecycles and a seven-serving Dumpling Medley. Source structure loot supplies the seeds. Scope: [DUMPLINGS-DELIGHT.md](DUMPLINGS-DELIGHT.md).
