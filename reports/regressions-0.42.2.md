# Advancement churn and single-item cutting boards

The companion's existing outbound connection handler now retains CNK's internal cooldown-family advancement definitions once per client connection. Repeated removal/re-addition and progress changes for that internal family are filtered; empty updates produced by this filtering are not sent. Reset packets clear the cache and remain valid. Unrelated advancement definitions, removals, progress and packet flags are preserved. Server-side criteria, seed cooldowns, rewards and discovery are unchanged. Legitimate recipe/challenge advancements are not deleted.

Cutting boards accept one physical item from player hands or hoppers. A second matching input cannot merge into the occupied slot. Existing marked physical stacks normalize to one item and return surplus as world drops, retaining item metadata; legacy unmarked CNK visual-only copied counts still represent just one charged input. Empty-hand removal and breaking retain the existing conservation rules.

Knife processing now uses left-click via the protected attack event; right-click with a knife on an occupied board is canceled. Axe right-click retains the existing CNK/material cutting route, stripping one log and producing Tree Bark. Dispenser recipes remain available and process one unit per pulse. Native regression checks cover seed packet churn, player stack conservation, occupied-board rejection, creative insertion, knife click semantics, axe stripping/bark, hopper insertion/extraction/protection and the existing recipe suite.

This is a companion-only patch; datapack and resource-pack payloads are unchanged. Original source repositories and user inventories/world files are preserved. Surplus from previously stacked boards appears as collectible item drops near the board.

Exact validation hashes and counts are in the native and source/asset reports. A live rendered-client frame-time comparison was not performed; suppression of repeated internal packets is verified natively rather than claiming a measured FPS improvement.
