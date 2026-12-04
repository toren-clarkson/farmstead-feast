# Barbeque’s Delight cooking scope

The supplied `full repos/BarbequesDelight` source remains unchanged. Its MIT notice is included in the packs, companion and bundle; the file snapshot is recorded in `reports/barbeques-delight-source.json`.

All 24 food identities are available: ten raw skewers, ten grilled skewers, Burnt Skewer, Kebab Wrap, Kebab Sandwich and Bibimbap. The 23 source food preparations retain their ingredient domains, quantities and discovery conditions, adapted to the existing stations. Source nutrition, saturation, food flags, stick remainders, vanilla effects and probabilistic Nourishment are retained. Item texture pixels, names/translations and food-effect tooltip wording come from the supplied source.

| Source | Farmstead Feast route |
|---|---|
| Ingredients Basin / skewering | Existing Mixing Bowl and native shapeless crafting; one stick and four ingredient units |
| Grill | Existing Pan/stove, plus native campfire cooking with the source total duration |
| Wrap, sandwich and Bibimbap assembly | Existing Mixing Bowl and native crafting |
| Burnt Skewer | Reheat any grilled skewer on a campfire; one authored acquisition recipe |

Raw skewers appear in Staple Foods, grilled and burnt skewers in Drinks & Snacks, Kebab Wrap in Light Dishes, and Kebab Sandwich/Bibimbap in Hearty Dishes. Native crafting and heating remain in the native recipe book; their Mixing Bowl and Pan alternatives appear in the cookbook. Culinary Extravaganza picks up all new results automatically.

The user explicitly excluded all six optional seasoning items and their system. No additional grill, manual-flipping/timed-burning system, ingredient basin, storage tray or mod compatibility is introduced. Optional Comfort and dynamic sandwich aggregation of skewer effects are omitted; the dishes retain their own unseasoned source properties. Burning uses the explicit reheating recipe instead of an automatic failure timer. Single-ingredient stove heating retains the skewer in its output and does not also drop a loose stick.

Every source registration and recipe has a disposition in `reports/food-integrations.json` under `barbeques_delight`. The authored burnt-food route is marked separately from source preparations.
