# Farmstead Feast development instructions



These instructions record the user's requirements and corrections. Apply them to all work in this project.



- Use common sense. Resolve routine integration choices from the actual gameplay and source behavior; avoid needless process, forced merges, and artificial obstacles. Prioritize useful, playable additions while keeping the user's requirements intact.



## Scope and sources



- Build an extension datapack and required resource pack for Minecraft Java/Paper 26.3. The name is Farmstead Feast; use `farmstead_feast` for new content.

- Use the complete local source repositories under `full repos/`. Preserve those source trees.

- The user authorized a required Paper companion plugin on 2026-11-29. Use it for faithful native custom-ingredient recipes, interactions and mechanics beyond datapack capabilities. Keep canonical items and book content in the CNK/datapack systems. Do not ask for this architecture approval again.

- The eventual scope includes all Farmer's Delight recipes, ingredients, crops, tools, blocks, cooking methods, mechanics, structures, advancements and discovery timing. Keep an explicit coverage report; never equate item definitions with complete survival gameplay.

- Ignore the unrelated `moldomre` overlay warning. Do not change Doggies, Assemble! or Audio Galore for that issue.

- Do not introduce a new playable dimension as part of this port. Dimension support means compatibility with existing worlds. Match Farmer's Delight's actual world generation: biome/temperature filters, rarity, patch geometry, ground rules, village-pool weights, structures and loot. Inspect the source first; do not substitute approximate generation or placeholder blocks for missing mechanics.



## Identity and integration decisions



1. Read the actual source registration, recipe, ingredient tags and behavior before choosing a canonical identity.

2. Reuse Crop & Kettle's version when both projects actually supply the same item, block or gameplay role. Avoid duplicate stations unless the user explicitly requests a distinct implementation. The user has requested FD's six-input Cooking Pot as the Camp Oven; keep CNK's Cooking Pot and its original pages intact, and use Camp Oven artwork only for the FD station pages.

3. Distinct plants remain distinct. In particular, cabbage and lettuce are different plants: keep cabbage, cabbage leaves and cabbage seeds separate from lettuce and its seeds. Their shared leafy-green ingredient role permits substitution where the recipe allows it; it does not make them the same item.

4. Preserve meaningful preparation states, required quantities and cooking steps. Raw and cooked ingredients are different states. Shared ingredient categories alone do not justify merging two items or dishes.

5. Prefer a small, documented adaptation that makes gameplay continuous with Crop & Kettle. Do not silently route frying, furnace cooking, smoking or campfire cooking through the pot.

6. Extend an existing equivalent tool or station (for example CNK's Pan for skillet behavior) before adding a duplicate. Read Farmer's Delight's actual implementation; do not infer mechanics from a recipe name.

7. Report each actual merge, its canonical target and its reason. Distinguish proposed mappings, implemented integrations and pending work. Record reversals as well.

8. CNK's stove has an attached skillet: accept every FD skillet recipe on that stove as well as the canonical Pan. Do not add these frying routes to cooking pots or panless stoves.



## Implementation workflow



- Follow Crop & Kettle's implementation patterns for items, custom blocks, display/interaction entities, crop growth, tools, discovery and addon hooks.

- All added crops must support CNK scythes, bulk harvesting, automatic replanting, bonemeal, immature-crop protection and cleanup.

- Integrate added ingredients into existing generic groups such as Any Vegetable and Any Meat wherever appropriate. Respect raw/cooked restrictions and explicit exclusions.

- Match recipes as multisets: reserve real quantities, handle repeated and overlapping ingredient groups, accept valid substitutions, preserve surplus ingredients, reject unrelated inputs and prevent reuse of one unit for two requirements.

- Check canonical conversions for self-conversion or multiplication exploits, especially cutting and packing/unpacking recipes.

- Preserve serving-container requirements, ingredient-container remainders, yields, effects and recipe discovery conditions. Explain any adaptation.

- Test actual Minecraft commands against the target runtime when possible. A built-in GameTest pass is insufficient unless the custom assertions ran and passed. Report client/player behaviors that remain untested.

- Native Java recipe ingredients match base item IDs, not custom components. Never add a broad poisonous-potato heating/crafting ingredient to cover distinct custom foods; preserve their identities through a validated custom station integration. Native test fixtures must remain in the ticking chunk and retain dropped results on a floor.



## The Craft of Cooking and player-facing content



- Keep The Craft of Cooking as the existing recipe/discovery book. Preserve its theme, pixel artwork, fonts, navigation, section tabs, per-player discovery flags, unknown states and links. Add pages rather than replacing the book.

- Add new seeds and ingredients to discovery pages and the same discovery system. Keep original recipe hyperlinks stable when adding alternative preparation pages.

- Combine extension seeds into one original-style grid through CNK's public front-section addon hook. In CNK 1.4 the built-in seeds remain page 2, foraging is page 3 and FSF seeds are page 4; preserve these upstream pages instead of forcing the legacy page-3 position. Preserve separate unknown/discovered seed states. Do not create one page per seed.

- Show a recipe in The Craft of Cooking only when at least one ingredient or its output is food or an ordinary culinary ingredient/drink. Hide pure non-food processing, tool and station crafting pages. Keep all such recipes usable in-game; this is a cookbook-only filter.

- Measure glyph advances when changing layouts. Removing an icon without preserving its advance can move section tabs. Check all tab positions against the original template.

- Hide page-flip trigger feedback. Restore the server's prior command-feedback setting after book use, including disconnect/close cases.

- Reuse existing upstream language and artwork. Do not casually author new player-facing prose or textures. If a change requires authored wording, a transformed asset or a newly designed layout, notify the user after that change and record its exact source and transformation in PLAYER-FACING-CHANGES.md and the machine-readable ledger.

- Extension items, including the enhanced Pan, must show FARMSTEAD FEAST in the source/brand lore line, using the existing tooltip style. Do not label these items CROP & KETTLE. Preserve canonical item identity and custom names when upgrading old copies.

- New visible advancements belong in a separate Farmstead Feast advancement tab. Keep hidden extension book-discovery/toast nodes under invisible extension roots, separate from CNK's advancement roots.

- New cooking methods may require new book layouts. Build these from the same CNK pixel templates and assets; keep the exact visual style. Maintain discovery and navigation behavior on the new pages.

- Cookbook station illustrations must use dedicated artwork, never enlarged item sprites, item models or block-face textures. When no matching original book illustration exists, use image generation with the original cookbook illustrations as visual references. Match their palette, perspective, outlines and pixel density; pixelate the result, remove its background, and fit it comfortably inside the page's illustration area. Keep ordinary ingredient/result icons separate from these station illustrations.

- Image generation must also reference the actual block, item or object for its shape and identifying details. Style references alone are insufficient. In particular, a crafting table must remain a solid Minecraft cube with its grid and tool-marked faces, not a furniture workbench with legs.



## Reporting and continuity



- Carry these requirements forward throughout development; do not treat a later correction as permission to drop earlier requirements.

- Keep the merge log, coverage report, implementation notes and player-facing change ledger current.

- Clearly distinguish validated fixes from planned work and from client visuals that need an in-game check.



- Audit CNK native recipe result components as well as custom recipe definitions and loot tables before declaring an item absent. Fried Egg exists in native JSON recipes. For native furnace tests, insert items through the container API; raw Items NBT insertion bypasses initial cooking-time setup.



- Camp Oven is the user-requested distinct FD Cooking Pot. Use its original block/item assets, six ingredient slots in two rows of three, separate meal buffer, serving-container slot and output. Its generated book illustration must show a lit campfire underneath, using actual FD object references and original CNK style. Support original CNK pot recipes as well.



- Generalize reported bugs before fixing them. An example involving one item, recipe or crop can reveal a shared identity, serialization, layout, backing-block or interaction bug. Inspect and cover related users of the same implementation; do not hard-code the reported example.



- Canonical-item audits must recurse nested loot paths and use semantic ingredient/model IDs, not just file basenames. For example CNK Candy Cane is `food/candy/cane.json` and remains a real compatible ingredient.



- A successful plugin compilation is not a successful startup. Validate every manifest item through the target ItemStack JSON codec; never build command SNBT by interpolating JSON values, since numeric types and large values differ. Verify the enabled-plugin log before attributing failures to the client.

- Crop visual masking must cover every CNK growth-sensor family (stems, wheat, and waterlogged propagules) and retain rice water. Never hide ordinary vanilla crops globally.

- The original FD held skillet has sizzling, a visible orange item progress bar, and an optional attack-key flipping animation. Do not describe feedback parity as complete until those features are implemented and checked.

- Pan placement uses vanilla BlockPlaceContext face and replaceability rules. Both cookware trays use the original FD assets and tray_heat_sources tag, including unlit campfires. Keep native placement protection events and adventure restrictions.

- Paper omits marker entities from spatial/type queries in this target build. Mirror held-session progress onto its owner for feedback rather than looking for markers through Bukkit.

- Cookbook checks may return 0 even when a dialog packet was sent. Test the packet and clicked book/hand. Recover a missing player database entry without resetting existing discovery flags.

- Implement FD Nourishment as exhaustion protection, not Saturation. Pause protection while natural regeneration can spend saturation; preserve always-eat behavior, source durations, longer effects and milk/death clearing. Canonical CNK feast effects remain separate.

- Read drink registrations without FoodValues as well as food properties with zero nutrition. Milk Bottle removes one compatible effect; Hot Cocoa removes one harmful effect; Melon Juice heals two health points.

- Native prototypes must include the loot item's tooltip modifiers, not only its set_components block. Keep source effect/feeding lore and exactly one extension brand line.

- Coverage must distinguish partial alternatives and unverified companion definitions. Promote companion recipes only from per-source passed Paper evidence tied to current JAR and datapack hashes.



- The cookbook must omit every crafting-table, furnace and smoker route because those GUIs have native recipe books. Preserve alternate preparation pages for stations without that tab. Do not show crafting-table/furnace/smoker illustrations. Keep gameplay recipes/unlocks intact.

- Straw discovery needs no separate explanation page. Keep FD knife-required mature-wheat/rice and grass loot rules, plus the already authorized CNK scythe compatibility.

- Camp Oven inventory artwork retains original FD pot-shaped meal display, serving scoop and arrows, relocated to actual chest slots. Suppress filler tooltips entirely. Cookbook diagrams show their result only in the original bottom result square and stay within page margins, accounting for line alignment as well as glyph advances.

- Validate every cookbook page for a fresh dialog packet; a changed backend page number does not establish that a new page rendered. Empty-slot components must remain compatible with the original single-quoted macro merge.

- Hidden custom-crop sensors must also suppress vanilla fruit/tree side effects while preserving ordinary vanilla growth and CNK custom crop progression.

- Do not round-trip custom texture-profile items through Bukkit SkullMeta to edit PDC: it can turn a texture-only profile into an empty player owner and display “'s Head”. Use the direct item PDC/data-component APIs, preserve custom names and stored meals, and test the profile after real break/pickup.



- After every completed plugin/datapack/resource-pack update, run tools/install_test_server.py to install the matching checkpoint into ../Test Server/server and update its separate ResourcePackManager mixer ZIPs. Preserve visual-world and player data. Do not restart a running test server without coordinating with the user; explain that a restart/reconnect applies updates. The user launches ../Test Server/Start Test Server.cmd. Follow ../testing.md; preserve other projects and RSPM priority entries.



- Seed discovery pages must list every implemented non-secret seed and illustrate working structure sources with the seed beneath, like CNK page 2. Keep wording sparse; do not advertise deferred acquisition routes. Group native recipe-book alternatives by canonical output. Camp Oven cookbook pages use a centered contiguous 3x2 matrix without the pot or horizontal arrow; preserve scoop/container positions.


- Use explicit UTF-8 for source/pack text reads and writes on Windows. Quantity hovers use ASCII xN. Stage completed updates while the local test server is running; apply them with the launcher after stopping.

- FD water dough is a special always-known recipe: one occupied wheat slot, 1..8 water-bucket slots, one canonical CNK dough and every filled bucket returned unchanged. Keep component/name preservation, 2x2 support and rejection of extra wheat/other buckets. Count the eight native recipe-book variants as one source recipe.

- Opaque block carriers require display light sampled outside the carrier; retain ambient day/night and nearby lighting rather than forcing full brightness. Native recipe-book craftability must be checked after wire encoding: vanilla requirements retain only carrier IDs, losing custom ingredient identity. Use actual Paper predicates and quantities for the displayed availability, preserving previews, grouping and discovery.
- Keep test-only player boosts out of normal play. Repair the known local test mining-speed base 100 only with the server stopped, preserving a backup and every other player field; never reset production players globally.

## Cooking-focused Delight expansions (2026-12-01)

- Reuse existing CNK/FSF cooking, crop and tool systems. Omit non-cooking decoration and optional mod compatibility. Add a new mechanic only when essential to cooking or ingredient acquisition with no equivalent route; ask when uncertain.
- Distinct retained dishes must have distinct display names; preserve IDs and discoveries when renaming.
- Source repositories live in full repos/ and remain untouched.
- Trails & Tales source has only six recipe JSONs. The user explicitly authorized fitting missing recipes using existing stations. Record authored recipes separately from source-exact ones.

- Keep ingredient acquisition discoverable through play; do not add explanatory hints or extra cookbook pages merely because the author did not find a recipe during a short test. Verify the survival route exists and works.
- Use `tools/verify_plugin.py --diagnostic` for deliberately failing/performance probes so they do not replace the release validation consumed by the test-server launcher. Final release checks must match the exact artifacts.

- All recipe-page emitters, including Camp Oven pages and replacement registrations, must use the shared culinary-section rules. Tea and coffee belong in Drinks & Snacks; test actual emitted tab membership, not only the category helper.

- Generate Culinary Extravaganza from the complete shipped recipe-result catalogs, including CNK and every integrated cooking/native station. Extend its stable result criteria automatically for each expansion; preserve existing player progress. Large cookbook pages with six to nine ingredient groups use the shared compact three-column grid.

- Cookbook seed-page components must leave a visible blank margin like CNK page 2; fitting inside the paper border alone is insufficient. Keep source art, seed frames and lower source groups inset from both edges.

## Native recipe reload regression

- Keep native recipe registration and disable cleanup in the existing RecipeRegistration main-thread scope, including custom remainders and portable serving. Never restore per-recipe full resource/advancement refreshes or move Bukkit mutations off-thread. Preserve failed-action rollback and feature-flag restoration.
- Run the dedicated online-player reload probe alongside normal gameplay acceptance for companion changes. The installer requires matching passed reload evidence as well as full Paper, headless and asset evidence. Durable advancements, cookbook flags/page lookups and known recipes must survive real reloads; existing explicitly self-revoking technical cooldowns retain their semantics.

- Cookbook ingredient links must dispatch every supported slot and resolve the same per-player alternative/representative key as the renderer. Recompute from the clicking player and canonical page, because cnk:temp is shared across players. Preserve the original return-page behavior.
