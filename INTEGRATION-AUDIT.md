# Farmstead Feast: initial integration audit

This is the initial audit, retained for reference. Development now uses the complete user-supplied repositories. See README.md, IMPLEMENTED-INTEGRATIONS.md and reports/implementation-status.json for current implementation and test status. The merge proposals below remain plans unless those current records mark them implemented.

Current corrections: cabbage, its leaves and its seeds remain distinct from lettuce. Cabbage rolls remain distinct from lettuce wraps. Fried Egg has only an unused CNK translation in the supplied source, so it receives an actual Farmer's Delight implementation. AGENTS.md records the user's decision rules.

## Source baseline

| Project | Baseline |
| --- | --- |
| Crop & Kettle | maybejake/crop-and-kettle, main, commit 4d0bf2899b8eac8d0c6767826decc02f0d516b3e |
| Crop & Kettle target | beet.yaml declares Minecraft 26.3; version 1.3.17 |
| Farmer's Delight | vectorwing/FarmersDelight, branch 1.21, commit dd8b9b0bfec916a2da88a6d64e3a37f4a02c3259 |
| Farmer's Delight loader | The linked repository is the original NeoForge project, not the Fabric port. Its gradle.properties declares Minecraft 1.21.1 and mod version 1.3.4. |

The two pinned commits came from repository search results. Selected source files were then fetched explicitly at those commits. Root build metadata and licenses were initially read from each repository's default branch; they must be checked against the complete pinned source before a release.

Sources:
- https://github.com/maybejake/crop-and-kettle
- https://github.com/maybejake/crop-and-kettle/wiki/Addons
- https://github.com/vectorwing/FarmersDelight

## Required integration rules

1. Crop & Kettle remains a required dependency. Its items, blocks, crops, stations, discovery system, and book take precedence wherever their general purpose overlaps Farmer's Delight.
2. Use one canonical item identity for each merged concept. Update recipe inputs and outputs, ingredient tags, loot, crop drops, trade results, book icons, discovery flags, and advancement checks together.
3. Keep The Craft of Cooking as the only recipe/discovery book. Keep its existing cover, pages, tabs, navigation, colors, pixel assets, unknown-item masking, discovery toasts, and per-player state.
4. Add ordinary recipe pages through Crop & Kettle's addon hooks. Add new crop and mechanic pages using its existing rendering conventions and templates. Do not replace the book with a new interface.
5. Copy Farmer's Delight names, descriptions, translations, models, and textures from upstream. Track every exception that creates or changes player-facing wording or pixels and report each exception to the user.
6. Inventory the entire Farmer's Delight source, including mechanics, structures, advancements, tags, loot, recipes, generation, and discovery criteria. A food-only port does not satisfy the request.
7. Do not silently drop recipes that cannot fit the existing stations. Record a specific adaptation and validate its gameplay.
8. Preserve the distinction between an upstream recipe-book unlock criterion, an ingredient-discovery flag, and a gameplay advancement. They can have different triggers.

## Confirmed same-name overlaps

These 14 Farmer's Delight item IDs have matching Crop & Kettle item translation keys in the inspected base resource language file. The planned policy is to retain the Crop & Kettle item and adapt all Farmer's Delight references to it. Implementation must still verify the corresponding loot, components, and gameplay behavior.

| Farmer's Delight ID | Canonical Crop & Kettle concept |
| --- | --- |
| stove | Stove |
| cooking_pot | Cooking Pot |
| cutting_board | Cutting Board |
| iron_knife | Iron Knife |
| golden_knife | Golden Knife |
| diamond_knife | Diamond Knife |
| netherite_knife | Netherite Knife |
| tomato | Tomato |
| tomato_seeds | Tomato Seeds |
| rice | Rice |
| rotten_tomato | Rotten Tomato |
| fried_egg | Fried Egg — translation only; no implemented CNK item found |
| milk_bottle | Milk Bottle |
| apple_cider | Apple Cider |

These are source identities, not a claim that the mod's registry IDs can load in vanilla Minecraft. Crop & Kettle uses component-based items and loot tables.

Additional same-concept overlaps found through the recipe source:
- Farmer's Delight hamburger -> Crop & Kettle hamburger.
- Farmer's Delight apple pie -> Crop & Kettle apple pie.
- Farmer's Delight ratatouille -> Crop & Kettle ratatouille. Both sources expose this name; the recipe still needs a full comparison.
- Farmer's Delight honey-glazed ham -> Crop & Kettle honey-glazed ham. The feast block/servings behavior needs separate review; a meal alias alone does not preserve it.
- Farmer's Delight hot cocoa -> Crop & Kettle hot chocolate. Retain Crop & Kettle's existing drink and inspect any unique consumption effect before adapting it.
- Farmer's Delight wheat dough -> Crop & Kettle dough.
- Farmer's Delight raw pasta -> Crop & Kettle noodles.

## Functional overlaps requiring a decision

| Farmer's Delight concept | Crop & Kettle concept | Required review |
| --- | --- | --- |
| Skillet | Pan and stove | The existing pan is a weapon/equippable item. Extend its missing skillet functions if feasible; do not add a second pan solely because its name differs. |
| Cabbage and cabbage seeds | Distinct from lettuce and lettuce seeds | Keep both plants. Share a leafy-green ingredient role only where the recipe allows substitution. |
| Minced beef, chicken cuts, bacon, cod/salmon slices, mutton chops | Beef/chicken/pork/mutton cutlets and cod/salmon fillets | Compare raw/cooked identities, yields, nutrition, and station requirements. Do not collapse cooked and raw ingredients accidentally. |
| Fried rice | Egg Fried Rice | Prefer the existing dish if the gameplay concept matches; inspect ingredient substitutions and output amounts. |
| Mushroom rice | Mushroom risotto | Compare recipes and intended role before merging. |
| Mixed salad | Spring salad | Compare food function and ingredients. Similar appearance alone is insufficient. |
| Cabbage rolls | Distinct from lettuce wrap | Keep the named plant and its preparation; do not merge cabbage into lettuce. |
| Stews and soups | Existing Crop & Kettle soups/stew | Inspect each recipe and effect rather than merging all bowls into one item. |
| Baskets | Picnic basket and treat basket | Farmer's Delight baskets have container/automation behavior. Inspect it before choosing a canonical container. |
| Feast and pie blocks | Plateable foods and plates | Preserve servings, container returns, interactions, comparator/automation behavior where applicable. A model-only replacement is insufficient. |
| Tree bark | Cinnamon | Compare the material's actual use. Do not substitute cinnamon for generic bark solely because both come from trees. |

The initial Farmer's Delight registry scan found 184 visible registerWithTab entries. That is a baseline for item coverage, not a count of completed ports. Hidden debug items and the deprecated BASKET alias require explicit treatment; the alias must not create a duplicate item.

## Cookbook integration findings

The official addon interface exposes these section tags:

- cnk:addons/cookbook/front
- cnk:addons/cookbook/staple
- cnk:addons/cookbook/snacks
- cnk:addons/cookbook/light
- cnk:addons/cookbook/hearty
- cnk:addons/cookbook/feasts
- cnk:addons/cookbook/desserts

Ordinary pages register a page number, name/translation key, recipe icon font, station, ingredient keys/fonts, and optional source/stamp through cnk:cookbook/pages/register.

Important source behavior:
- Addon pages append after the base pages in their section.
- Ingredient keys drive both icon lookup and discovery masking. Merely inserting a visible icon does not preserve discovery.
- Crop & Kettle's existing rice acquisition advancement detects its custom ingredient data, then calls cnk:cookbook/database/set/main with the flag item.cnk.rice.
- New ingredient acquisition must feed that same database mechanism with the canonical translation key.
- Merged ingredients must retain the base ingredient's flags and existing pages.
- The existing crop-seed front page explicitly lists seven seeds and uses a custom dialog function. Appending recipe pages alone will not add new seeds to that display.
- New seed-discovery content should append a compatible front page, retain the original seven-seed page, and use the same unknown/discovered state handling.
- The supplied example states that book icons require square artwork with an almost transparent background for alignment. Recipe-page layout should stay in Crop & Kettle's renderer; any mechanical icon padding must retain the upstream item pixels and be logged as an asset transformation.

The base recipe generator currently validates between one and five ingredients and only three stations: cooking pot, mixing bowl, and cutting board. Farmer's Delight recipes that exceed these limits or require other tools cannot be imported unchanged through that generator.

Crop & Kettle also takes precedence when addon recipes collide with an existing recipe's ingredients. A conversion needs collision analysis after canonical ingredient mapping, not just duplicate-name detection.

## Coverage at the initial audit

This historical table predates implementation. Use IMPLEMENTED-INTEGRATIONS.md for current coverage.

| Area | Status |
| --- | --- |
| Same-name overlap scan | Initial scan complete; 14 base-language matches |
| Full recipe and semantic collision audit | Incomplete |
| New ingredient and recipe implementation | Not started |
| Crop planting, growth, harvest, bonemeal, loot | Not started |
| Soil, compost, mushrooms, straw, rope mechanics | Not started |
| Containers, cabinets, signs, rugs, mats, safety nets | Not started |
| Skillet, knife harvesting, enchantment interactions | Not started |
| Meals, drinks, effects, pet foods, feast servings | Not started |
| Wild crops, village/structure/world generation | Not started |
| Recipe discovery and advancements | Not started |
| Existing-book page registration and new seed pages | Design constraints inspected; implementation not started |
| Required resource pack and asset reference validation | Not started |
| Minecraft 26.3 load and gameplay validation | Not run |

A vanilla datapack and resource pack cannot load NeoForge Java classes, custom registry blocks, recipe serializers, event handlers, menus, or mod effects directly. Each such feature needs a working vanilla adaptation and an explicit parity decision. Copying mod JSON and assets alone does not implement the mechanic.

## Player-facing state at the initial audit

No new player-facing wording, translations, textures, book art, or models have been created or changed. Source snapshots in research are upstream reference material, not shipped pack assets.

## Source access status

Resolved: the user supplied complete repositories in `cnk+fd full repo/`. These local source files now drive the build, catalog and tests. The earlier direct-download failure no longer blocks source access.

The complete local inventory contains 184 visible items, 333 recipes, 218 advancements and five structures. The broader merge plan contains 48 canonical Crop & Kettle mappings. Those counts describe coverage to implement, not completed features.

## Asset distribution boundary

Crop & Kettle's inspected license permits personal edits and addon creation, but restricts redistribution of its assets, specifically cookbook assets and copied cookbook code. The dependency-based approach should reference installed base assets and rendering hooks. Keep any personal template edits out of a public distributable unless the resulting use is authorized. Farmer's Delight's license and notices must accompany reused assets.

No public distribution, repository publishing, commits, or server deployment occurred.
