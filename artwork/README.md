# Cookbook station artwork

The user requested generated illustrations instead of enlarged item sprites or block-face textures.

`source/station-atlas.png` is the generated two-station atlas. The visual references were Crop & Kettle's original cooking-pot, cutting-board and mixing-bowl book illustrations, plus the user's screenshots identifying the unsuitable old station art.

`stations/pan.png` and `stations/crafting_table.png` are dedicated transparent 64×64 book illustrations. `tools/import_station_art.ps1` imports the two atlas cells, finds their alpha bounds, fits each within 56×56, samples with nearest-neighbor pixels, thresholds alpha and maps visible colors to the original three book illustrations' palette. It preserves transparent margins. The build copies these prepared textures and pads their font advances to the original 65px station width.

Ingredient/result icons keep their normal item-icon role. Station illustrations must never use these icons or an item model in place of dedicated book artwork.

The original atlas worktable looked like furniture. The replacement `source/crafting-table-cube.png` uses the Minecraft crafting-table cube as its object reference (NovaSkin crafting table block image shown by image search, https://p.novaskin.me/4365003531.png), together with all three original CNK illustrations for style. It preserves a solid cube, a 3x3 grid and tool motifs, rather than adding legs. The reference was used for generation only, not copied into the pack.

To reproduce the replacement import without changing the accepted Pan: `./tools/import_station_art.ps1 -Source 'source\crafting-table-cube.png' -Station crafting_table`.

The default script invocation rebuilds the accepted Pan from the original atlas and then the corrected cube from its separate source. It does not leave the obsolete furniture illustration installed.
