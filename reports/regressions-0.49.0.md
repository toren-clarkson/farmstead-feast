# Farmstead Feast 0.49.0-dev validation

Veggies Delight: 87 new retained items and 99 source recipes. All 113 source recipes have dispositions; fourteen decorative crate packing/unpacking routes are excluded. Seven crops, eight wild plants, seven served foods, fifteen trades and 38 compostables reuse existing mechanics. Source quantities, ingredient tags, food values, effects, container returns and slice counts are checked. Water dough conserves the filled bucket, including its components.

Vintage model identifiers and original pixels are preserved while sprites move into vanilla atlas directories. Veggies models include their original FD tray and pie textures. The fourteen-seed page uses equal-width rows, CNK artwork and separate discovery flags, retaining original page 2 and always-present discovery navigation.

Validation: Paper 140 27075 checks; Paper 265 27074 checks; 2551 headless checks; 178 source/asset/layout tests. Exact payload hashes are attached to their reports. Both native runs have zero plugin errors. All supplied source snapshots remain unchanged.

A separate Minecraft 26.3 client rendered the final resource pack with zero missing texture/model warnings. Saved screenshots cover unknown/discovered seed pages, ghost pepper plant and affected jar/bottle/food sprites. See client-visual-tests.json for the exact resource hash and acceptance limits.

Culinary Extravaganza has 735 persistent result requirements generated from the complete catalog.

Limits: no multiplayer or long-session soak acceptance. Wild plants populate new chunks; existing chunks and player progress are retained. Optional storage crates and mod compatibility are excluded, as documented in VEGGIES-DELIGHT.md.
