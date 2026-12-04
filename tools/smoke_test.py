"""Exercise crop integration against the locally installed Minecraft 26.3 server.

The isolated test server uses the supplied Crop & Kettle sources and a previously
accepted local test-server EULA. It never opens or changes an existing world.
"""

from __future__ import annotations

import json
import queue
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

from catalog import NS, ROOT, write_json


def crop_test_commands():
    commands, checks = [], []
    send = commands.append
    def check(condition, label):
        checks.append(label)
        send(f"execute unless {condition} run say FF_TEST_FAIL {label}")
    send("gamerule random_tick_speed 0")
    send("forceload add 0 0")
    send("scoreboard objectives add ff.test dummy")
    send("setblock 0 64 0 minecraft:farmland")
    send(f"execute positioned 0 65 0 run function {NS}:crops/onion/place")
    crop = f"@e[type=minecraft:item_display,tag={NS}.onion_crop,limit=1]"
    check("block 0 65 0 minecraft:pumpkin_stem[age=0]", "planted_backing_crop")
    check(f"entity {crop}", "planted_display")
    check(f"score {crop} cnk.max_age matches 7", "eight_growth_stages")
    check(f"score {crop} cnk.age matches 0", "initial_age")
    send(f"tag {crop} add ff.original")
    send(f"execute as {crop} at @s run function cnk:scythe/cnk_crop/check")
    check("entity @e[tag=ff.original]", "immature_scythe_preserves_original")
    send(f"setblock 0 65 0 minecraft:pumpkin_stem[age=1]")
    send(f"execute as {crop} at @s run function cnk:crops/base_pumpkin")
    check(f"score {crop} cnk.age matches 1", "natural_growth_hook")
    check("block 0 65 0 minecraft:pumpkin_stem[age=0]", "backing_growth_reset")
    send(f"scoreboard players set {crop} cnk.age 7")
    send(f"execute as {crop} at @s run function cnk:scythe/cnk_crop/check")
    check(f"entity {crop}", "mature_scythe_replants")
    check(f"score {crop} cnk.age matches 0", "replant_age_resets")
    check("block 0 65 0 minecraft:pumpkin_stem[age=0]", "replant_backing_exists")
    send("execute if entity @e[tag=ff.original] run say FF_TEST_FAIL harvested_display_not_removed")
    checks.append("harvested_display_removed")
    check('entity @e[type=minecraft:item,nbt={Item:{components:{"minecraft:custom_data":{farmstead_feast:{id:"onion"}}}}}]', "mature_harvest_drops_onions")
    send(f"execute as {crop} at @s run function cnk:bone_meal_crop/switch")
    check(f"score {crop} cnk.age matches 2..5", "bonemeal_growth_range")
    send(f'execute store result score $model ff.test run data get entity {crop} item.components."minecraft:custom_model_data".floats[0]')
    check(f"score $model ff.test = {crop} cnk.age", "bonemeal_updates_model_immediately")
    send("setblock 0 65 0 minecraft:air")
    send(f"execute as {crop} at @s run function cnk:cleanup/crop/base_pumpkin")
    send(f"execute if entity {crop} run say FF_TEST_FAIL cleanup_left_crop")
    send("execute if entity @e[type=minecraft:interaction,tag=cnk.crop_interaction] run say FF_TEST_FAIL cleanup_left_interaction")
    checks += ["cleanup_removes_crop", "cleanup_removes_interaction"]

    # The real upstream 3x3 sweep callback must harvest only mature crops.
    for x in range(3):
        for z in range(3):
            send(f"setblock {x} 64 {z} minecraft:farmland")
            send(f"execute positioned {x} 65 {z} run function {NS}:crops/onion/place")
            near = f"@e[type=minecraft:item_display,tag={NS}.onion_crop,distance=..0.1,limit=1]"
            tag = "ff.mature" if (x + z) % 2 == 0 else "ff.immature"
            send(f"execute positioned {x + 0.5} 65 {z + 0.5} run tag {near} add {tag}")
            if tag == "ff.mature":
                send(f"execute positioned {x + 0.5} 65 {z + 0.5} run scoreboard players set {near} cnk.age 7")
    send("execute positioned 1.5 65 1.5 run function cnk:scythe/cut")
    send(f"execute store result score $crops ff.test run execute if entity @e[type=minecraft:item_display,tag={NS}.onion_crop]")
    check("score $crops ff.test matches 9", "bulk_scythe_replants_all_nine_positions")
    send("execute if entity @e[type=minecraft:item_display,tag=ff.mature] run say FF_TEST_FAIL bulk_mature_original_survived")
    checks.append("bulk_mature_originals_removed")
    send("execute store result score $immature ff.test run execute if entity @e[tag=ff.immature]")
    check("score $immature ff.test matches 4", "bulk_immature_crops_preserved")
    send(f"execute if entity @e[type=minecraft:item_display,tag={NS}.onion_crop,scores={{cnk.age=1..}}] run say FF_TEST_FAIL bulk_crop_age_not_reset")
    checks.append("bulk_replant_age_resets")
    # Exercise the actual cooking-pot dispatcher with a shortage, then two
    # onions in separate hopper slots. This catches stale-slot consumption.
    send("setblock 0 65 5 minecraft:hopper[facing=down]")
    send('summon minecraft:item_display 0.5 65.5 5.5 {Tags:["ff.test_pot","cnk.cooking_pot"]}')
    pot = "@e[type=minecraft:item_display,tag=ff.test_pot,limit=1]"
    send(f"loot insert 0 65 5 loot {NS}:food/onion")
    send("item replace block 0 65 5 container.1 with minecraft:bread 1")
    send("item replace block 0 65 5 container.3 with minecraft:bowl 1")
    send("loot insert 0 65 5 loot cnk:food/milk_bottle")
    send(f"scoreboard players set {pot} cnk.cook_time 100")
    send(f"execute as {pot} at @s run function cnk:cooking_pot/tick")
    soup_selector = '@e[type=minecraft:item,nbt={Item:{components:{"minecraft:custom_data":{farmstead_feast:{id:"onion_soup"}}}}}]'
    send(f"execute if entity {soup_selector} run say FF_TEST_FAIL soup_accepted_one_onion")
    checks.append("soup_requires_two_onions")
    send("scoreboard players set $count cnk.dummy 1")
    send("loot replace block 0 65 5 container.4 loot farmstead_feast:food/onion")
    send(f"scoreboard players set {pot} cnk.cook_time 100")
    send(f"execute as {pot} at @s run function cnk:cooking_pot/tick")
    check(f"entity {soup_selector}", "soup_cooks_through_base_dispatcher")
    send('execute if items block 0 65 5 container.* *[minecraft:custom_data~{farmstead_feast:{id:"onion"}}] run say FF_TEST_FAIL soup_left_onion_ingredient')
    checks.append("soup_consumes_two_separate_onion_stacks")
    send("execute if items block 0 65 5 container.* minecraft:bowl run say FF_TEST_FAIL soup_did_not_consume_serving_bowl")
    send("execute if items block 0 65 5 container.* minecraft:bread run say FF_TEST_FAIL soup_did_not_consume_bread")
    checks += ["soup_consumes_serving_bowl", "soup_consumes_bread"]
    check('entity @e[type=minecraft:item,nbt={Item:{id:"minecraft:glass_bottle"}}]', "milk_bottle_remainder_uses_base_handling")
    send("say FF_TEST_COMPLETE")
    return checks, commands


def main():
    baseline = ROOT / ".cache/compiled-cnk/data-pack"
    addon = ROOT / "build/data-pack"
    runtime = ROOT.parent / "corrupted-overworld/.cache"
    source_jar = runtime / "server.jar"
    old_eula = runtime / "test-server/eula.txt"
    if not baseline.is_dir() or not addon.is_dir():
        raise RuntimeError("Run tools/build.py --base first")
    if "eula=true" not in old_eula.read_text(encoding="utf-8").lower():
        raise RuntimeError("No previously accepted local Minecraft test EULA is available")
    directory = ROOT / ".cache/crop-test-server"
    directory.mkdir(parents=True, exist_ok=True)
    test_world = directory / "world"
    # Only this test helper's own disposable world is replaced.
    if test_world.exists():
        if test_world.resolve().parent != directory.resolve():
            raise ValueError("Unexpected test world path")
        shutil.rmtree(test_world)
    (test_world / "datapacks").mkdir(parents=True)
    shutil.copytree(baseline, test_world / "datapacks/crop-and-kettle")
    shutil.copytree(addon, test_world / "datapacks/farmstead-feast")
    if not (directory / "server.jar").exists():
        shutil.copyfile(source_jar, directory / "server.jar")
    shutil.copyfile(old_eula, directory / "eula.txt")
    with socket.socket() as temporary_socket:
        temporary_socket.bind(("127.0.0.1", 0))
        port = temporary_socket.getsockname()[1]
    properties = {
        "server-ip": "127.0.0.1", "server-port": str(port), "online-mode": "false",
        "level-name": "world", "level-type": "minecraft:flat", "spawn-protection": "0",
        "view-distance": "2", "simulation-distance": "2", "max-players": "2",
        "generate-structures": "false", "sync-chunk-writes": "false",
        "initial-enabled-packs": "vanilla,file/crop-and-kettle,file/farmstead-feast",
        "motd": "Farmstead Feast local validation",
    }
    (directory / "server.properties").write_text("\n".join(f"{k}={v}" for k, v in properties.items()) + "\n", encoding="utf-8")
    log = []
    messages = queue.Queue()
    process = subprocess.Popen(["java", "-Xms256M", "-Xmx1200M", "-jar", "server.jar", "--nogui"], cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1)

    def reader():
        for line in process.stdout:
            log.append(line.rstrip())
            messages.put(line.rstrip())

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()

    def send(command):
        process.stdin.write(command + "\n")
        process.stdin.flush()

    def until(predicate, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if process.poll() is not None and messages.empty():
                raise RuntimeError("Test server exited before completing validation")
            try:
                line = messages.get(timeout=min(1, max(0.01, deadline - time.monotonic())))
            except queue.Empty:
                continue
            if predicate(line):
                return line
        raise TimeoutError("Timed out waiting for the test server")

    checks = []

    def check(condition, label):
        checks.append(label)
        send(f"execute unless {condition} run say FF_TEST_FAIL {label}")

    try:
        print("Starting isolated Minecraft 26.3 crop integration test", flush=True)
        until(lambda line: "Done (" in line, 150)
        startup_errors = [line for line in log if any(marker in line for marker in ["Failed to load function", "Couldn't load tag", "Couldn't parse", "Failed to parse", "Errors in currently selected datapacks"])]
        if startup_errors:
            raise RuntimeError("Datapack load errors: " + " | ".join(startup_errors[:8]))
        print("Server loaded both packs; exercising the upstream farming hooks", flush=True)
        checks, commands = crop_test_commands()
        for command in commands:
            send(command)
        until(lambda line: "FF_TEST_COMPLETE" in line, 30)
        failures = [line for line in log if "FF_TEST_FAIL" in line]
        if failures:
            raise AssertionError(" | ".join(failures))
        write_json(ROOT / "reports/crop-runtime-tests.json", {"minecraft": "26.3", "source": "Local server jar and supplied Crop & Kettle source", "status": "passed", "checks": checks, "limitations": ["No connected player or rendered client; cookbook visual verification and multiplayer discovery require further testing.", "The server smoke test exercises callback behavior; it does not measure a player's scythe durability or inventory interactions."]})
        print(f"Passed {len(checks)} crop integration checks", flush=True)
    finally:
        if process.poll() is None:
            send("stop")
            try:
                process.wait(timeout=35)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=10)
        thread.join(timeout=3)
        write(ROOT / "reports/crop-test-server.log", "\n".join(log))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
