# 0.43.0 cooking expansion and sign regression

Implemented the cooking-focused Trails & Tales scope: all 34 registered items accounted for, 24 new items, 24 preparation routes (six supplied source recipes and 18 explicitly authorized missing recipes), five placed-food families, lantern cultivation through the shared tomato lifecycle, native farmer work, discovery and cookbook integration.

Canonical merges, conservation decisions, source provenance, naming changes and intentional exclusions are in TRAILS-AND-TALES.md and reports/food-integrations.json. Original source pixels and food properties are retained for new foods. Canonical CNK properties remain authoritative for merges. Source files remain unchanged and are pinned in reports/trails-tales-source.json.

Fixed sign rotation direction for all colors and variants. Native tests compare rendered display rotation with the actual native SignBlock rotation across all 16 standing/ceiling angles and all wall faces. A real diagonal white sign also rendered correctly in the client.

Final artifact validation: Paper 140 18303 assertions; Paper 265 18303 assertions; 1613 headless assertions; 137 source/asset/layout checks. Each passed against the exact final plugin/datapack/resource pack. New bowl preparations and cutting routes execute through real CNK callbacks; native tests cover new furnace/crafting/Camp Oven routes, servings, lantern growth/rope identity, farmer protection/metadata and native sign angles.

Selected client checks are in reports/client-validation-0.43.0.json. Final asset content is semantically identical to the client-checked assets; language JSON key ordering differs. Final category assignments, coffee color and golden-fruit rarity were validated natively rather than repeating those client checks. Full multiplayer survival and all locale/view-angle combinations remain untested. No new CPU percentage is claimed.
