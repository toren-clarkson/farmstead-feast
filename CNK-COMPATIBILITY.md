# Crop & Kettle 1.4.0 compatibility

Target: Farmstead Feast 0.51.3-dev, Minecraft Java/Paper 26.3, Java 25. The upstream release tag v1.4 resolves to d8eb433fa1e3fffb796530e64d90e1ce1d522aeb. Source checkout: upstream/crop-and-kettle-latest (detached at that release, not a moving development branch). Original 1.3.17 inputs remain untouched in full repos/.

Builds consume the official release datapack and resource-pack archives after checking their SHA256 values against config/cnk-source.json. The compiled base cache records that selection and is invalidated when it changes. This avoids treating the older private recipe-compiler adapter as the authoritative implementation of new upstream releases.

The FSF seed page registers once through cnk:addons/cookbook/front, matching the supplied addon example. It no longer replaces cnk:cookbook/pages/crop_seeds/register. The public front hook follows the built-in front pages: the original seeds remain page 2, foraging remains page 3, and FSF seeds are page 4. Nineteen separate discovery flags, margins, source illustrations and navigation are retained. Its custom dialog resolves its own slots through cnk:cookbook/check_flag instead of depending on a fork of CNK's seven-slot resolver.

CNK 1.4 changes discovery storage from numeric UIDs to UUID keys. FSF uses the current key when recovering missing player data and converting vanilla item/block label aliases. Its discovery callbacks call CNK's current setter through one FSF helper that confirms the flag was stored. CNK's original login migration remains intact; no new UID is allocated and no existing discovery is reset.

The custom seed, Camp Oven and six-to-nine-input diagrams now reuse the current CNK page header, inline tab row and footer argument order. Seed content has equal-width 209px rows and inset ingredient/source drawings; removed pre-1.4 page glyphs are not reused.

Existing food integrations use the public culinary-section tags. The generated plugin resource cookbook-pages.json lists every FSF page promised by those tags. Runtime validation checks each promised name in CNK's lookup, the nineteen seed entries, and a fresh dialog packet for every registered cookbook page. This distinguishes a missing registration from a page that opens successfully.

Other necessary core bridges are rebuilt from the pinned upstream source. Their current inventory is in reports/cnk-1.4.0-override-audit.json. Keep the base CNK datapack enabled before FSF and place the FSF resource pack above CNK; core extensions still need the documented addon priority. Registration itself uses additive tags rather than replacing the upstream seed function.

Crop Fortune reads use two FSF-owned slot loot tables because the old private CNK tables no longer ship. Empty hands reset Fortune and trial counts before returning, preventing stale contents from the upstream technical chest from being reused. Saved Ginger Beer basins retain their old callback through a forwarding alias to CNK's corrected callback. Wine tests use the new rack interaction entry point; rack models, age allocation and block-version migration remain upstream-owned.

The Paper companion stays on its existing 26.3 native APIs and source material sound choices. It compiles against Paper 140 and is validated unchanged on 140, 265 and 273; a JAR compiled directly against 265 exposed a BlockState method linkage difference on 140, so the default compiler now uses the oldest supported baseline. No recipes, saves, acquisition mechanics, custom dimensions or performance safeguards were intentionally removed. The installer verifies both official CNK archive hashes and requires the native report to match the exact CNK base-pack content, as well as the FSF datapack, companion and resource pack. Old release bundles remain available for their original Minecraft version; do not mix their companion JARs with this update.

The earlier 0.51.1 validation passed on its companion JAR and datapack: Paper 140 (29,628 checks), 265 (29,630), 273 (29,631); headless 26.3 (2,685); source/assets/layout (188). Each Paper build also passed 42 focused reload checks with more than 5,000 durable advancement progress records, known recipes, cookbook flags and full page lookup retention through real datapack and Bukkit reloads. Expected failing baseline and measured versus inferred evidence: RELOAD-PERFORMANCE.md.

Previous checkpoint hashes: reports/cnk-compatibility-0.51.1.json and dist/Farmstead-Feast-0.51.1-dev-CNK-1.4-26.3/validation.json. The older 0.51.0 compatibility candidate is held for the subsequently reproduced reload issue; use the current 0.51.3 checkpoint. No connected rendered-client, broad multiplayer or long-soak acceptance was performed for 0.51.1. No production deployment or public publication occurred.

Upstream CNK 1.4.1 is excluded because it targets Minecraft 26.4; the user chose the newest release for 26.3.

The 0.51.2 follow-up corrects the custom seed, six-to-nine-input and Camp Oven/fermenting layouts for the plain-message widget's eight pixels of horizontal padding. It retains the upstream 211px dialog width and uses 201px diagram rows. Connected vanilla 26.3 client observations and exact release evidence are recorded in reports/regressions-0.51.2.json.

The 0.51.3 companion-only follow-up keeps the exact validated 0.51.2 datapack and resource payloads. It replaces the read-only comparator check with a live block-state read, preserving the update schedule and save format.
