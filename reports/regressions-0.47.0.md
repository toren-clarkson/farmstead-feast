# 0.47.0 regression and Barbeque checkpoint

Final exact-artifact checks: Paper 140 **22042**, Paper 265 **22042**, headless **2222**, source/assets **166**. Both native runs have zero captured plugin/serialization errors. Culinary Extravaganza has **598** requirements. The matching plugin, datapack and combined resource pack are installed for the next local test-server launch.

The reported fixes passed an isolated Paper 26.3-140 run (20,811 checks) before the Barbeque port began. Final exact-artifact validation is recorded in the current runtime/unit reports and release manifest.

- Cookbook ingredient groups 6–9 use the shared three-column grid; discovery, unknown defaults, quantity hovers and original tab positions are preserved. Both ordinary and automatic ingredient resolution support nine slots.
- The dragon-egg recipe uses a dedicated Nether Star/cutting-board illustration, generated as an edit against the original CNK board and the real Minecraft 26.3 Nether Star. The existing System.Drawing importer produces transparent 64×64 nearest-neighbor art in the original cookbook palette. Other cutting-board illustrations are unchanged.
- Chorus Fruit Pie resolves and includes its Farmer’s Delight template and texture dependencies.
- Propelplant patches follow the supplied Nether’s Delight algorithm and eight full-height attempts per new Crimson Forest chunk, on nylium. Owned columns support planting, source pearl harvesting, growth, bonemeal and cleanup through the existing plant system. Explosive behavior is excluded. Existing chunks are preserved and are not retroactively populated.
- Stuffed Hoglin announces “Cut with knife” above the hotbar when a required knife step is attempted without the active-hand tool.
- All 18 distiller callbacks resolve, including Ginger Beer’s missing give callback. Delivery precedes liquid/bottle consumption, and a failed callback cannot reuse a previous successful delivery count. Full inventories spawn the drink safely. Booze Wine preserves its source creature result.
- Spirited wine uses a valid hex text color and refreshes its source bottling-date lore after backdating. Wine age still derives from the timestamp, with the source calendar showing elapsed age. Full four-bottle racks preserve their metadata and remain serializable. The English plural-day placeholder is corrected.
- Culinary Extravaganza follows CNK’s acquisition/unlock convention, with stable criteria for distinct registered results across book recipes, native crafting/heating and brewing. The creature-only Booze Wine result is credited by successful collection. Native advancement requirements provide completed/total progress. Wine predicates ignore timestamps. Future catalog additions extend it automatically; alternative methods yielding the same result do not add requirements.
- The latest persistent test-server session was reviewed. Its six wine serialization warnings identified the invalid Spirited text color. A separate startup warning came from reading a zero-byte shutdown trace; that reader now skips empty files. Vanilla skipped-slime/offline-mode messages are outside these plugin faults.

Barbeque scope and deliberate exclusions: `BARBEQUES-DELIGHT.md`. Native tests cover drink collection/failure/full inventories, the Booze callback, real four-wine rack ageing, challenge progress, Hoglin actionbar, native plant placement and source generation/harvesting, plus all new native recipes and source food consumption. Headless tests exercise each Pan/stove route and check that heating does not duplicate sticks.

Rendered-client, multiplayer and long-session soak verification are not implied by the automated checks.
