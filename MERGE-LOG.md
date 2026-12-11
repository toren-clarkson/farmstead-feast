# Farmstead Feast merge log

## 0.42.3 native knife hit and quiet automated commands

Replace the synthetic pre-attack shortcut with an addon hook in the canonical CNK hit reward path. Real Interaction attacks retain native damage protection, select cutting recipes and yield cut products. Native regression checks the original ingredient is not returned and the exact canonical output is produced. All companion command callers use a shared errors-only native output source; operator success broadcasts are disabled without changing permissions or world gamerules. Matching plugin and datapack are required. See reports/regressions-0.42.3.md.


## 0.42.2 client churn and cutting-board correction

Retain internal cooldown advancement definitions in the outbound client view; preserve all server criteria/rewards and real achievements. User-requested single-item boards supersede the earlier stack-storage adaptation. Knife left-click cuts; axe right-click strips one log and yields bark. Physical legacy stack surplus is returned as world items. See reports/regressions-0.42.2.md.


## Basket, fence and unload follow-up in 0.42.1-dev

- Both baskets always face/collect up at the user's request. Saved orientation migrates without replacing storage or contents.
- The user chose rope artwork and the existing broad invisible collision envelope. Fence/gate interaction targets now cover it from the block bottom through its full height, with a small pick margin. Exact native fence shapes remain a client-block limitation.
- Entity removal clears/publishes collision masks before sending real lower/upper states, so the outbound filter cannot turn restored air back into an orphan slab.
- Shared comparator removal defers loaded-only comparator scans to its existing tick. Chunk/entity unload callbacks no longer issue broad native neighbor updates or force adjacent chunks to load. Both supplied errors identify this path.
- Profile-guided Safety Net queries reject visual display/interaction entities before Bukkit wrapping. No new measured CPU percentage is claimed.
- Matching native tests pass on Paper builds 140 and 265. Selected real-client edge targeting, gate toggles, collision cleanup and upright basket placement are recorded separately. See `reports/regressions-0.42.1.md`.

## Reported regressions in 0.42.0-dev

Shared model export, display rotations/centers, collision prediction, legacy ingredient discovery and native hoe ownership are repaired. Board scale and sign/mat textures were checked in a separate connected 26.3 client. Basket/model/startup work identified in the supplied Spark profile was removed. Source material placement sounds and Camp Oven break audio are improved. See `reports/regressions-0.42.md` for measured profile weights, native/client evidence, conservative collision envelopes and the unresolved first-start shutdown. Worlds and player inventories are preserved; running local servers receive a staged matching update.

These entries define the canonical-content plan. The status column distinguishes a decision from an implemented and tested feature.

## 0.13.0-dev consumption mechanics

- Reverse the old Nourishment-to-Saturation adaptation. The companion applies source exhaustion protection, pauses it while saturation can heal, permits full-hunger eating, preserves longer durations, persists offline and clears on milk/death. CNK feast effects remain independent.
- Keep the existing Milk Bottle, Hot Chocolate and Apple Cider identities. Add their FD single-effect cure, harmful-effect cure and Absorption behavior while preserving CNK nutrition/alcohol. Implement source Melon Juice, including its previously missed no-food-value drink registration, bottle remainder and two-point heal.
- Add original Horse Feed with source stack limit, hay-bale crafting, golden-carrot discovery, recipient tag and feeding effects. The Rice Bale ingredient alternative remains partial until the actual block is implemented. No rice/ hay block alias is introduced.
- Preserve loot tooltip modifiers in native item prototypes, so feeding descriptions, source Nourishment tooltips and FARMSTEAD FEAST branding survive station outputs.
- Verify every imported native recipe and all FD Camp Oven recipes in Paper. Promote companion recipe coverage only with matching artifact hashes and per-source passed evidence. This does not certify full block, survival acquisition, discovery or rendered parity.

## 0.12.2-dev interaction corrections

- The CNK books keep their original dialogs, pages, triggers and discovery data. Native right-click dispatch uses the clicked book/hand immediately. A missing per-player data entry is recreated without replacing existing entries. A function return value of zero does not establish failure; the Paper probe checks outgoing dialog packets.
- The canonical CNK Pan keeps its identity and combat attributes. Placement now uses vanilla BlockPlaceContext and protection events, including spawn/adventure restrictions, replacing the stepped datapack ray. Both cookware blocks use original FD tray geometry above the original lava/campfire/fire tag members.
- Camp Oven's six inputs, read-only meal buffer, container and output use FD GUI pixels with heat/progress frames adapted to vanilla chest slot coordinates. This remains a distinct station; original CNK Cooking Pot pages are preserved.
- Held cooking mirrors authoritative session progress to the owning player because Paper entity queries omit markers. Client-only orange-bar and twelve-tick wobble models preserve real item damage/components and restore the original visual item on release. FD custom arm pose and freely rotating ingredient remain incomplete.
- Validation uses a fresh isolated Paper world and native player/packet probes. Desktop inventory can list Minecraft but cannot bind that window; rendered-client acceptance, multiplayer and actual mouse/keyboard interaction remain unverified. Exact artifact hashes and check counts are in reports.

| Farmer's Delight | Canonical content | Decision | Status |
| --- | --- | --- | --- |
| apple_cider | cnk:apple_cider (Apple Cider) | Same item or dish already exists in Crop & Kettle. | planned |
| apple_pie | cnk:apple_pie (Apple Pie) | Same item or dish already exists in Crop & Kettle. | planned |
| bacon | cnk:pork_cutlets (Pork Cutlets) | Reuse the existing raw pork cuts; cooked bacon remains a different preparation state. | planned |
| bacon_and_eggs | cnk:classic_breakfast (Classic Breakfast) | Use the existing pork-and-egg breakfast rather than introducing another identity for this meal. | planned |
| bacon_sandwich | cnk:blt (BLT) | Use the existing bacon, lettuce, and tomato sandwich. | planned |
| barbecue_stick | cnk:kebab (Kebab) | Use the existing skewered meat and vegetable dish. | planned |
| beef_stew | cnk:stew (Stew) | The existing meat and vegetable stew covers this recipe family. | planned |
| bone_broth | cnk:stock (Stock) | Use the existing edible cooking stock as the canonical broth. | planned |
| chicken_cuts | cnk:chicken_cutlets (Chicken Cutlets) | Reuse the existing raw chicken cuts; cooked chicken remains a different preparation state. | planned |
| chicken_sandwich | cnk:chicken_sandwich (Chicken Sandwich) | Same item or dish already exists in Crop & Kettle. | planned |
| cod_roll | cnk:sushi (Sushi) | Use the same canonical sushi rather than separate cod and salmon identities. | planned |
| cod_slice | cnk:cod_fillets (Cod Fillets) | Reuse the existing raw cod preparation; cooked slices remain distinct. | planned |
| cutting_board | cnk:cutting_board (Cutting Board) | Same item or dish already exists in Crop & Kettle. | planned |
| diamond_knife | cnk:diamond_knife (Diamond Knife) | Same item or dish already exists in Crop & Kettle. | planned |
| flint_knife | cnk:stone_knife (Stone Knife) | Both provide the basic pre-iron mineral knife tier. Reuse the existing CNK Stone Knife and its stats/repair material; preserve FD flint-and-stick crafting as an alternative route. | planned |
| fried_egg | cnk:fried_egg (Fried Egg) | Actual CNK native recipe files define Fried Egg on a baked-potato carrier. Reuse that item across all recipes; remove the earlier duplicate caused by overlooking native recipe outputs. | planned |
| fried_rice | cnk:egg_fried_rice (Egg Fried Rice) | Keep the existing rice, egg, and vegetable dish. | planned |
| golden_knife | cnk:golden_knife (Golden Knife) | Same item or dish already exists in Crop & Kettle. | planned |
| hamburger | cnk:hamburger (Hamburger) | Same item or dish already exists in Crop & Kettle. | planned |
| honey_glazed_ham | cnk:honey-glazed_ham (Honey-glazed Ham) | Reuse the existing dish despite the punctuation difference in its identifier. | planned |
| honey_glazed_ham_block | cnk:honey-glazed_ham (Honey-glazed Ham) | Extend the canonical dish with feast serving behavior; do not create a second ham item. | planned |
| hot_cocoa | cnk:hot_chocolate (Hot Chocolate) | Keep one hot chocolate drink and review the unique consumption effect separately. | planned |
| iron_knife | cnk:iron_knife (Iron Knife) | Same item or dish already exists in Crop & Kettle. | planned |
| milk_bottle | cnk:milk_bottle (Milk Bottle) | Same item or dish already exists in Crop & Kettle. | planned |
| minced_beef | cnk:beef_cutlets (Beef Cutlets) | Reuse the existing raw beef preparation instead of a second raw beef cut. | planned |
| mixed_salad | cnk:spring_salad (Spring Salad) | Use the existing leafy salad and retain its established preparation. | planned |
| mushroom_rice | cnk:mushroom_risotto (Mushroom Risotto) | Keep one mushroom and rice dish. | planned |
| mutton_chops | cnk:mutton_cutlets (Mutton Cutlets) | Reuse the existing raw mutton preparation; cooked chops remain distinct. | planned |
| mutton_wrap | cnk:gyro (Gyro) | Use the existing meat-filled bread wrap; keep the base identity and preparation. | planned |
| netherite_knife | cnk:netherite_knife (Netherite Knife) | Same item or dish already exists in Crop & Kettle. | planned |
| ratatouille | cnk:ratatouille (Ratatouille) | Same item or dish already exists in Crop & Kettle. | planned |
| raw_pasta | cnk:noodles (Noodles) | Both are the uncooked dough product made on the cutting board. | planned |
| rice | cnk:rice (Rice) | Same item or dish already exists in Crop & Kettle. | planned |
| roast_chicken | cnk:roast_dinner (Roast Dinner) | Use the existing chicken roast dinner and its established preparation. | planned |
| roast_chicken_block | cnk:roast_dinner (Roast Dinner) | Extend the canonical roast dinner with feast placement/servings when that system is ported. | planned |
| rotten_tomato | cnk:rotten_tomato (Rotten Tomato) | Same item or dish already exists in Crop & Kettle. | planned |
| salmon_roll | cnk:sushi (Sushi) | The existing sushi recipe accepts fish, rice, and kelp. | planned |
| salmon_slice | cnk:salmon_fillets (Salmon Fillets) | Reuse the existing raw salmon preparation; cooked slices remain distinct. | planned |
| shepherds_pie | cnk:shepherds_pie (Shepherds Pie) | Same item or dish already exists in Crop & Kettle. | planned |
| shepherds_pie_block | cnk:shepherds_pie (Shepherds Pie) | Extend the existing shepherd's pie with feast behavior rather than a duplicate pie. | planned |
| skillet | cnk:pan (Pan) | Add missing skillet behavior to the existing pan rather than creating a second pan. | planned |
| stove | cnk:stove (Stove) | Same item or dish already exists in Crop & Kettle. | planned |
| stuffed_pumpkin | cnk:stuffed_pumpkin (Stuffed Pumpkin) | Same item or dish already exists in Crop & Kettle. | planned |
| stuffed_pumpkin_block | cnk:stuffed_pumpkin (Stuffed Pumpkin) | Extend the existing stuffed pumpkin with feast behavior rather than a duplicate dish. | planned |
| sweet_berry_cheesecake | cnk:cheesecake (Cheesecake) | Keep the existing cheesecake; preserve portion mechanics as a separate feature. | planned |
| tomato | cnk:tomato (Tomato) | Same item or dish already exists in Crop & Kettle. | planned |
| tomato_seeds | cnk:tomato_seeds (Tomato Seeds) | Same item or dish already exists in Crop & Kettle. | planned |
| vegetable_soup | cnk:vegetable_soup (Vegetable Soup) | Same item or dish already exists in Crop & Kettle. | planned |
| wheat_dough | cnk:dough (Dough) | Reuse the existing wheat dough and its mixing-bowl progression. | planned |

## Reversed decisions

- FD Cooking Pot no longer maps to CNK Cooking Pot. The user explicitly requested a separate Camp Oven: original FD assets, six ingredient slots and dedicated book art; keep the original CNK station and its pages.
- Cabbage, cabbage leaves and cabbage seeds stay separate from lettuce and its seeds. A shared leafy-green recipe role does not establish item identity.
- Cabbage rolls stay separate from lettuce wraps; preserve the named plant and its preparation.
- Fried Egg uses the actual CNK native-recipe item. The earlier audit overlooked native JSON results; the duplicate FF egg is removed and old inventory copies migrate to CNK.

The skillet mapping now extends CNK's Pan; connected-player validation and client flipping/progress remain pending. Canonical item selections do not mark every associated source recipe or mechanic complete.

Cooked meat remains separate from raw prepared meat. Feast placement and servings remain explicit integration tasks even when their item maps to an existing dish.

All new crops must pass planting, growth, bonemeal, ordinary harvest, scythe bulk harvest/replant, immature-crop preservation, break cleanup, and per-player cookbook discovery checks.


## Implemented in 0.10.0-dev

- FD skillet cooking also uses the attached skillet on CNK stoves: all 16 FD/vanilla campfire routes, canonical outputs and source skillet durations. Original hopper input and finishing behavior stay in place. Cooking pots, panless stoves and ovens are excluded.
- FD Flint Knife maps to CNK Stone Knife. Four source knife crafting patterns produce canonical CNK tools, retaining their name, stats, durability and repair materials. Source ingredient unlock conditions remain intact. Flint crafting and butcher loot now use Stone Knife; no duplicate tool is added.


## Implemented in 0.14.0-dev

Whole Roast Chicken, Stuffed Pumpkin, Honey Glazed Ham, Shepherd's Pie, Gleaming Salad and Rice Roll Medley are now marked preparation states, separate from their canonical CNK single portions. Their original FD recipes produce one whole preparation, then source serving interactions produce the existing canonical dishes. Ordinary portions cannot be placed as whole feasts. Apple Pie, Sweet Berry Cheesecake and Pumpkin Pie keep their canonical item identities; Chocolate Pie retains its extension identity. All four use original FD four-bite/slice models and source knife/eating rules. Explicit serving-container remainders apply to portions served from these blocks without changing ordinary CNK meals. Full collision, comparator and world-light parity remains pending.


## Implemented in 0.14.4-dev

FD water dough produces the existing CNK Dough item. Preserve one occupied wheat slot, one or more water bucket slots, one-unit yield and every filled bucket with its components intact. Eight native slot-count variants represent one source recipe, grouped with egg dough. The source hidden always-known custom recipe is deliberately made visible in the native recipe book; no duplicate Craft of Cooking page is added.

## 0.14.5-dev — native recycling, container recovery and material acquisition

- Add original blast-furnace knife recycling with canonical CNK tools, source time/yield/XP and identity predicates.
- Restore four-milk-bottles plus bucket crafting with four glass-bottle remainders. Native cookbook exclusion now occurs before icon validation.
- Add axe-only bamboo-block stripping plus Straw on the canonical Cutting Board.
- Keep the entire mineshaft loot addition deferred: its source pool also requires Rope, whose placement and climbing behavior are not implemented.
- Existing CNK netherite knife upgrade remains canonical; no duplicate upgrade path added.

## 0.15.0-dev — complete cabinet family and furniture salvaging

- Add all eleven original FD cabinets with original opaque cube models/textures over native barrel storage. Preserve 27 slots, full collision and mining, horizontal facing, names, hopper/comparator access, native inventory persistence and contents scattering; convert native backing-block drops back to their cabinet identity.
- Enable eleven source cabinet crafting recipes and eleven full furniture-salvaging families. Preserve every source alternative and chance; refuse stored-item payloads.
- Follow source DataMaps: nine cabinet fuels burn for 300 ticks, crimson/warped are excluded. Correct Canvas to the source 400-tick fuel while retaining non-edible/non-compostable behavior. The earlier non-fuel claim was incorrect.
- Original textures and translations are unchanged. Native barrel particles, wood-specific block sounds and subtitles and a 0.2% display-shell expansion are documented client adaptations.

## 0.15.1-dev — cabinet light, native recipe craftability and local test-player repair

- Cabinet displays use adjacent ambient sky/block light instead of sampling darkness inside the native barrel. Keep original pixels, day/night lighting and world light emission.
- Native recipe-book craftability follows actual Paper ingredient predicates and quantities. Send corrected craftability only; retain source preview diagrams, groups, discovery and actual server recipes. Vanilla ingredient network requirements discard custom components and cannot distinguish shared carriers themselves.
- Theplatecrafter local test-player data retained block_break_speed base 100. The stopped-server installer restores that exact test boost to 1 with a backup and atomic replacement. Inventory, other attributes, effects and game mode remain intact; production worlds are unaffected.

## 0.15.2-dev — bowl recovery, explosive Pan challenge and station grouping

- Fix the nine-slot Mixing Bowl extension: removal previously handled only four slots and decremented the counter even when higher-index items remained. Recount/renumber real passengers before use and extend removal to all nine slots. Existing stuck bowls recover on their next interaction without losing item components.
- Keep Pan crafting. CNK Kitchen Confidential now requires provenance from its original explosive stove recipe, rather than possession of any Pan. Ordinary placement/break returns remain unmarked. Preserve existing completed progress and all source wording.
- Group native CNK/FD Cutting Board, Stove and four shared knife patterns by canonical output and recipe-book category. Keep the distinct Camp Oven separate from CNK Cooking Pot.

## 0.15.3-dev — whole-feast discovery and cookbook attribution

- Whole-feast discovery and toast icons now use their actual player-head carrier and exact custom identity. This fixes the whole Roast Dinner preparation and other whole feasts while preserving separate portions and existing discovery flags.
- Every extension recipe page identifies Farmstead Feast with a small version of the existing cookbook Pan drawing. The hover uses readable default text; the marker retains CNK's 9-pixel navigation advance. Original CNK page attribution stays intact.
- Recover oversized untagged ingredient passengers left by older invalid bowl counters. Restore their source scale, exclude the spoon, and remove by actual passenger index so even overfull legacy bowls can be emptied without losing item components. Normal capacity remains nine units.

## 0.16.0-dev — six crop crates and storage recipes

- Add original FD Carrot, Potato, Beetroot, Cabbage, Tomato and Onion Crates. All twelve packing/unpacking recipes retain the source nine-to-one ratio, exact canonical crop identities, unlock conditions and native recipe-book grouping. Vanilla-crate routes follow FD's enabled-by-default setting. No redundant cookbook pages.
- Placed crates use full native wood collision, mining and blast strength, with original cube models. Persistent display anchors retain identity/names through entity reload, piston pushes/pulls and breaking. Ordinary crates have no GUI or container inventory. Protect placement/break/piston cancellation; preserve source explosion survival and suppress crate burning.
- Native chiseled-bookshelf item carriers avoid accidental vanilla plank crafting and temporary village-workstation registration, and lose their container immediately on placement. Plank particles, a 0.2% display shell and backing-block influence on nearby fire spread remain documented client/environment adaptations.

## 0.16.1-dev — native 26.3 Shelf Mushroom compatibility

- Accept `minecraft:shelf_mushroom` in Any Mushroom across FD generic recipes, CNK's original pot counter and Camp Oven compatibility recipes. Keep recipes requiring a specific mushroom unchanged.
- Extend CNK's existing mushroom-as-vegetable convention to Shelf Mushroom, including mixing-bowl vegetable checks and shared FD ingredient resolution. Count distinct ingredient identities once and reserve separate units for overlapping mushroom/vegetable requirements.
- Shelf Mushroom pickup unlocks the original Any Mushroom and Any Vegetable cookbook flags without resetting existing discoveries. Retain the original Any Mushroom icon, title and rewards; reuse the native item without new pixels or prose.

## 0.17.0-dev — Rice Bags and Straw Bales

- Add all four source packing/unpacking recipes for Rice Bags and Straw Bales. Preserve nine-to-one conversion and canonical CNK rice/FSF Straw identities, source unlocks, names and original texture pixels. Native crafting-book routes add no redundant cookbook pages.
- Reuse the persistent storage-block lifecycle without changing existing crate keys. Rice Bags use source wool collision/mining; Straw Bales use native hay collision, axis placement, reduced fall damage and flammability, plus source 1000-tick item fuel. Use original vertical/horizontal models and restore the canonical item on drops and creative pick.
- Derive the clicked axis from the native placement context, including replaceable blocks and offhand use. Bind delayed break cleanup to the original display so a replacement block of a different storage kind keeps its identity.
- Native backing particles, the 0.2% display shell and Rice Bag neighboring fire-spread influence remain documented adaptations. Rendered acceptance remains separate from native tests.


## Implemented in 0.18.0-dev

- FD composting chances now apply to implemented canonical foods, seeds, crops and materials. Native 26.3 providers preserve source probabilities, guaranteed first layers, hopper support and bone-meal output. Existing inventory copies refresh only their compostable component; names, counts, lore and other data remain intact. Canonical CNK foods stay canonical; unimplemented wild plants and colonies remain deferred.
- Whole-food placement now respects native composter interaction, with sneak-use retaining explicit placement. Native crafter test outputs are captured in barrels so item motion cannot cause false missing-output failures.


## Implemented in 0.19.0-dev

- Completed FD Netherite Knife smithing through the existing CNK/vanilla template, Diamond Knife and Netherite Ingot route. Convert the native result slot to canonical CNK Netherite Knife stats immediately, retaining damage, enchantments, custom names/lore, repair cost and unrelated custom data. Replace only the obsolete diamond tier flag. Ordinary sword/axe upgrades and armor trims remain native. No duplicate knife, recipe or nonfood cookbook page.


## Implemented in 0.20.0-dev

- Added FD full-block Tatami: original two-Canvas/two-Straw recipe yields two, original single/even/odd models and all twelve facing/pairing states, source 400-tick fuel, native wool collision/mining, persistent pairing and named drops/picks. Sneak-placement keeps blocks unpaired; breaking or separating a partner clears pairing. Reuse existing full-block anchors without changing old crate keys. Native backing particles/fire influence and display shell remain adaptations. Thin mats and their reclaiming routes remain pending.


## Implemented in 0.21.0-dev

- Native farmer pools now include FD onion and cabbage purchases; wandering traders gain the four source seed/ingredient offers. Keep original FD prices, uses, XP and 0.05 discounts for added offers. Retain existing canonical CNK rice/tomato novice trades at 12 crops per emerald instead of adding duplicate FD 20/26-crop offers. Original vanilla/CNK pool entries and saved offers remain intact.
- Normalize known farmer crop input components on merchant open. The original CNK rice offer required obsolete medium composting, rejecting rice updated to FD low composting. Preserve all offer progress/prices/outputs and match canonical carrier, model and item name while allowing custom names and changing food/compost data. No new cookbook prose or art.


## Implemented in 0.22.0-dev

- Added FD animal-food interactions and temptation for canonical crop/seeds and raw fish cuts. Chickens/parrots accept cabbage seeds, tomato seeds and rice; pigs accept whole cabbage and tomatoes; rabbits accept whole cabbage; cats accept canonical raw cod/salmon fillets. Retain native goals, breeding/growth, tame/heal behavior, chances, cooldowns, ownership and event cancellation. Native accepted-food bridging restores canonical hand components/counts after the interaction; cooked cuts, cabbage leaves and unrelated foods stay excluded. No duplicate items or book art. The native temptation predicate hook is tested against Paper 26.3 and must be revalidated on a version migration.

## Implemented in 0.23.0-dev

- Connected six source FD milestones: campfires, Camp Oven placement, placed Pan, completed cutting, rice planting and the original nineteen-crop planting checklist. Native successful placement events retain the source block predicates; vanilla advancement triggers precede Paper cancellation rollback, so award only after protection; custom crop callbacks award only their matching criterion after a successful player placement. Replanting callbacks running as crop entities do not award player progress. Preserve source wording, requirements, frames, rewards and parent chains, and use the actual Camp Oven icon. No new cookbook art or prose.
- Headless fixture now waits for the forced chunk to reach entity-ticking status before powering crafters; the previous twenty-tick delay raced cold chunk loading. Rechecked the full 1,352-assertion suite from a fresh world.

## Implemented in 0.24.0-dev

- Added FD food-serving crafting for portable Camp Ovens: one filled oven plus its saved serving container returns one unchanged meal and the original oven with one fewer serving. Native remainder processing handles ordinary crafting, shift crafting and automatic crafters; no recipe-display/cookbook duplication. New Camp Ovens use FD maximum stack size one; existing legacy stacks/counts are preserved. Invalid/malformed meal data never produces a crafting result. Names, texture profiles, meal components and unrelated saved data are retained.
- Headless runs now use separate disposable universes, keeping prior scheduled ticks and redstone fixtures out of subsequent checks. Persistent player test worlds are unaffected.

## Implemented in 0.25.0-dev

- Added source Rice Panicles and six-facing Rice Bales, crafting/cutting processing, nine-unit packing/unpacking and the complete Hay Block/Rice Bale Horse Feed alternative. Mature bare-hand canonical rice harvests retain unthreshed panicles; knives/scythes retain direct grain plus Straw. Preserve CNK seed drops and 3..5 mature yield as an explicit canonical-crop adaptation; source FD upper rice produces one. Reuse original textures/models/names, canonical raw rice, water and replant lifecycle. Native Paper validation covers all recipe alternatives, six-face placement/rotation, owner-specific unload/reload and named drops.


## 0.26.0-dev soil and mushroom colonies

- Import original Organic Compost, Rich Soil, Rich Soil Farmland and both mushroom-colony assets, translations and applicable recipes. Preserve original compost activator/exclusion tags and environmental chance formula, eight compost stages and comparator signals 8 through 1.
- Sample owned positions by section at the world's random-tick speed in entity-ticking chunks. Rich Farmland retains its dry tilled state, hydrates from the original water area or rain, resists trampling, and boosts native or canonical crops without consuming a player's bone meal. Reject native grass spread and shovel-path conversion. Farmland drops Rich Soil and metadata survives soil transitions.
- Rich Soil converts planted red/brown mushrooms into their distinct age-zero colonies. Keep ages 0 through 3, source growth and bonemeal increments, live shears/knife harvests with native durability, source break yields, mature shears block drops, ground/light rules and non-colliding hitboxes. Suppress backing mushroom spread and mature bonemeal huge-mushroom behavior. Add both knife cutting routes and composting chances.
- Native placement, harvest, comparator, moisture, tool, return and conservation probes passed in Paper; headless assertions also passed. Full-client acceptance is separate. Organic Compost uses a barrel for its comparator: native mining strength, sounds/particles, fire/blast and blocked piston behavior remain adaptations requiring further work, not source parity. Internal inventory markers cannot be opened, extracted or dropped; remove native fisherman workstation registration.
- Headless crafter fixtures now wait for a powered repeater witness before issuing their pulse, so startup loading cannot silently skip scheduled block ticks. Completion remains tied to the final timed assertions.


## 0.27.0-dev wild plants and flower interactions

- Implement all eight original wild plants with source names, models, textures and native migrated loot. Preserve shears, Fortune, rare produce/seed pools, dyes and explosion modifiers. Source wild-rice breaking gives plantable canonical CNK rice seeds; cutting keeps culinary rice and the original Straw chance. Paired waterlogged rice cleans up both halves without duplicate drops and preserves source water.
- Preserve dirt/sand placement restrictions, source bonemeal success and spread limits, 32-attempt Sandy Shrub patches, Rich Soil boosting, source-sized non-colliding interaction surfaces, protection callbacks and canonical named self-drops. Hide only owned backing plants, including colonies and both Rice halves; ordinary world plants remain visible. Native packet masks and real client rendering remain separate validation concerns.
- Add seven canonical cutting routes and full multi-output hover disclosure. Move cabbage initialization before consumers that require its seeds/icons. Secondary vanilla outputs need discovery and translated hover names rather than fabricated new item artwork. Beetroot Seeds use unchanged 26.3 client pixels with pinned provenance.
- Native 26.3 suspicious-stew recipes accept any two mushrooms, including Shelf Mushroom; six wild flowers retain FD's original distinct effects and durations and join the existing vanilla stew recipe-book group. Discovery follows obtaining the flower. Preserve the same effects in brown-mooshroom feeding/milking, and native bee temptation/feeding; native proxies retain consumption, feedback, cooldowns and protection events.
- Keep the exact NeoForge 21.1.219 common biome-tag membership referenced by the original source. The custom patch population implementation is prepared but not enabled or claimed as survival generation in this checkpoint. Paper passed 6429 assertions, headless passed 1432, source/asset checks passed 115. Full rendered acceptance and generation/village acquisition remain pending.


## 0.28.0-dev native wild generation

- All nine source wild patches use original biome/temperature filters, rarity, attempt geometry, ordered floor/primary/secondary passes and source colony ages through bounded Paper population. Real asynchronous ProtoChunk population, entity serialization/loading and actual scheduler-driven compost maturation passed. This runs after native decoration; cross-version random-stream/feature ordering is an explicit platform adaptation.
- Installed the matched checkpoint after 7115 Paper, 1432 headless and 116 source/asset assertions. No user world or player data was replaced.

## 0.29.0-dev original village structures and crops

- Preserve all five original compost-pile templates, rigid projection and house-pool weights (plains5, snowy3, savanna4, desert3, taiga4). Retain native 26.3 pool elements; convert only source custom-block palette entries into functional carriers plus persisted initialization markers. Original geometry, jigsaws, compost stages, soil moisture and crop positions remain unchanged.
- Append source ordered first-match farm replacement rules to native processor lists. Initialize canonical onion/cabbage/tomato crops with their real growth, harvest and interaction functions. Install at STARTUP before initial-world generation, reinstall idempotently on datapack reload, and restore original processor lists on disable. Native template data fixing and all four rotations, all five pool weights, 1500 source random-draw cases and crop-marker finalization passed.
- Passed9099Paper/1432headless/118source/asset checks. Original pixels and wording retained; no new illustration or player prose. Existing chunks are preserved; new villages/patches require newly generated terrain. Rendered client, multiplayer and other remaining core systems are still pending.


## 0.30.0-dev Canvas Rug and Tatami mats

- Add original Canvas Rug and full/half Tatami mat assets, names, all six source crafting/reclaiming recipes and source 200/200/100-tick fuels. Reuse the existing owned-block persistence/identity layer. Full mats place two correctly oriented parts only after validating both supports and replacement space; invoke protected multi-place handling and roll back refusal without consuming items.
- Either half breaks into one named canonical full mat; support loss cleans up its partner once. Half mats face opposite the placer. Canvas Rugs retain the source ability to float. Existing crate/crop handlers skip mat-specific placement/drops; unrelated vanilla carpets retain their native behavior.
- Passed9268Paper and119source/asset checks. Native carpet collision is 1/16 block rather than the source mat2/16; carrier mining, sounds/particles and piston response are explicit adaptations. Original artwork and geometry are unchanged. Native player probes covered rotations, named single drops, both halves, blocked/protected placement, protected breaking, support loss and creative behavior; rendered-client acceptance remains pending.


## 0.31.0-dev wooden and bamboo baskets

- Both source basket identities use original geometry, six-direction rotations, textures, names, source 300-tick fuel and native crafting. Their axe-cutting recipes reclaim one Canvas and the original Stick/Bamboo output; material cutting now has84source routes.
- Retain27real native chest slots and comparator/hopper integration. Source collection boxes cover the basket cell and the adjacent facing cell; preserve slot-order insertion, partial remainders, redstone locking and eight loaded-tick cooldown. Persist orientation, cooldown and original named item on the owned root. Empty hopper insertion sets the same source cooldown.
- Real waterlogging survives placement and restores the water source on break. Keep basket storage separate from adjacent native chests; open through the native InventoryOpen protection path even beneath a solid block. Protected breaks preserve contents; successful breaks scatter contents once and return one named canonical basket. Only owned backing blocks are packet-masked; original hollow artwork has an interaction surface.
- Passed9430Paper/1447headless/120source-asset checks, covering all six faces, both basket types, collection bounds, cooldown, slot order, partial conservation, protected pickup/breaking, blocked-top opening, waterlogging, chest isolation, real hopper input/output and comparator output. Native chest collision/mining/sounds and entity-hit instant breaking are explicit architecture adaptations; connected-client acceptance is pending.

## 0.32.0-dev — Canvas Signs

All 34 original canvas sign recipes and dye variants, including hanging signs. Original source polygons/UVs/textures; native editing, dye, glowing ink, wax, waterlogging, named drops and control-pick data retention. Native editor background/text offset and break particles remain platform adaptations. Passed 14,289 Paper assertions, 1,553 headless assertions and 122 source/asset tests. Installed matching artifacts in the persistent local test server.

## 0.33.0-dev — Backstabbing and piston drops

Added original Backstabbing enchantment costs/levels/translations, native knife/book enchanting offers, native anvil compatibility and exact book-combination pricing, original normalized rear cone, damage multipliers and critical sound. Canonical CNK knife components distinguish knives from ordinary sword carriers in table/anvil/combat paths. Fixed shared piston anchor handling to retain BREAK-carrier identities until actual destruction, preserve source wild-plant/colony loot, and defer movement until protection checks settle. Passed 14,833 Paper assertions, 1,553 headless assertions and 122 source/asset tests. Matching bundle installed in persistent test server. Source rope module is prepared but unwired.

## 0.34.0-dev — Rope family and final core recipe definitions

Added all five original rope-family recipes, original multipart source assets, downward/directional spooling, inventory-safe/protected reeling, native bell pulls, source connection rules, rope fences/gates/leads, redstone/open sounds, water handling and safety-net bounce/sneak behavior. All 304 core source recipes now have matching passed native implementation evidence; 29 optional loader-mod integrations remain inapplicable without their respective mods. This is recipe coverage, not a claim that the overall port is finished.

Passed 15,267 Paper assertions, 1,557 headless assertions and 122 source/asset tests. Matched artifacts installed in the persistent test server. Platform adaptations: wet-rope native ladder collision/client water mask; wider native fence/gate collision; net slab top8/16 vs source9/16/closed underside and protected piston refusal; native mining/break sounds and post-tick bounce prediction. Original visuals/interaction plane retained. Tomato climbing/discovery/advancements and full-source/client audit remain next.

## 0.35.0-dev — Canonical FD tomato growth and final source milestones

Upgraded the existing CNK tomato crop/seeds to original FD budding/fruiting artwork and source section-random growth, bonemeal, ripe harvest, Fortune drops and rope climbing. Retained canonical identities, stages0..7, scythes/bulk/automatic replanting/immature protection. Hanging crops preserve and restore named original rope; if a new solid block occupies the old cell, return that rope as an item instead of overwriting player work. Current source permits three consecutive hanging sections above its distinct base block. Source NeoForge21.1.219 fertility/default soil semantics checked from pinned sources/userdev JARs.

Implemented all21 original main FD advancement nodes, including accepted canonical rotten-tomato projectile hits on raiders and successful rope harvest callbacks. Canonical secret very-rotten behavior remains; base projectile health damage matches FD0, including blazes. CNK projectile artwork/splat presentation remains canonical. Fixed shared empty-hand item-identity lookup; runtime verification now fails on unhandled companion event/task exceptions.

Passed15,416 Paper assertions with zero companion runtime errors,1,557 headless assertions and122 source/asset tests. Native tests include32bonemeal cases, original growth/row penalties, whole trellis/height rules, propagation, source yields, named rope restoration, actual dispenser consumption/protection, scythe behavior, actual native thrown projectile collision/protection/zero damage. Matching artifacts installed. Full source audit, automation and rendered acceptance remain in progress.

## Implemented and installed in 0.36.0-dev

- Canonical Cutting Board stores one actual stack and merges matching player inputs to capacity; each cut processes one unit. Full named stack removal/break and safe legacy single-unit recovery are shared. Creative insertion and source carved-tool pose are supported.
- Native hoppers discover a transient nonpersistent container endpoint; the original display remains authoritative saved storage. Actual insertion/extraction and protection cancellation preserve counts and components.
- Native dispensers keep their selected tool, share every canonical/material cutting route, apply actual tool Fortune and wear once only on success. Wrong tools and empty boards do not eject items.
- Backstabbing generation filters preserve canonical knives/books, other enchantments and names while excluding ordinary sword carriers. Invalid automatic selections are removed rather than re-rolling source enchantment RNG.
- Passed 15,466 actual Paper assertions, 1,557 headless assertions and 122 source/asset tests; matching three-artifact bundle installed. Connected-client review of the newly added board mechanics remains pending.

## Implemented and installed in 0.37.0-dev

- Camp Oven now exposes its existing authoritative inventory through the shared transient native hopper endpoint. Removed direct plugin transfer loop; native cooldowns, item conservation and InventoryMoveItemEvent protection apply. Top accesses six ingredients; other sides insert serving containers and extract served output, matching FD source handlers.
- Recipe coverage classifies the 29 explicit Create/Immersive Engineering/Silent Gear mod-loaded source recipes as optional integrations absent on Paper. All 304 applicable core recipes are validated; this does not imply complete feature/client parity.
- Passed 15,799 Paper assertions, 1,557 headless assertions and 123 source/asset checks, all with matching artifact hashes. Installed matching bundle in the persistent local test server.

## Implemented and installed in 0.38.0-dev

- Source comparator inventory fullness for Cutting Board and all nine Camp Oven slots, including its internal meal buffer; source remaining-serving strengths for whole feasts and pies.
- Native comparator outputs retain compare/subtract mode, native side inputs, one-solid-block conduction and two-tick update scheduling. Standard power-change protection remains effective; native carrier refresh cannot erase a virtual source signal. Removal/unload restores ordinary behavior. Display-only inventory changes are sampled by the existing station lifecycle.
- Actual native strengths0..15, modes, cancellation, conduction, source removal, real scheduled delay and real station/dish provider values passed. Matching installed bundle passed15,906 Paper/1,557 headless/123 source-asset assertions with zero companion errors.

## Applicable core completion in 0.41.0-dev

- 0.39 adds canonical farmer harvesting, planting and bonemeal through native work schedules, crop identities and protection.
- 0.40 adds source pumpkin/candle-cake interactions, reduced knife knockback, native soup stacks/Rabbit Stew values and rich-soil tree retention.
- 0.41 adds source pot handle, portable meal tooltip/blue fill bar, per-recipe XP orbs, exact saved-item picks, cabinet control-copy and shared native Interaction pick handling. Board endpoint creation/removal is deferred outside chunk entity-section callbacks.
- All 304 applicable core source recipes and 101 source behavior classes are accounted for. The 29 loader-dependent recipes and client/carrier differences remain explicit applicability/adaptation entries.
- Matching final evidence: 17,297 Paper assertions, 1,557 headless assertions and 126 source/asset tests. Connected-client cooking, handle/tray, portable tooltip/bar/pick, restart and chunk-travel checks passed without companion errors. Matching artifacts are installed in the preserved local test server.
- The launcher resolves its Paper path before entering the server directory. The installer rejects stale/failed artifact evidence; compiler output is cleaned so removed classes cannot survive in the jar.
# Trails & Tales Delight — 0.43.0

- Cheese Slice and Curd Block use canonical CNK Cheese. The six-input curd recipe produces cheese directly; no separate aging mechanic is necessary. Cheese Wheel remains a four-piece preparation, conserving four pieces when cut.
- Pitcher Plant uses the vanilla plant. Cutting consumes it for Pitcher Taro; returning the same merged plant would create unlimited taro.
- Pottery Bowl, Pottery Cooking Pot, Mud Stove and both knives use the existing bowl, Camp Oven, CNK stove and iron knife. Cosmetic variants and combat-stat variants add no required cooking capability.
- Storage crates and optional mod compatibility are excluded under the new cooking-focused scope. The optional Comfort buff is excluded; vanilla effects and existing Nourishment remain.
- Source recipes absent from the supplied repository were explicitly authorized by the user. Each added recipe records source versus authored provenance in `reports/food-integrations.json` under `trails_tales`.
- Retained English FD dishes become Rustic Shepherd's Pie and Harvest Stuffed Pumpkin, including their whole preparation states. CNK names, IDs, saves and discovery flags remain intact.


## Nether’s Delight cooking scope

Eight cosmetic station/machete identities reuse the existing stove, furnace, smoker, blast furnace and four canonical knives. Seventeen distinct culinary identities remain separate. Eight optional decorative/cultivation/explosive-plant identities are excluded; source bartering and vanilla fungi preserve all cooking acquisition paths. Every mapping, source recipe and exclusion is in `reports/food-integrations.json` (`nethers_delight`) and NETHERS-DELIGHT.md. Source loot and food properties are preserved with the documented single-block feast/artwork adaptation.

## More Delight cooking scope

The two source knives reuse canonical CNK knives. All 31 base foods retain distinct source names and properties. Three conditional foods and 17 recipes for optional mods are excluded. The supplied Farmer’s Delight bacon-sandwich override becomes an additional bread-slice/toast recipe for canonical BLT, preserving its existing routes. Source bread-slice tags include toast. All dispositions and recipes are recorded in MORE-DELIGHT.md and reports/food-integrations.json.

## End’s Delight cooking scope

End Stove reuses CNK’s stove. End Stone/Purpur knives reuse the stone knife; Dragon Egg Shell/Dragon Tooth knives reuse diamond/netherite knives. Their combat upgrades are outside cooking scope. All 57 retained identities have unique English names against the existing manifest. The Chorus Fruit Crate, seven redundant tool/station/crate recipes, optional teleports/combat/Comfort and a duplicate advancement tree are excluded. Source hunting and End-highlands succulent patches keep the cooking acquisition graph complete. All item/recipe dispositions and source-model adaptations: ENDS-DELIGHT.md and reports/food-integrations.json (`ends_delight`).

## Barbeque’s Delight cooking scope

The source Grill and Ingredients Basin reuse the existing Pan/stove/campfire and Mixing Bowl. The storage Tray and six optional seasonings are excluded. All 24 food names are distinct from existing English items; all 23 food preparations retain source quantities and ingredient alternatives. One authored campfire reheating route makes Burnt Skewer obtainable without a new timed-burning mechanic. Source properties, dynamic-effect exclusions, original texture preservation and recipe dispositions are recorded in BARBEQUES-DELIGHT.md. The 0.47 explicit Propelplant request expands the earlier Nether’s Delight acquisition scope; its original explosion behavior remains excluded.

## CNK 1.4 / Minecraft 26.3 compatibility

The selected base is official CNK v1.4 (1.4.0), commit d8eb433fa1e3fffb796530e64d90e1ce1d522aeb; config/cnk-source.json pins both release archive hashes. Original supplied repositories remain unchanged. The seed grid uses the public front addon hook on page 4 and independently resolves nineteen discoveries. Custom layouts follow the current CNK page chrome; interchangeable eggs keep the normal Egg representative while retaining the expanded accepted variants. Discovery callbacks use UUID keys through one FSF adapter and retain upstream numeric-key migration. FSF owns Fortune slot readers removed upstream, guards empty-hand Fortune, and forwards saved Ginger Beer callbacks. This introduces no new canonical identity merge.

The 0.51.1 companion also batches native recipe registration and cleanup after a confirmed production reload stall. Public batch APIs, native remainder replacement and portable serving publish once in a main-thread scope; failed actions restore the old recipe map. Exact validation and measured versus inferred evidence: RELOAD-PERFORMANCE.md and the 0.51.1 private receipt. No production deployment or public publishing.
