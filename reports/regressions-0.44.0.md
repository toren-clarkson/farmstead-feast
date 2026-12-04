# 0.44.0 cooking port and regression checkpoint

Completed Nether’s Delight’s agreed cooking scope: 17 new items, 12 source preparations, exact cooking quantities/times/XP, source hunting and bartering acquisition, food properties/effects and all 11 stuffed-hoglin preparation/serving stages. All 33 source item registrations have an implementation, merge or explicit optional exclusion. See NETHERS-DELIGHT.md and the source snapshot report. No optional combat, decoration, explosive-plant or redundant station engine was added.

Fixed Fizz’s missing entity atlas source, Pink Petals/Rice Panicle and Canvas/Stone Knife glyph collisions, culinary cookbook tabs and remaining internal trigger/function success messages (including admin wrappers). Ordinary chat, unrelated commands and failures remain visible. Dried Cherry Petals retain the existing native recipe; no extra hint/page was added.

Fixed expansion pot callers to supply their serving container, and the shared serving helper to remove an exhausted entity without writing an invalid zero-count stack. Serving vessels are registered with the shared runtime matcher; Magma Gelatin requires lava to serve and returns an empty bucket when eaten. Original pot tests exercise the new recipes plus the existing tea/coffee routes.

Idle ovens no longer serialize and dirty chunks repeatedly. The native 100-save probe took 38.85 ms before and 10.23 ms on the final Paper-140 run; Paper-265 results are recorded separately in performance-0.44.0.json. This is a controlled operation measurement, not an overall server CPU percentage. Board synchronization and recipe-book inventory conversion also skip redundant work.

Final validation: Paper 140 18607 checks; Paper 265 18608 checks; 1661 real headless command/codec assertions; 143 source/asset/layout tests. Reports match the exact final plugin and pack hashes. Native coverage includes hunting/bartering, containers, recipe identity/yields, effects, knife steps, servings, persistence, discovery and internal feedback. Deliberately failing native probes now use --diagnostic and cannot replace release evidence.

The actual Start Test Server.cmd installed the matched artifacts, loaded FarmsteadFeast 0.44.0-dev, registered 180 native recipes and reached Done on the persistent test world; the verification server was then stopped cleanly.

Client rendering and real multiplayer soak testing were not repeated for 0.44. Source pixels, atlas inputs, glyph uniqueness and native behavior were checked. The hoglin’s two-part source artwork is intentionally scaled into the existing single-block feast footprint; native carrier geometry differs from the mod. Optional Comfort and nonculinary exclusions remain documented. No overall CPU/FPS reduction is claimed.
