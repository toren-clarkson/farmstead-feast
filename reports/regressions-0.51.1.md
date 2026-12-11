# 0.51.1 CNK and reload checkpoint

Minecraft/Paper 26.3, Java25, pinned CNK v1.4 / 1.4.0. Same JAR compiled against Paper140 passes full gameplay: 140 29628, 265 29630, 273 29631. Focused real reload checks: 42 on each. Source/assets/layout:188. Unchanged datapack content retains its matching 2685 headless assertions.

Every expected addon name is registered; every cookbook page opens. The public seed page is page4 with19 independent slots. Native UUID migration preserves older discoveries. Actual reloads preserve the complete page lookup and player flags as well as all durable advancement criteria, known recipes and native recipe classes. The main-thread recipe batch includes remainders and portable serving, publishes once, and rolls back failed actions. Existing self-revoking technical cooldown behavior is retained.

Exact installable artifacts and file hashes: ../dist/Farmstead-Feast-0.51.1-dev-CNK-1.4-26.3/validation.json. Details: ../CNK-COMPATIBILITY.md and ../RELOAD-PERFORMANCE.md. This paired CNK update is not a drop-in performance-only JAR for the deployed older CNK stack. No public publication or production deployment; no connected rendered-client, broad multiplayer or long-duration soak acceptance.
