# Dumplings Delight cooking integration

Target Minecraft Java/Paper 26.3. Source: `full repos/Dumplings-Delight-1.20.1`, unchanged, with per-file hashes in `reports/dumplings-delight-source.json`. Original LICENSE included in both packs.

33 new retained items and 24 source recipes use the existing Camp Oven, Cutting Board, Mixing Bowl and native crafting. Eighteen boiled dumplings, three wontons and Calamari retain source nutrition, saturation, effects/probabilities and containers. The Dumpling Medley keeps seven direct-eating servings with source tiered food values and 50-tick regeneration; an empty hand is required, and the empty bowl remains/reclaims as in the source.

Chinese cabbage, green onion, eggplant, garlic chives and fennel retain distinct crop identities, eight stages, original models/loot, Fortune, bonemeal, scythes, replanting and cleanup. Seven original structure-loot additions retain source rolls, quantities, weights and empty entries; seeds are found in the source village, mineshaft, dungeon, outpost and shipwreck tables. The added seed page shows village acquisition with nineteen independent discoveries and blank margins. No new wild generation is invented.

Calamari uses the supplied squid table's vanilla ink drops and additional 50% chance of 1..3 Calamari plus Looting. The additional source Forge loot modifier has no type field; the complete native table already supplies acquisition, so the invalid duplicate modifier is not stacked. Ten new compost chances retain source defaults.

Canonical merges: Dumplings garlic and garlic cloves reuse Veggies garlic/cloves; Dumplings vinegar reuses Vintage vinegar bottles. Existing garlic cutting and vinegar fermentation provide their acquisition; duplicate source cutting and the separate rice/water vinegar crafting route are omitted. The optional Garlic effect (+1 hunger for dumplings) is omitted; it is not required to obtain/cook any dish. Existing canonical garlic food/compost values remain unchanged. Chinese cabbage stays distinct from cabbage and lettuce.

Twelve storage-crate packing/unpacking recipes, optional Ocean/Miners/Cultural Delight alternatives, and the unregistered celery dumpling are excluded. All 43 recipe files have explicit dispositions. No new station, compatibility system or optional bonus mechanic is added.

Boiled dumplings go in Light Dishes, wonton meals in Hearty Dishes, whole Dumpling Medley in Feasts, and ingredients in Staple Foods. Native crafting routes stay in the native recipe book; fitting Mixing Bowl alternatives remain in the cookbook. Culinary Extravaganza is generated automatically from the complete catalog.

Jar feedback: subtle active particles while processing; a dense, small bright End Rod cluster persists while primary/secondary output or a ready meal remains. Clearing the results clears the effect. Ingredient displays are decorative single-item copies and never drop independently.

Wine repair: retain CNK's one-year total divided across rack bottles and its ageing timestamps/effects. After spiriting, lore shows elapsed age through original calendar delta translations, rather than converting a possibly negative artificial bottling timestamp into a calendar date. No new wording is authored.

The legacy FD tray_top model reference maps to the current original FD tray sprite. Crop loot preserves both source Fortune formulas (binomial and uniform). Effect tooltips reuse the existing FSF formatter and source/Minecraft translations. Garlic planting uses the existing canonical clove route.

Interchangeable egg groups always render the original normal Egg icon, even when only a blue/brown egg is discovered. All compatible egg identities and independent discovery flags remain intact; strict single-egg recipes keep their own icon.
