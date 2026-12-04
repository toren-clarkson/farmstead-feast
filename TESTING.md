# Local server and client testing

Double-click **Start Test Server.cmd**, then connect with Minecraft Java 26.3 to **127.0.0.1:25591**. Type `stop` in the server console to save and close it.

The persistent server lives in `.cache/client-validation`; its existing `visual-world` and player inventories are retained. The launcher installs the current matching plugin and datapack and serves the combined CNK/FSF resource pack automatically. The updater checks that passed Paper, headless and asset reports match the exact artifacts. It refuses stale or failed evidence. Updates to a running server are staged; the next launch installs the latest tested bundle. Stop/restart and reconnect after an update.

## Build and verification

Run commands from this project folder using the existing Java 25/Paper 26.3 installation:

```powershell
.venv\Scripts\python.exe tools\build.py
.venv\Scripts\python.exe tools\build_plugin.py
.venv\Scripts\python.exe tools\verify_plugin.py
.venv\Scripts\python.exe tools\game_test.py
.venv\Scripts\python.exe tools\check.py
.venv\Scripts\python.exe tools\status.py
.venv\Scripts\python.exe tools\install_test_server.py
```

Finish the pack build before compiling the plugin: it generates the recipe manifest. Do not run the pack build while tests read `build/`. Do not replace a jar while the native verifier is running. The plugin compiler clears its checked generated-classes directory so removed source classes cannot remain in the jar.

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
