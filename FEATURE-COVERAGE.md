# Farmer's Delight feature coverage

Recipes alone do not establish feature coverage. All 101 source behavior classes are mapped below. Canonical integrations and platform differences are explicit.

| System | Status | Behavior |
| --- | --- | --- |
| crops | native_validated_with_documented_adaptations | Canonical crop lifecycle, source yields/Fortune, placement, bonemeal, scythes and replanting. |
| tomatoes | native_validated_with_documented_adaptations | Source base/budding/fruiting stages, rope climbing/restoration, maximum height, harvesting and rotten-tomato projectile. |
| wild_plants | native_validated_with_documented_adaptations | Original wild patches, ground/biome/rarity rules, paired waterlogged rice, source drops, native flowers/stew/bee/mooshroom behavior. |
| soils | native_validated_with_documented_adaptations | Source compost stages/environment chances/comparator, rich-soil boosts, moisture, hoe/trample/spread restrictions and tree preservation. |
| colonies | native_validated_with_documented_adaptations | Native mushroom planting, colony conversion/ages/bonemeal/harvesting and source drops. |
| camp_oven | native_validated_with_documented_adaptations | Six inputs, meal/container/output, source cook times/capacity/remainders, held/portable serving, native sided hoppers, comparator, saved meals, handle/tray and per-recipe XP orbs. |
| canonical_stove | native_validated_with_documented_adaptations | Source frying recipes extend the canonical CNK stove with its attached pan; original CNK station layout, fuel/interaction and automation remain canonical. |
| pan | native_validated_with_documented_adaptations | Canonical Pan retains source held/placed cooking routes, heat/Fire Aspect timing, sizzling/hissing, progress, optional flipping, cancellation recovery and source tray. |
| cutting_board | native_validated_with_documented_adaptations | Canonical board supports all source food/material/salvaging routes, Fortune, one-slot stack storage, native selected-slot dispensers/tool wear/hoppers and comparator. |
| knife | native_validated_with_documented_adaptations | Canonical knife crafting/smithing, source harvest/carving/cake slicing, reduced knockback, Backstabbing table/anvil/loot/combat and Sweeping exclusion. |
| feasts | native_validated_with_documented_adaptations | Source whole feasts and pies, serving order/containers, hungry eating/knife slicing, stage assets, leftovers, partial drops, source comparator, saved portions and pumpkin-pie placement. |
| cabinet | native_validated_with_documented_adaptations | Eleven source cabinet variants with native storage/hoppers/comparator, facing/open states, persistence and named drops. |
| baskets | native_validated_with_documented_adaptations | Both source baskets, item-collection bounds, native protected storage, hoppers/comparator, waterlogging and persisted contents. |
| bales | native_validated_with_documented_adaptations | Lossless packing/unpacking, source faces/axes, native hay fall reduction/fire and campfire signal smoke; source fuel values. |
| mats | native_validated_with_documented_adaptations | Source tatami pairing, separate placement, all rug/mat geometry/patterns/support, reclaiming and source fuel. |
| ropes | native_validated_with_documented_adaptations | Source spooling/reeling/connections/climbing/water, bell support, fences/gates/redstone and safety-net bounce/fall rules. |
| signs | native_validated_with_documented_adaptations | All source colors/forms/recipes, source models, native front/back edit/dye/glow/wax, default text contrast and control-copy. |
| consumption | native_validated_with_documented_adaptations | Source food/drink containers and effects, animal feed targets/buffs/creative behavior, single-effect cures, juice healing, fire clearing, vanilla soup stacks and Rabbit Stew buff. |
| nourishment | native_validated_with_documented_adaptations | Exhaustion protection with source saturation-healing exception, always-eat, source durations, longer effects and milk/death clearing. |
| villagers | native_validated_with_documented_adaptations | Native farmer/trader pools, canonical costs, native pickup/plant/harvest/bonemeal behaviors, rich-soil POIs, mob griefing and protection. |
| native_components | native_validated_with_documented_adaptations | Source fuel and heat tags, native component persistence and shared container/event infrastructure; native-range pick bridge for owned display-backed stations. |
| deprecated_comfort | not_applicable_deprecated_or_mod_save | Upstream explicitly deprecated and unused: no normal FD item grants Comfort. Do not invent an acquisition route. |
| old_mod_save_data | not_applicable_deprecated_or_mod_save | Old loader-mod NBT migration is inapplicable to a new Paper datapack port. Existing canonical CNK/FSF items and saved blocks retain explicit migrations. |

## Canonical and platform adaptations

- User-requested basket adaptation: both basket types always place and collect facing up, including migration of saved sideways/downward visuals; stored inventory, names and native automation remain intact.
- Owned baskets and closed rope fences/gates use conservative invisible client collision envelopes to prevent air-versus-solid movement corrections. Exact hollow/thin collision shapes require client block support. Nets use matching half-slab collision; the technical Petrified Oak Slab is invisible, and opaque supporting floor geometry is restored by a passive display. Ordinary oak slabs and attached natural vines remain unchanged.
- Canonical CNK identities, food/combat stats and existing station mechanics remain where integration was explicitly requested. The stove keeps its CNK attached-pan design rather than adding a duplicate six-position FD grill.
- Custom client registries, FD HUD overlays/creative tab/particle types, custom held-arm pose and rotating held ingredient require a client mod; the port uses native feedback and the existing cookbook instead. Deprecated Comfort has no survival acquisition upstream.
- Native carriers retain some collision/mining/fire/blast/break-particle/prediction behavior. Pot/Pan/head-backed feasts cannot reproduce custom waterlogged voxel shapes; mats retain native carpet collision, wet rope a thin wall strip, and the safety net refuses piston movement to avoid a cached-slab ghost.
- Gleaming Salad uses its source particles and display brightness; it does not emit source world light. Native canvas-sign editing retains the vanilla editor background/text offsets. Selective unused chest-slot hover highlighting cannot be removed by a resource pack.
- Generated Backstabbing on an unsupported ordinary sword is removed while preserving other enchantments rather than rerolling the complete loader RNG list. World generation uses original filters/weights/geometry with target-version RNG/order differences.
- Soup default components are applied to acquired/observed stacks at native event boundaries and player refresh, rather than changing a client registry. Other packs custom soup models are preserved.
