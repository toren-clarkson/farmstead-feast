# Veggies Delight cooking integration

Target: Minecraft Java/Paper 26.3. Supplied source: `full repos/VeggiesDelight`, preserved unchanged; per-file hashes in `reports/veggies-delight-source.json`. Original LICENSE.txt is included in both packs.

87 retained items and 99 source recipes cover all cooking content. The 14 omitted recipes pack/unpack seven decorative storage crates. Optional mod compatibility and additional decorative village structures are omitted. No new station is introduced.

Seven distinct crops retain their original produce and planting items: bell pepper, broccoli, cauliflower, garlic, sweet potato, turnip and zucchini. Their source six/eight stages, mature/immature harvest conditions, Fortune yields and crop models use CNK planting, bonemeal, scythes, replanting and cleanup. Seven wild vegetables and mature dandelions retain source biome/temperature filters, geometry, shears/cutting loot and default configurable rarity (100/120/120/120/120/20/100/130 respectively). Configurable rarity is resolved to the source default at build time. New patches populate new chunks. Mature dandelion bonemeal drops one mature dandelion, matching its source class.

Native crafting, furnace, smoker, campfire, Pan/stove, Cutting Board, Mixing Bowl and Camp Oven share existing implementations. Source quantities, food values, effects, serving containers and container returns are retained; FD Nourishment uses the existing exhaustion protection. The special water dough recipe requires two sweet potatoes, one wheat and one filled water bucket, yields three sweet-potato dough, and preserves the bucket's components. It is a native recipe-book route; the source egg route also has a Mixing Bowl page.

Seven served foods retain source slice/portion counts and model stages: beetroot brownie tray (4), carrot cake (7), sweet-potato pie (4), zucchini quiche (4), vegan pizza (4), lasagna pan (4) and stuffed bell peppers (3). Lasagna servings require bowls; individual stuffed peppers have no serving-container requirement. Empty pan/platter leftovers follow the source feast behavior.

Seven farmer purchases and eight wandering-trader offers use native trade pools. Source BasicItemListing arguments are 12 maximum uses and 1 XP for Veggies wandering offers; original FD offers remain unchanged. Source: https://github.com/MinecraftForge/MinecraftForge/blob/1.20.1/src/main/java/net/minecraftforge/common/BasicItemListing.java . All 38 source compostable items retain their probabilities, including garlic cloves' 10% and vanilla's guaranteed first composter layer.

Actual merges: none. A distinct sweet-potato/potato/milk preparation keeps its own identity as `farmstead_feast:mixed_mashed_potatoes`, displayed as **Mixed Mashed Potatoes** to avoid the existing More Delight preparation. This English label is authored; other labels/translations and visible item/model pixels reuse the supplied source.

All ordinary vegetables join Any Vegetable without merging their identities. Drinks occupy Drinks & Snacks, salads/wraps/sandwiches Light Dishes, substantial meals Hearty Dishes, whole savory dishes Feasts and sweet foods Desserts. Native crafting/heating routes stay in the native recipe book. Culinary Extravaganza extends automatically.

The combined seed page remains page 3 after original CNK page 2. Fourteen distinct seed discoveries reuse CNK framed slots, grass/arrow, title, tabs and navigation. Equal-width diagram rows prevent independent line centering from moving art outside the page. Existing village/crafting drawings use 24px rather than 32px glyphs to leave space for the larger seed catalog; their original PNG pixels are unchanged. Sugar Cane's book icon is copied from the installed original Minecraft 26.3 client block texture, with a pinned hash/base64 in config/vanilla-icons.json.

The Vintage Delight missing-texture repair preserves all model/item identifiers and visible source pixels, placing sprite files beneath standard item/vintage and block/vintage atlas directories. Files existing on disk alone did not ensure atlas registration; the new regression checks both paths and source bytes.

The source lasagna pan models contain undefined `#missing` seam references. Those references reuse the original pan-side texture (`#4`); geometry and source PNGs remain unchanged.
