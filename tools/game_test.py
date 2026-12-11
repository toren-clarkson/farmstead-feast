"""Run the real farming callback assertions in Minecraft's socket-free GameTest runner."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

from catalog import ROOT, write_json
from nbt_codec import Tag, encode
from smoke_test import crop_test_commands
from integration_tests import integration_commands
from pan_tests import pan_commands
from assembly_tests import assembly_commands
from material_tests import material_commands
from straw_tests import straw_commands
from rice_tests import rice_commands
from crop_fortune_tests import fortune_commands, install_fortune_test_loot
from dimension_tests import install_dimension_tests
from structure_loot_tests import install_structure_loot_tests
from knife_tests import install_knife_tests
from stove_tests import stove_commands
from shared_food_tests import shared_food_commands
from native_food_tests import install_native_food_tests
from station_recipe_tests import install_station_recipe_tests
from manifest_tests import install_manifest_tests
from validation import pack_digest


def main():
    directory = ROOT / ".cache/headless-crop-test"
    packs = directory / "packs"
    world = directory / ("world-"+str(time.time_ns()))
    directory.mkdir(parents=True, exist_ok=True)
    if packs.exists():
        if packs.resolve().parent != directory.resolve():
            raise ValueError("Invalid test pack path")
        shutil.rmtree(packs)
    packs.mkdir()
    base = ROOT / '.cache/compiled-cnk/data-pack'
    base_archive = ROOT / '.cache/compiled-cnk-test.zip'
    files = [path for path in base.rglob('*') if path.is_file()]
    if not base_archive.exists() or base_archive.stat().st_mtime_ns < max(path.stat().st_mtime_ns for path in files):
        with zipfile.ZipFile(base_archive, 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, path.relative_to(base))
    shutil.copyfile(base_archive, packs / '01-crop-and-kettle.zip')
    project = json.loads((ROOT / 'project.json').read_text())
    shutil.copyfile(ROOT / f'dist/Farmstead-Feast-{project["version"]}-Data-Pack.zip', packs / '02-farmstead-feast.zip')
    test_pack = packs / "03-farmstead-tests"
    write_json(test_pack / "pack.mcmeta", {"pack": {"min_format": [121, 0], "max_format": [121, 0], "description": "Farmstead Feast"}})
    test_data = test_pack / "data/farmstead_feast_test"
    install_fortune_test_loot(test_data, packs / '02-farmstead-feast.zip')
    write_json(test_data / "test_instance/crop.json", {"type": "minecraft:function", "function": "minecraft:always_pass", "environment": "farmstead_feast_test:crop", "structure": "farmstead_feast_test:empty", "setup_ticks": 1200, "max_ticks": 100})
    dimension_checks = install_dimension_tests(test_data)
    dimension_function = test_data/'function/dimensions/check.mcfunction'
    dimension_function.write_text(dimension_function.read_text().replace('say FF_TEST_COMPLETE',''),encoding='utf-8')
    knife_checks, knife_setup = install_knife_tests(test_data)
    knife_function=test_data/'function/knives/check.mcfunction'
    knife_function.write_text(knife_function.read_text().replace('say FF_TEST_COMPLETE',''))
    native_checks,native_setup=install_native_food_tests(test_data)
    station_checks,station_setup=install_station_recipe_tests(test_data)
    structure_checks, structure_commands = install_structure_loot_tests(test_data, packs / '02-farmstead-feast.zip')
    write_json(test_data / "test_environment/crop.json", {"type": "minecraft:all_of", "definitions": [
        {"type": "minecraft:game_rules", "rules": {"minecraft:max_command_sequence_length": 1000000}},
        {"type": "minecraft:function", "setup": "farmstead_feast_test:crop"},
    ]})
    structure = Tag(10, {"DataVersion": Tag(3, 5023), "size": Tag(9, (3, [Tag(3, 1)] * 3)), "palette": Tag(9, (10, [Tag(10, {"Name": Tag(8, "minecraft:air")})])), "blocks": Tag(9, (10, [])), "entities": Tag(9, (10, []))})
    structure_path = test_data / "structure/empty.nbt"
    structure_path.parent.mkdir(parents=True)
    structure_path.write_bytes(encode("", structure))
    checks, commands = crop_test_commands()
    commands.insert(0, 'gamerule max_command_sequence_length 1000000')
    commands.insert(0, 'forceload add 0 0')
    commands.pop()  # Completion must follow every regression assertion.
    added_checks, added_commands = integration_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = pan_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = assembly_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = material_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = straw_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = rice_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    added_checks, added_commands = fortune_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    checks.extend(dimension_checks)
    checks.extend(structure_checks)
    commands.extend(structure_commands)
    commands.append('function farmstead_feast_test:dimensions/check')
    added_checks, added_commands = stove_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    checks.extend(knife_checks)
    added_checks,added_commands=shared_food_commands()
    checks.extend(added_checks)
    commands.extend(added_commands)
    checks.extend(native_checks)
    checks.extend(station_checks)
    # Cold chunks can take longer than twenty ticks to reach entity-ticking status.
    native_function=test_data/'function/native_setup.mcfunction'
    native_function.parent.mkdir(parents=True,exist_ok=True)
    witness=test_data/'function/native_tick_witness.mcfunction'
    witness.write_text('setblock 14 64 14 minecraft:stone\nsetblock 14 65 14 minecraft:repeater[facing=north]\nsetblock 14 65 13 minecraft:redstone_block\n',encoding='utf-8')
    native_function.write_text('\n'.join([
        'execute unless loaded 0 65 0 run return run schedule function farmstead_feast_test:native_setup 1t replace',
        'execute unless block 14 65 13 minecraft:redstone_block run function farmstead_feast_test:native_tick_witness',
        'execute unless block 14 65 14 minecraft:repeater[powered=true] run return run schedule function farmstead_feast_test:native_setup 1t replace'
    ]+knife_setup+native_setup+station_setup)+'\n',encoding='utf-8')
    commands.append('schedule function farmstead_feast_test:native_setup 20t replace')
    manifest_checks,manifest_commands=install_manifest_tests(test_data)
    checks.extend(manifest_checks);commands.extend(manifest_commands)
    commands.append('function cnk:cookbook/register_pages')
    for condition,label in [
        ('data storage cnk:cookbook pages.2{page_name:"crop_seeds"}','original_seed_grid_stays_page_2'),
        ('data storage cnk:cookbook pages.4{page_name:"farmstead_feast.crop_seeds"}','extension_seed_grid_uses_public_front_hook'),
        ('data storage cnk:cookbook pages.4.ingredients[{key:"item.farmstead_feast.onion"}]','grid_first_seed_has_individual_discovery_key'),
        ('data storage cnk:cookbook pages.4.ingredients[{key:"item.farmstead_feast.cabbage_seeds"}]','grid_second_seed_has_individual_discovery_key')]:
        checks.append(label)
        commands.append(f'execute unless {condition} run say FF_TEST_FAIL {label}')
    function = test_data / "function/crop.mcfunction"
    function.parent.mkdir(parents=True, exist_ok=True)
    function.write_text("\n".join(commands) + "\n", encoding="utf-8")
    java = ["java", "-Xms256M", "-Xmx1200M", "-DbundlerMainClass=net.minecraft.gametest.Main", "-jar", str(ROOT / ".cache/crop-test-server/server.jar"), "--packs", str(packs), "--universe", str(world), "--tests", "farmstead_feast_test:*", "--report", str(directory / "results.xml")]
    if world.exists() and world.resolve().parent != directory.resolve():
        raise ValueError("Invalid test universe path")
    print("Running headless Minecraft 26.3 farming assertions without a network listener", flush=True)
    process = subprocess.Popen(java, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    output = []
    for line in process.stdout:
        output.append(line.rstrip())
        if any(term in line for term in ["FF_TEST", "tests have", "failed", "Failed to load function", "Couldn't parse"]):
            print(line.rstrip(), flush=True)
    code = process.wait()
    (ROOT / "reports/headless-crop-tests.log").write_text("\n".join(output) + "\n", encoding="utf-8")
    errors = [line for line in output if any(term in line for term in ["Serialization errors", "Failed to decode value", "FF_TEST_FAIL", "Failed to load function", "Couldn't load tag", "Couldn't parse", "Failed to parse", "Errors in currently selected datapacks"])]
    completed = any("FF_TEST_COMPLETE" in line for line in output)
    result = {"minecraft": "26.3", "runner": "Official headless GameTest runner", "status": "passed" if code == 0 and completed and not errors else "failed", "checks": checks, "errors": errors, "exit_code": code, "assertion_function_completed": completed, "limitations": ["No rendered client or connected player; cookbook appearance, player inventory behavior, durability and multiplayer discovery still require separate validation. The official headless runner creates only an Overworld level; actual custom-dimension operation and automatic player dimension discovery require a full server test."]}
    result['data_pack_content_sha256'] = pack_digest(packs / '02-farmstead-feast.zip')
    write_json(ROOT / "reports/crop-runtime-tests.json", result)
    print(json.dumps({"status": result["status"], "checks": len(checks), "errors": len(errors), "exit_code": code}), flush=True)
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
