# 0.42.1 follow-up regressions

## Baskets

Both basket types now always face up and collect from above, as requested. Saved sideways/downward basket displays normalize when loaded without replacing the chest or its inventory. All six player look directions and legacy saved orientations have native regression coverage.

## Rope fence and gate targeting

The user chose to retain rope artwork with the existing conservative client collision envelope. An unmodified client cannot give an invisible custom block the exact native fence shape without a registered client block or visible vanilla fence geometry.

The interaction entity previously started at the middle of the block, missing the lower half, while server hit validation used the thin source geometry despite the broader client collider. The target now starts at the block bottom, covers the whole 1.5-block envelope, and slightly precedes the invisible collision surface so mouse actions select the interaction. Visual model transforms preserve the source model positions. Reach and ordinary native protection events remain in use.

The orphan upper slab was a packet-order bug: removal sent the upper air-restoration packet while the old mask was still published. The outbound filter could rewrite air back into the slab. Removal now clears and publishes every mask first, then restores both real block states using loaded-only reads. Existing stale client predictions clear on chunk reload/reconnect.

## Entity removal error

Both supplied logs show the same call chain on Paper 26.3 build 265: `CuttingBoards.removed` → `ComparatorSources.remove` → native neighbor updates → synchronous neighbor chunk loading while Paper is changing entity/chunk status.

The shared comparator removal path now changes only memory during callbacks. Its existing tick scans already loaded comparator neighbors afterward; it does not issue broad native neighbor updates or force neighbor chunks to load. This also covers Camp Oven and feast unload callers. Native regressions cover a source at a chunk corner next to an unloaded chunk, deferred restoration, and unloading an actual world with a live corner-board endpoint.

## Supplied Spark recording

`qlQ2b1orQu.sparkprofile`, SHA-256 `a04b2c9afc03d355bf795d9036e5dda5134b10bfad21d7fd55f63e93b72a88a3`, was decoded locally using Spark's bundled protobuf classes. Server-thread total recorded weight: 651,070.

| Method | Inclusive sample weight |
| --- | ---: |
| Ropes.bounce | 10,790 |
| Baskets.tick | 6,350 |
| CuttingBoards tick callback | 5,390 |
| Crates.tick | 5,270 |
| Crates.anchors | 5,070 |
| BoardContainer.sync | 4,960 |

These overlapping inclusive values must not be added as exclusive CPU time. They are not a controlled comparison to the earlier recording.

Net scans now filter display/interaction entities in the native spatial query before creating Bukkit wrappers. Floor displays and nearby decorative entities no longer become Bukkit query results. Per-tick physical-entity tracking, item/mob/player bounce, sneaking suppression and fall protection are preserved. No new total CPU percentage is claimed.

## Validation and limits

Exact JAR and pack hashes are recorded in `paper-runtime-tests.json`, `paper-runtime-tests-265.json`, `unit-tests.json` and `client-validation-0.42.1.json`. The datapack and resource-pack payloads are unchanged from 0.42; this is a companion-plugin patch. World and inventory data are preserved. Original CNK/FD source trees remain unchanged.

Collision envelopes remain broader than native fence shapes, as selected by the user. First-start shutdown from the earlier report remains a separate unreproduced issue with shutdown-only diagnostics. A controlled post-change CPU comparison and exhaustive multiplayer soak are not claimed.
