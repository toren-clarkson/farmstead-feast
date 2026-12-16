# Farmstead Feast

Current compatibility checkpoint: **0.51.3-dev with Crop & Kettle 1.4.0 on Minecraft/Paper 26.3**. The exact upstream release commit and archive hashes are pinned in `config/cnk-source.json`. Older checkpoints below retain their original target versions. Current validation and limits are recorded in [CNK-COMPATIBILITY.md](CNK-COMPATIBILITY.md).

Farmstead Feast integrates Farmer's Delight and cooking-focused Delight expansions into the supplied Crop & Kettle gameplay systems on **Minecraft Java/Paper 26.3**, using the required FarmsteadFeast companion plugin. The current checkpoint is **0.51.4-dev**.

0.51.4 fixes cookbook ingredient hyperlinks for later slots and discovered ingredient alternatives, preserving return navigation. Exact checks: [0.51.4 validation](reports/regressions-0.51.4.json).

0.51.3 removes full skull snapshots from Camp Oven and Fermenting Jar comparator refreshes, preserving their existing update frequency and all saved state. Its datapack and resource pack are unchanged from 0.51.2. Exact checks: [0.51.3 validation](reports/regressions-0.51.3.json).

0.51.2 fixes custom cookbook rows wrapping inside Minecraft's dialog padding, removes repeated cabinet inventory snapshots and board passenger-list allocations, and caches the local launcher's combined resource pack. Current checks and limits: [0.51.2 validation](reports/regressions-0.51.2.json).

0.51.1 updates CNK compatibility, restores the seed page through its public addon hook, adapts book layouts and discovery storage, and fixes repeated native recipe/advancement refreshes during reload. Exact acceptance: [compatibility receipt](reports/cnk-compatibility-0.51.1.json). Reload evidence: [RELOAD-PERFORMANCE.md](RELOAD-PERFORMANCE.md).

0.50.0 adds Dumplings Delight cooking content, five crops, source structure loot and the Dumpling Medley. It fixes seed-page margins, jar visuals/completion feedback, Spirited wine age text and interchangeable egg icons. Scope: [DUMPLINGS-DELIGHT.md](DUMPLINGS-DELIGHT.md). Validation: [0.50 report](reports/regressions-0.50.0.md).

0.49.0 adds Veggies Delight cooking content: 87 items, 99 recipes, seven crops and seven served foods on existing stations. It repairs Vintage texture atlas paths and aligns the fourteen-seed page with CNK. Scope: [VEGGIES-DELIGHT.md](VEGGIES-DELIGHT.md). Validation: [0.49 report](reports/regressions-0.49.0.md).

0.48.0 adds Vintage Delight cooking content, the timed Fermenting Jar, four field crops and Gearo berries. It keeps undiscovered-recipe navigation available after completion, expands the combined seed page and regenerates Culinary Extravaganza. Scope and artwork provenance: [VINTAGE-DELIGHT.md](VINTAGE-DELIGHT.md). Validation: [0.48 report](reports/regressions-0.48.0.md).

0.47.0 adds Barbequeâ€™s Delightâ€™s 24 foods using existing stations, fixes large cookbook layouts, Chorus Fruit Pie assets, brewery collection and Spirited wine saving/date lore, adds natural Propelplants in new Crimson Forest chunks, and introduces Culinary Extravaganza with automatic completed/total recipe-result progress. Optional seasonings are omitted as requested. Scope: [BARBEQUES-DELIGHT.md](BARBEQUES-DELIGHT.md). Validation and limits: [0.47 report](reports/regressions-0.47.0.md).

0.46.0 adds Endâ€™s Delightâ€™s cooking content: 57 ingredients/dishes, 68 source recipes, five whole dishes and source hunting/plant acquisition. New drinks use Drinks & Snacks; all culinary pages have explicit sections. Existing cooking systems now support custom serving containers while reading older saved pots. Scope and adaptations: [ENDS-DELIGHT.md](ENDS-DELIGHT.md). Validation: [0.46 report](reports/regressions-0.46.0.md).

0.45.0 adds More Delightâ€™s 31 base foods and 36 source preparations using existing cooking stations. Tea and coffee pages now stay in Drinks & Snacks, including Camp Oven replacements; More Delight recipes have explicit culinary categories. Source scope: [MORE-DELIGHT.md](MORE-DELIGHT.md). Validation: [0.45 report](reports/regressions-0.45.0.md).

0.44.0 adds the cooking-focused Netherâ€™s Delight port, fixes CNK Fizzâ€™s atlas and ingredient icon collisions, assigns culinary cookbook sections, filters remaining internal success feedback and removes repeated oven serialization and recipe-book inventory conversion. Source scope and adaptations: [NETHERS-DELIGHT.md](NETHERS-DELIGHT.md). Exact validation and performance limits: [0.44 report](reports/regressions-0.44.0.md).

0.43.0 adds the cooking-focused Trails & Tales integration and corrects canvas-sign rotation at diagonal angles. The supplied expansion has only six recipes; missing survival recipes were authored with the user's approval. Canonical merges, excluded decoration, recipe provenance and the omitted optional Comfort mechanic are documented in [TRAILS-AND-TALES.md](TRAILS-AND-TALES.md). Install the matching plugin, datapack and resource pack together; validation and client limitations are recorded separately.

0.42.3 fixes knife left-click through the real CNK Interaction hit path and suppresses automated command success feedback/operator broadcasts. Actual failures remain visible. Install the matching plugin and datapack together. See [0.42.3 report](reports/regressions-0.42.3.md).

0.42.2 suppresses internal CNK cooldown advancement churn on the client without changing server triggers. Cutting boards accept one item, use knife left-click and axe right-click, and return surplus from existing physical stacks as drops. See [0.42.2 report](reports/regressions-0.42.2.md).

0.42.1 makes baskets upright, expands fence/gate mouse targets to match their client collision envelopes, fixes leftover upper collision packets, and removes unsafe comparator updates during entity/chunk unload. It also excludes visual entities from native Safety Net scans. Both Paper 26.3 builds 140 and 265 have matching native validation. See [0.42.1 follow-up report](reports/regressions-0.42.1.md).

This checkpoint repairs placed model definitions, board ingredient size, basket placement/collision, fence/sign orientation, mat/sign textures, rope overlays, kelp discovery and native Rich Soil hoeing. It removes repeated basket/model/startup work found in the profile and improves material placement audio. The first-start shutdown remains unreproduced and has shutdown-only diagnostics; there is no claimed new CPU percentage. Details and limits: [0.42 regression report](reports/regressions-0.42.md).

All **304 applicable core FD recipes** are implemented. The other **29 source recipes** require optional loader mods such as Create, Immersive Engineering or Silent Gear, which are absent from this Paper target. Every source recipe is accounted for in [RECIPE-COVERAGE.md](RECIPE-COVERAGE.md).

The feature audit maps all **101 upstream block, item, effect, event and mixin behavior classes** to their implementations or explicit applicability exceptions. It covers crops and farmer AI; food and effects; knives and Backstabbing; held/placed pans; the six-input Camp Oven; cutting/dispenser/hopper processing; feasts/pies; storage; soil/compost/colonies; wild and village generation; ropes/nets; mats; signs; loot and advancements. See [FEATURE-COVERAGE.md](FEATURE-COVERAGE.md) and [IMPLEMENTED-INTEGRATIONS.md](IMPLEMENTED-INTEGRATIONS.md).

The port preserves canonical CNK identities and integrations. Cabbage and lettuce remain separate. The Camp Oven is the requested distinct six-input FD Cooking Pot. The Craft of Cooking retains its original discovery/navigation style, excludes redundant native recipe-book pages, and groups alternate recipes.

## Credits and publication status

See [CREDITS.md](CREDITS.md) for all implemented upstream projects, credited authors and retained license texts. This repository is an independent integration.

**Public publication is pending a rights review.** The supplied Crop & Kettle license restricts redistribution of its assets and edited code. Do not upload source snapshots, generated packs or restricted derived material without permission. Barbeque’s Delight has conflicting license metadata. Credits do not replace permission.

## Directory map

| Path | Purpose |
| --- | --- |
| `plugin/src/main/java/` | Editable Paper companion source; standard Java source layout. |
| `plugin/src/main/resources/` | Plugin descriptor and packaged resources; `recipes.json` is generated by the pack build before plugin compilation. |
| `tools/`, `config/`, `artwork/` | Editable pack generators, integration configuration and artwork inputs; generated packs are not source roots. |
| `full repos/`, `upstream/` | Original local upstream inputs; retain their names and contents for source/hash checks. |
| `tests/` | Regression code and fixtures, including native Paper probes. |
| `reports/` | Coverage, provenance and validation evidence, including the directory organization receipt. |
| `dist/` | Distributable ZIP/JAR artifacts and self-contained private release receipts. Existing release paths stay stable. |
| `build/` | Generated datapack and resource-pack trees. |
| `.cache/`, `.venv/`, `logs/` | Local build/runtime caches, saved test worlds, environment and logs; excluded from Git. |
| `licenses/` | Retained third-party notices. |
| Root Markdown and launchers | Project instructions, credits, integration documentation and local test entry points. |

The historical root ZIPs remain at their original paths to preserve earlier references. Private performance artifacts remain under `dist/performance-private-2026-12-05/` and the existing private bundle path; organization does not promote or deploy them. Build and test paths are documented in [TESTING.md](TESTING.md). No Maven/Gradle source tree or saved test world is relocated.

## Developer checkout

Use Python 3.11+ and Java 25. Create a local environment with `python -m venv .venv`. Build scripts currently require separately obtained source snapshots under `full repos/` with the exact folder names recorded in `tools/catalog.py` and the integration modules; source hashes and revisions are recorded in `source-lock.json` and `reports/*-source.json`. The selected CNK checkout belongs at `upstream/crop-and-kettle-latest`, detached at the commit in `config/cnk-source.json`; place its official release archives at the pinned cache paths in that file. These snapshots and generated artifacts are intentionally excluded from Git.

This is not yet a one-command clean checkout build: the local Paper cache, Minecraft test runtime and source dependencies must be prepared separately. See [TESTING.md](TESTING.md) for build order, Paper environment overrides and validation gates. Publish validated artifacts as GitHub Releases only after resolving the licensing restrictions.

## Local testing

Use the [shared test-server launcher](../Test%20Server/Start%20Test%20Server.cmd), then connect to **127.0.0.1:25591** with Java 26.3. Install this project's validated build with `python tools/install_test_server.py`; the shared launcher does not install project builds. See [shared testing instructions](../testing.md) and [project checks](TESTING.md).

## Installing elsewhere

Stop the destination server and back it up. Put the matching Paper jar from `dist/` in `plugins/`, the addon datapack after Crop & Kettle in the world's `datapacks/`, and the addon resource pack above Crop & Kettle's. Replace the old matching artifacts together, restart and reconnect. Crop & Kettle is still required; the addon zip does not contain the whole base datapack.

The tested targets are Paper **26.3 builds 140, 265 and 273**, Java **25**, and pinned CNK **1.4.0** (release tag `v1.4`). Companion hooks into native menus, AI and containers require revalidation on other Paper builds.

## Source and platform differences

This is a Paper/datapack/resource-pack port with documented adaptations, rather than a client-mod installation. Native carriers retain some collision, mining, fire, break-particle and prediction differences. Gleaming Salad does not emit world light. FD's custom HUD/creative tab, exact held-arm/ingredient rendering, custom tooltip image and selective unused-slot hover suppression require a client mod. The canonical CNK stove and tool/food stats remain intentional integrations. The full list is in [FEATURE-COVERAGE.md](FEATURE-COVERAGE.md).

Matching test hashes and limitations are recorded in `reports/`. Original sources remain unchanged under `full repos/`. [MERGE-LOG.md](MERGE-LOG.md) records the integration history; [PLAYER-FACING-CHANGES.md](PLAYER-FACING-CHANGES.md) records asset provenance and transformations. Both packs and the plugin retain upstream licenses. No public publishing has occurred.

Full attribution: [CREDITS.md](CREDITS.md). Core sources: [Crop & Kettle](https://github.com/maybejake/crop-and-kettle), [Farmer's Delight](https://github.com/vectorwing/FarmersDelight).
