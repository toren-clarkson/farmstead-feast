# Farmstead Feast 0.48.0-dev validation

Vintage Delight: 69 new cooking items and 82 preparation records. All 219 source recipes have dispositions; two canonical bread-heating routes reuse existing recipes. Eleven source fermentation recipes retain durations, multiset inputs, containers and secondary outputs. Tests cover output backpressure, progress preservation/reset, persistence, reload and cleanup. New source crops retain identity, eight stages, bonemeal, scythes, replanting and cleanup; Gearo berries have five stages and repeat picking.

The page-3 seed grid lists all seven extension seeds, preserves separate discovery flags and original tab positions, and illustrates working grass, village and Lantern Fruit Seed crafting sources. Both undiscovered-recipe buttons remain clickable, freshly scan either direction despite completed caches, and return safely when no page is found. Fake-player checks exercise real trigger links, server dispatch, emitted dialogs and the actual outbound chat filter.

Validation: Paper 140 24133 checks; Paper 265 24136 checks; 2351 headless checks; 171 source/asset/layout tests. Exact packaged datapack, resource pack and companion JAR hashes are attached to their reports. Both native runs have zero plugin/serialization errors. All supplied source snapshots remain unchanged.

Culinary Extravaganza has 661 persistent result requirements, generated from the complete catalog.

Limits: no fresh rendered-client, multiplayer or long-session soak acceptance. Native container coordinates and a transparent head back the custom station. New wild plants populate new chunks; existing chunks and player progress are preserved. Optional non-cooking decorations and mod integrations are excluded. Source licensing declaration and artwork prompt/provenance are recorded in VINTAGE-DELIGHT.md.
