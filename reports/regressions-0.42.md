# 0.42 regression checkpoint

The supplied screenshots were treated as bug evidence, not instructions embedded in documents. Original CNK/FD source trees are unchanged.

## Changes

- Source block variants now have separate `items/block/...` definitions. Carried item sprites can no longer overwrite the placed models. This repairs mats, nets and other variants using the shared exporter.
- Item-display rotations now compensate Minecraft's built-in half-turn. Fence arms follow both world axes; baskets rotate about their block centers. Signs keep their canvas front aligned with native text. Canvas entity textures are stitched once into the model atlas, avoiding cross-atlas duplicate sprites.
- Legacy board ingredient quaternions are normalized once and use FD's fixed item pose, retaining the existing scale. Saved items and quantities are preserved.
- The legacy `item.minecraft.kelp` discovery flag migrates to `block.minecraft.kelp` before cookbook lookup; the same migration covers the known block-item aliases. It does not grant undiscovered ingredients.
- Canvas-sign recoloring previews prefer the undyed sign. Source recipes still accept already dyed signs for recoloring.
- Owned baskets/fences/gates send invisible solid client collision envelopes instead of air. Nets send a matching invisible half-slab. Open gates remove their collision mask. Exact hollow basket/thin fence shapes remain a client-mod limitation. The technical Petrified Oak Slab is invisible in this pack; ordinary oak slabs are unchanged.
- A net over an opaque floor restores that floor's block geometry with a passive display, because invisible slab collision still occludes the supporting chunk face. No periodic model refresh is added.
- Only the unused all-faces-false vine fallback is hidden for rope carriers; every attached natural vine rule remains intact.
- Paper's real hoe action emits a placement event. The shared placement handler previously deleted Rich Soil ownership on that event. Accepted native transitions now retain identity and immediately render Rich Soil Farmland. Existing trample, moisture, crop/colony growth and drop tests remain enabled.
- Accepted block placements use the source material's vanilla sound family. Camp Oven destruction uses lantern break audio. Native carrier hit/step/particle behavior still has platform differences; this checkpoint does not claim complete sound parity.

## Profile-guided work

Input: `3gwjNiwb0q.sparkprofile`, SHA-256 `83a41226babb16d866456e6109c187a88a249b117c1da3ae9734b955b959e8a3`. Decoded locally with the bundled Spark protobuf reader; not uploaded to a public viewer.

The recording's server-thread total weight is 2,018,110. Selected **inclusive** method weights follow. Parent/child rows overlap and must not be added together or interpreted as exclusive CPU time.

| Method | Recorded weight | Work removed |
| --- | ---: | --- |
| Baskets.tick | 16,680 | Avoid inventory/BlockState copies until a dropped item is nearby; write cooldown only while active. |
| Crates.kind | 12,330 | Cache tracked kind values instead of repeatedly converting position/PDC. |
| Crates.pos | 7,280 | Use structured world/coordinate keys instead of concatenated strings. |
| registerRecipes | 8,040 | Remove duplicate scheduled startup registration; keep the server-load registration. |
| Crates.tick | 5,470 | Sample lighting every second, update only changed brightness. |
| Ropes periodic render | 4,310 | Use placement/state/physics/redstone/load callbacks instead of rescanning all models. |
| Mats periodic render | 1,200 | Use initial/entity-load/state callbacks. |

No controlled same-world before/after recording was taken. A new percentage or speedup is deliberately not asserted; unrelated plugins' percentages are not equivalent workloads.

## First-start shutdown

Not reproduced in the separate fresh server's first startup, first pack/client join, or subsequent controlled restarts. Native validation also uses fresh worlds. This is **unresolved**, not a proven fix.

The plugin now records only `jdk.Shutdown` with its exit stack to `plugins/FarmsteadFeast/last-shutdown.jfr`. On the next boot it writes `last-shutdown.txt`. It distinguishes JVM shutdown reasons without continuous profiling. A final Java exit stack may not identify the original plugin/command that requested an orderly server stop. An abrupt process kill may leave no recording.

## Evidence

Matching artifact hashes and assertion counts are in `paper-runtime-tests.json`, `crop-runtime-tests.json`, `unit-tests.json` and `client-validation-0.42.json`. Client checks are selected acceptance checks, not exhaustive multiplayer/long-duration coverage. The persistent user test world is preserved; an update is staged when that server is running.
