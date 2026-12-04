# Nether’s Delight cooking port

Source: supplied `full repos/NethersDelight_Forge` (4.0, Forge 1.20.1). The source tree is unchanged; file hashes are recorded in `reports/nethers-delight-source.json` and `source-lock.json`.

All 33 registered source items have an explicit disposition: 18 new ingredients/foods/plants, eight canonical cookware/tool merges, and seven optional nonculinary exclusions. See the `nethers_delight` section in `reports/food-integrations.json` for each identity and each source recipe.

The 12 preparations preserve the Java recipe provider’s ingredients, shapes, quantities, cooking times and XP: moldy meat, nether skewer, raw stuffed hoglin, three sirloin heating routes, four pot recipes, ground strider and hide cutting. Canonical ham and Nether Salad remain their existing FSF identities. Furnace, smoker, campfire, native crafting, cutting board, CNK pot and Camp Oven use existing integrations. Native recipe unlocks retain the source acquisition requirement. Cookbook pages use the existing culinary tabs; native crafting/furnace recipes stay in the native recipe book.

Hoglins supply loin, cooked sirloin when burning, and one hide on a knife kill; knife-hunted striders supply slices. Source loot count and Looting rolls remain native. The source piglin bartering table supplies Propelpearls. Existing ham hunting remains usable. New raw meats also join the existing Any Meat category. No projectile or explosion system is needed for ingredient acquisition.

The stuffed hoglin retains two knife cuts for ears, then one snout plate, four ham plates and four roast plates, requiring one bowl per plate. Partially used platters break into two bones. The original head/foot model elements are combined and uniformly scaled by 0.5 to fit the existing single-block feast carrier; every source serving stage and original texture is retained. This intentionally adapts the source two-block placement/voxel geometry.

Food values, vanilla potion effects, source raw-strider item fire resistance and existing Nourishment are preserved. Magma Gelatin requires a lava bucket to serve, returns an empty bucket on consumption and retains its source ignition. The optional Comfort buff is omitted consistently with the earlier expansion.

Canonical stove/furnace/smoker/blast furnace and four knives replace cosmetic station/machete duplicates. Their alternative cosmetic crafting/recycling routes are excluded. Optional Nether compost/soil/colony cultivation, explosive plant behavior, plant torches, Mimicarnation, trophies, extra combat traits and optional mod compatibility are excluded under the user’s cooking-focused scope. Ordinary vanilla fungi and source bartering keep every retained food obtainable.

New item and ingredient book icons use original source/vanilla pixels with the existing one-alpha alignment background. English labels follow the supplied NDLang generator. Source license notices are included in both packs.

0.47 adds Propelplants at the user’s explicit request: eight full-height generation attempts per new Crimson Forest chunk, source nylium patches/column shapes, renewable pearl harvesting, growth, bonemeal, support checks and cleanup use the existing plant system. The cane is plantable on nylium/netherrack and supported cane. Explosive behavior remains excluded; existing chunks are not regenerated.
