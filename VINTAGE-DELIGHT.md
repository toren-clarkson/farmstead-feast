# Vintage Delight cooking port

VintageDelight-master is integrated into Farmstead Feast 0.48.0-dev using the supplied source tree unchanged. The cooking scope contains 69 new items and 82 preparations: 81 source recipes and one curd assembly adaptation. Two additional bread-heating routes reuse identical existing canonical recipes. All 219 source recipe files have dispositions in reports/food-integrations.json; source hashes are recorded in reports/vintage-delight-source.json.

Four field crops retain distinct cucumber, ghost pepper, peanut and oat identities, original stage models, seed acquisition, CNK growth, bonemeal, scythes, replanting and cleanup. Gearo berries preserve all five source ages, growth probability, light requirement, bonemeal and repeat harvests. Original wild patches use source rarity, geometry, biome and temperature rules in newly generated chunks. Existing chunks are preserved.

The Fermenting Jar preserves eleven cooking recipes, durations, six separate ingredient slots, recipe containers and secondary outputs. It reuses the Camp Oven native protection, storage, automation and persistence. Processing requires no heat, stops when outputs cannot fit and resets when ingredients change. Outputs and progress survive loading; breaking returns contents safely. Jam-to-vinegar conversion retains its glass without duplicating an empty jar or bottle. Source models and GUI pixels are preserved or rearranged for vanilla inventory coordinates.

Canonical cheese and dough are reused. Four curds assemble into the existing cheese wheel with the source mold yield; the redundant mold is omitted. Oat crops yield ears for the source cutting recipe, repairing the unreachable ear path. Cucumber seed drops use mature age seven rather than the supplied age three. Optional magic-peanut drops are omitted with the unrelated magic-vine system.

Native crafting and furnace/smoker recipes stay in the native book. Mixing Bowl alternatives, Pan/campfire heating, cutting, Camp Oven meals and fermentation pages use the established culinary tabs. Two pizzas use four-serving feast behavior. Bottle portioning, containers, food values, vanilla effects and Nourishment retain source semantics; optional Comfort is omitted. Culinary Extravaganza is regenerated from the complete result catalog.

Chef hats, salt construction, decorative storage/stacked jars, magic vines, unrelated slime fermentation and mod integrations are omitted. Salt remains obtainable through source water-bucket smelting, so a separate evaporator is unnecessary.

The source declares MIT license and author Ribs in gradle.properties but supplies no standalone license file. Pack notices preserve that declaration without inventing an upstream copyright statement.

Cookbook jar artwork was generated with built-in imagegen from original CNK drawings and the actual Vintage Delight jar texture. Source: artwork/source/fermenting-jar.png. Imported asset: artwork/stations/fermenting_jar.png. Prompt: single squat square glass fermentation jar, pickled vegetables and liquid, wooden lid, isometric sepia pixel ink, transparent background, no labels/fire/steam. Existing nearest-neighbor 64x64 import uses the original CNK palette.
