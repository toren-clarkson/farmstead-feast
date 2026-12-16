# Local server and client testing

The persistent manual server and launcher now live in `../Test Server/`. See [shared server instructions](../testing.md). Connect with Minecraft Java 26.3 to **127.0.0.1:25591**; type `stop` in its console to save and close.

Run `python tools/install_test_server.py` after validating a build. It retains exact-artifact validation gates and copies only CNK/Farmstead plugin, datapack and separate mixer resource ZIPs into the shared server. While running, these files go into `server/pending-update/` and are applied by the shared launcher after shutdown. Other projects' files are retained. ResourcePackManager owns merging, hosting and client delivery; no project-specific HTTP helper is needed.

## Build and verification

Run commands from this project folder using the existing Java 25/Paper 26.3 installation:

```powershell
.venv\Scripts\python.exe tools\build.py
.venv\Scripts\python.exe tools\build_plugin.py
.venv\Scripts\python.exe tools\verify_plugin.py
.venv\Scripts\python.exe tools\verify_plugin.py --reload-probe
.venv\Scripts\python.exe tools\game_test.py
.venv\Scripts\python.exe tools\check.py
.venv\Scripts\python.exe tools\status.py
.venv\Scripts\python.exe tools\install_test_server.py
```

Compile the companion against the cached Paper **140** baseline (`.cache/paper-140/server`); the resulting JAR is then checked on both 140 and 265. Compiling directly against newer native classes can break older 26.3 builds.

Finish the pack build before compiling the plugin: it generates the recipe manifest. Do not run the pack build while tests read `build/`. Do not replace a jar while the native verifier is running. The plugin compiler clears its checked generated-classes directory so removed source classes cannot remain in the jar.

The selected CNK release and exact archive hashes come from `config/cnk-source.json`; the compiler and installer reject changed archives. The local installer updates both base CNK and FSF datapacks together and serves their combined resource pack.

`verify_plugin.py` uses an isolated server under `.cache/paper-recipe-test`, not the persistent player world. It validates actual native recipes, menus, metadata/count conservation, consumption, placement/protection, transport, comparators, farming AI, world generation and asynchronous lifecycle behavior. It fails on companion event/task/enable errors and native entity-section lifecycle errors. `game_test.py` runs socket-free farming/cooking assertions; `check.py` validates source, assets, ingredient groups, layouts and release evidence.

On another prepared machine, set `FARMSTEAD_FEAST_PAPER_HOME` and `FARMSTEAD_FEAST_PAPER_JAR` to the cached Paper distribution and launcher. Private native hooks are tied to the tested Paper build.

## Acceptance evidence

`reports/paper-runtime-tests.json`, `reports/crop-runtime-tests.json` and `reports/unit-tests.json` contain results and exact payload hashes. `reports/feature-coverage.json` maps source behavior classes; recipe and generation reports retain per-source provenance. Rendered connected-client observations are recorded separately from native automation. They do not imply a broad multiplayer or long-duration soak test.

The local visual checks use a separate `FFClientProbe` account and isolated client directory. No normal client settings, account credentials or Theplatecrafter inventory are needed. Remove temporary probe whitelist access after testing. Desktop security prompts must be handled by the user.

## 0.43.0 Trails & Tales checkpoint

Both Paper 26.3 builds 140 and 265 passed 18303 assertions against the final artifacts, plus 1613 headless and 137 source/asset/layout checks. Selected mouse/client observations and limits: reports/client-validation-0.43.0.json. Full evidence: reports/regressions-0.43.0.md.

## 0.44.0 Nether checkpoint

Paper 140: 18607 assertions; Paper 265: 18608; headless: 1661; source/assets: 143. Exact evidence and limits: reports/regressions-0.44.0.md. Deliberate red/performance probes use `tools/verify_plugin.py --diagnostic`; ordinary final validation remains strict.

## 0.45.0 More Delight checkpoint

Paper 140: 19345; Paper 265: 19345; headless: 1776; source/assets: 148. Exact evidence and limits: reports/regressions-0.45.0.md.

## 0.46.0 End checkpoint

Paper 140: 20734; Paper 265: 20732; headless: 2147; source/assets: 155. Exact evidence, staging and limits: reports/regressions-0.46.0.md.

## 0.47.0 regression and Barbeque checkpoint

Paper 140: 22042; Paper 265: 22042; headless: 2222; source/assets: 166. Exact-artifact evidence and limitations: reports/regressions-0.47.0.md. The matching update is installed for the next local server launch; world/player data are retained.

## 0.49.0 Veggies checkpoint

Paper 140: 27075; Paper 265: 27074; headless: 2551; source/assets: 178. Rendered-client observations and exact hashes: reports/client-visual-tests.json. Full evidence and limits: reports/regressions-0.49.0.md.

## 0.50.0 Dumplings and cooking fixes

Paper 140: 29017; Paper 265: 29017; headless: 2683; source/assets: 186. Full-duration fermentation, ingredient-display cleanup and all arrow frames are checked. Evidence and limits: reports/regressions-0.50.0.md.

## Directory layout and private evidence

Run scripts from the project root. Java source stays in `plugin/src/main/java/`, with descriptor/resources in `plugin/src/main/resources/`. `tools/build.py` generates `build/data-pack/`, `build/resource-pack/` and the plugin recipe manifest; `tools/build_plugin.py` compiles into `.cache/plugin-classes/` and writes the JAR into `dist/`. This project uses its existing Python/javac scripts rather than a Maven/Gradle build.

Original inputs stay in `full repos/` and `upstream/`. Automated native test worlds stay under `.cache/`. The persistent manual world was moved intact to `../Test Server/server/visual-world`; do not delete either as directory cleanup. Root historical ZIPs and all existing `dist/` paths are retained.

The private performance candidate's independent receipt is `dist/performance-private-2026-12-05/validation.json`; its install instructions are alongside it. It is not deployed by this documentation/organization pass. `reports/directory-organization.json` records the layout audit, affected references, commands and preserved release hashes. Documentation-only layout checks do not imply a new gameplay test run.

## 0.51.0 CNK 1.4 compatibility checkpoint

CNK v1.4 / 1.4.0 stays on Minecraft 26.3. Paper 140 and 265 each passed 29,630 checks using one JAR compiled against 140; headless passed 2,685 and source/assets/layout passed 188. Exact hashes and acceptance limits: reports/cnk-compatibility-0.51.0.json. The FSF seed page now registers through the public front addon tag on page 4. Full details: CNK-COMPATIBILITY.md.

## 0.51.1 native reload repair

The companion is compiled against 140 and the same JAR passes full gameplay on Paper 140, 265 and 273. Each also passes 42 dedicated reload checks with 5,357 durable advancement records, 198 known recipes, cookbook discovery/lookup retention, failure rollback, actual minecraft:reload and actual Bukkit.reload. All existing timing and recipe behavior remains. Exact counts/hashes: reports/cnk-compatibility-0.51.1.json. Baseline and measured-versus-inferred details: RELOAD-PERFORMANCE.md. No production or connected-client acceptance is implied.

## 0.51.2 cookbook layout and profiled tick work

The same companion JAR passes full gameplay on Paper 140 (29,632 checks), 265 (29,633) and 273 (29,636). The strengthened Paper 273 reload fixture passes 44 checks, including both packet listeners after a fresh plugin classloader. Headless checks: 2,685; source/assets/layout: 190.

Vanilla 26.3 client observations cover the nineteen-slot seed grid, seven-input Assorted Salad and Camp Oven Dumplings pages. Their font/art bytes and parsed translations match the final resources. The plain-message widget reserves four pixels on each side: 209px diagram rows wrapped inside its 203px text area. Use 201px rows and preserve their intended centering. The Fermenting Jar shares the Camp Oven diagram generator.

Cabinet reads use live state instead of full snapshots, and boards inspect native passengers directly. Their five-tick and every-tick schedules remain unchanged. Controlled benchmark timings are separate from the uploaded profile; no server-wide speedup is claimed. Local installer runs took 4.89 seconds initially and 2.40 seconds with the combined ZIP cached, including validation.

Exact payload, source and evidence hashes: reports/regressions-0.51.2.json. Existing shutdown-diagnostic JFR warnings and dense test watchdog notices are retained in private logs. No production deployment, post-fix production profile or multiplayer soak was performed.

## 0.51.3 oven comparator read optimization

A one-line companion change uses live Skull state for the read-only comparator existence check shared by Camp Ovens and Fermenting Jars. All schedules, save writes, cooking/fermentation progress and visual feedback remain unchanged. Only CampOvens.class and version metadata differ in the JAR; the datapack and resource ZIPs are identical to 0.51.2.

Paper 140: 29,639 checks; 265: 29,630; 273: 29,637; focused online-player reload: 44; source/assets: 190. The unchanged datapack retains its matching 2,685 headless checks and prior rendered-client evidence. Repeated comparator updates preserve the exact saved oven state. The same isolated Paper 265 comparator fixture measured median 7.94 ms per 1,000 calls before and 0.87 ms after; this is not a whole-oven or server-wide measurement.

Exact hashes and installation state: reports/regressions-0.51.3.json. Timings: reports/oven-performance-0.51.3.json. The user-controlled local server was not restarted; no production deployment or new production profile was performed.

## 0.51.4 ingredient recipe hyperlinks

The renderer can emit references for slots beyond CNK's original five. Every supported slot now has a trigger route. Click handlers rebuild the page's ingredient choices using the clicking player's discovery data before looking up a recipe, matching the rendered alternative/normal-egg representative rather than the raw registration key. CNK's existing return-page behavior is retained.

`tests/test_book_references.py` checks emitted routes and resolution wiring. The native Paper harness clicks slots 1 through 19 through the actual trigger dispatcher, checks each destination and return, and clears shared temporary state between rendering and clicking to simulate another player's use. Exact evidence and limits: `reports/regressions-0.51.4.json`.
