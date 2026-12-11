"""Build Farmstead Feast's implemented features and track incomplete coverage."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

from catalog import CNK, FD, NS, ROOT, inventory, read_json, write_json
from png_image import Image, Raster
from upstream_build import compile_base, flatten_functions
from food import onion_soup
from food_recipes import import_foods
from book_layout import seed_layout
from book_feedback import feedback
from cabbage import cabbage
from status import main as update_status
from branding import branding
from advancements import own_advancements
from harvest import knife_harvest
from crop_fortune import crop_fortune, farmer_bridges
from dimensions import dimension_support
from world_generation import generation_inventory, structure_loot


def write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


class Addon:
    def __init__(self, destination: Path):
        self.destination = destination
        self.dp = destination / "data-pack"
        self.rp = destination / "resource-pack"
        self.changes = []
        self.bridges = []

    def function(self, name, lines):
        content = "\n".join(lines) if isinstance(lines, list) else lines
        write(self.dp / "data" / NS / "function" / (name + ".mcfunction"), content)

    def json(self, relative, data, asset=False):
        write_json((self.rp if asset else self.dp) / relative, data)

    def tag(self, namespace, kind, name, values):
        relative = f"data/{namespace}/tags/{kind}/{name}.json"
        previous = read_json(self.dp / relative).get("values", []) if (self.dp / relative).exists() else []
        self.json(relative, {"values": list(dict.fromkeys(previous + values))})

    def bridge(self, relative, addition):
        source = CNK / "cnk/data/cnk/function" / relative
        destination = self.dp / "data/cnk/function" / relative
        content = (destination if destination.exists() else source).read_text(encoding="utf-8")
        write(destination, content.rstrip() + "\n\n# Farmstead Feast addon bridge.\n" + addition)
        self.bridges.append({"path": "data/cnk/function/" + relative, "base_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "addition": addition})


def onion_components():
    return {
        "minecraft:item_name": {"translate": f"item.{NS}.onion"},
        "minecraft:item_model": f"{NS}:onion",
        "minecraft:food": {"nutrition": 2, "saturation": 1.6, "can_always_eat": True},
        "minecraft:consumable": {},
        "minecraft:use_effects": {"can_sprint": True, "speed_multiplier": 1, "interact_vibrations": True},
        "minecraft:custom_data": {"cnk": {"ingredient": {"type": f"{NS}.onion", "generic": ["vegetable"]}, "seed": True}, NS: {"id": "onion"}, "smithed": {"ignore": {"functionality": True, "crafting": True}}},
        "minecraft:compostable": {"layers": "minecraft:compostable/medium"},
        "minecraft:villager_food": {"nutrition": 1},
    }


def item_loot(components):
    return {"pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:poisonous_potato", "modifier": [{"type": "minecraft:set_components", "components": components}, "cnk:tooltip"]}]}]}


def onion(addon: Addon):
    addon.json(f"data/{NS}/loot_table/food/onion.json", item_loot(onion_components()))
    addon.json(f"data/{NS}/predicate/onion_mature.json", {"type": "minecraft:entity_scores", "entity": "this", "scores": {"cnk.age": {"min": 7}}})
    addon.json(f"data/{NS}/loot_table/crops/onion.json", {"pools": [
        {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": f"{NS}:food/onion"}]},
        {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": f"{NS}:food/onion", "condition": f"{NS}:onion_mature", "modifier": [{"type": "minecraft:set_count", "count": {"type": "minecraft:binomial", "n": 3, "p": 0.5714286}, "add": True}]}]},
    ]})
    addon.tag("cnk", "loot_table", "grass_seeds", [f"{NS}:food/onion"])
    addon.function("crops/onion/place", (CNK / "cnk/data/cnk/function/seeds/lettuce/place.mcfunction").read_text(encoding="utf-8")
                   .replace("block.cnk.lettuce_crop", f"block.{NS}.onions")
                   .replace("cnk.lettuce_crop", f"{NS}.onion_crop")
                   .replace("cnk:lettuce_crop", f"{NS}:onion_crop")
                   .replace(',fallback:"Lettuce Crop"', "")
                   .replace("cnk:seeds/lettuce/setup", f"{NS}:crops/onion/setup"))
    addon.function("crops/onion/setup", [
        "scoreboard players set @s cnk.max_age 7",
        "execute store result score @s cnk.crop_version run compute default integer cnk:crop_version",
        "scoreboard players set @s cnk.age 0",
        f"function {NS}:crops/onion/tick",
    ])
    tick = [
        f"execute unless function cnk:crops/tick/pumpkin/check run return run function {NS}:crops/onion/break",
        f'item modify entity @s contents {{type:"minecraft:set_components",components:{{"minecraft:item_model":"{NS}:onion_crop"}}}}',
        "item modify entity @s contents cnk:grow_crop",
    ]
    for age in range(8):
        tick.append(f"execute if score @s cnk.age matches {age} run data modify storage cnk:temp crop.height set value {(age + 2) / 16}f")
    tick.append("execute on passengers run data modify entity @s height set from storage cnk:temp crop.height")
    addon.function("crops/onion/tick", tick)
    particles = []
    for score, model, height in [("0..1", 0, 0.15), ("2..3", 2, 0.25), ("4..6", 4, 0.4), ("7..", 7, 0.55)]:
        particles.append(f'execute if score @s cnk.age matches {score} run particle minecraft:item{{item:{{id:"minecraft:barrier",components:{{"minecraft:item_model":"{NS}:onion_crop","minecraft:custom_model_data":{{floats:[{model}]}}}}}}}} ~ ~0.2 ~ 0.28 {height} 0.28 0.07 70 force')
    addon.function("crops/onion/break", particles + [f"loot spawn ~ ~0.5 ~ loot {NS}:crops/onion", "function cnk:crops/break/pumpkin"])
    addon.function("crops/onion/replace", [f"function {NS}:crops/onion/break", f"function {NS}:crops/onion/place"])
    for hook, lines in {
        "plant": [f'execute if items entity @s cnk:use/seed *[minecraft:custom_data~{{{NS}:{{id:"onion"}}}}] run return run function {NS}:crops/onion/place'],
        "tick": [f"execute if entity @s[tag={NS}.onion_crop] run return run function {NS}:crops/onion/tick"],
        "break": [f"execute if entity @s[tag={NS}.onion_crop] run return run function {NS}:crops/onion/break"],
        "harvest": [f"execute if entity @s[tag={NS}.onion_crop] run return run function {NS}:crops/onion/replace"],
    }.items():
        addon.function("crops/hooks/" + hook, lines)
    for tag, hook in [("place_seed", "plant"), ("crops/base_pumpkin", "tick"), ("hit_crop", "break"), ("interact_crop", "harvest"), ("use_scythe", "harvest")]:
        addon.tag("cnk", "function", "addons/" + tag, [f"{NS}:crops/hooks/{hook}"])
    addon.bridge("cleanup/crop/base_pumpkin.mcfunction", f"function {NS}:crops/hooks/break\n")
    addon.bridge("bone_meal_crop/switch.mcfunction", f"function {NS}:crops/hooks/tick\n")

    # Use the base crop geometry and item-display transforms with upstream onion pixels.
    for stage in range(4):
        template = read_json(CNK / f"cnk/assets/cnk/models/block/lettuce/{stage}.json")
        template["textures"] = {"crop": f"{NS}:block/onions_stage{stage}", "particle": f"{NS}:block/onions_stage{stage}"}
        addon.json(f"assets/{NS}/models/block/onions_stage{stage}.json", template, asset=True)
        destination = addon.rp / f"assets/{NS}/textures/block/onions_stage{stage}.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FD / f"src/main/resources/assets/farmersdelight/textures/block/onions_stage{stage}.png", destination)
    destination = addon.rp / f"assets/{NS}/textures/item/onion.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FD / "src/main/resources/assets/farmersdelight/textures/item/onion.png", destination)
    addon.json(f"assets/{NS}/models/item/onion.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/onion"}}, asset=True)
    addon.json(f"assets/{NS}/items/onion.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/onion"}}, asset=True)
    crop = read_json(CNK / "cnk/assets/cnk/items/lettuce_crop.json")
    crop["model"]["cases"][0]["model"]["model"] = f"{NS}:item/onion"
    for entry, age in zip(crop["model"]["fallback"]["entries"], [0, 2, 4, 7]):
        stage = [0, 2, 4, 7].index(age)
        entry["threshold"] = age
        entry["model"]["model"] = f"{NS}:block/onions_stage{stage}"
    addon.json(f"assets/{NS}/items/onion_crop.json", crop, asset=True)
    for language_file in (FD / "src/main/resources/assets/farmersdelight/lang").glob("*.json"):
        language = read_json(language_file)
        translated = {}
        for key in ["item.farmersdelight.onion", "block.farmersdelight.onions"]:
            if key in language:
                translated[key.replace("farmersdelight", NS)] = language[key]
        if translated:
            addon.json(f"assets/{NS}/lang/{language_file.name}", translated, asset=True)
    onion_book(addon)


def onion_book(addon: Addon):
    language_path = addon.rp / f"assets/{NS}/lang/en_us.json"
    language = read_json(language_path)
    base_language = read_json(CNK / "cnk/assets/cnk.book/lang/en_us.json")
    # Keep the base page's frame and all navigation argument positions. Use only
    # its grass-source row; the six unused crop icons and source drawings vanish.
    template = seed_layout(addon, base_language["book.cnk.crop_seeds"])
    language[f"book.{NS}.crop_seeds"] = template
    language[f"book.item.{NS}.onion"] = "\ue000"
    write_json(language_path, language)
    image = Raster.open(addon.rp / f"assets/{NS}/textures/item/onion.png")
    icon = Image.alpha_composite(Image.new("RGBA", image.size, (0, 0, 0, 1)), image)
    icon.save(addon.rp / f"assets/{NS}/textures/book/onion.png")
    addon.json(f"assets/{NS}/font/icons.json", {"providers": [{"type": "bitmap", "file": f"{NS}:book/onion.png", "ascent": 15, "height": 16, "chars": ["\ue000"]}]}, asset=True)
    source = (CNK / "cnk/data/cnk/function/cookbook/pages/crop_seeds/page.mcfunction").read_text(encoding="utf-8")
    addon.function("cookbook/pages/onion_seeds/page", source.replace('"book.cnk.crop_seeds"', f'"book.{NS}.crop_seeds"').replace('"font":"cnk.book:base","shadow_color"', f'"font":"{NS}:seed_page","shadow_color"'))
    addon.function("cookbook/pages/onion_seeds/register", [
        "execute store result storage cnk:temp register.page_number int 1 run scoreboard players get $global_cookbook_page cnk.dummy",
        f'data modify storage cnk:temp register.page_name set value "{NS}.crop_seeds"',
        "data modify storage cnk:temp register.static_title set value true",
        f'data modify storage cnk:temp register.ingredients set value [{{key:"item.{NS}.onion",font:"{NS}:icons"}}]',
        f'data modify storage cnk:temp register.dialog_function set value "{NS}:cookbook/pages/onion_seeds/page"',
        "function cnk:cookbook/pages/register",
    ])
    addon.tag("cnk", "function", "addons/cookbook/front", [f"{NS}:cookbook/pages/onion_seeds/register"])
    addon.json(f"data/{NS}/advancement/cookbook/onion/item.json", {"parent": "cnk:cookbook/root", "criteria": {"requirement": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": "minecraft:poisonous_potato", "predicates": {"minecraft:custom_data": {NS: {"id": "onion"}}}}]}}}, "rewards": {"function": f"{NS}:cookbook/grant/onion"}})
    addon.function("cookbook/grant/onion", [
        f'function farmstead_feast:cookbook/database/set {{flag:"item.{NS}.onion"}}',
        f"execute unless score $set_success cnk.dummy matches 1 run return run advancement revoke @s only {NS}:cookbook/onion/item",
        f"advancement grant @s[tag=!cnk.cookbook_unlock,tag=!cnk.no_toasts] only {NS}:cookbook/onion/toast",
    ])
    addon.json(f"data/{NS}/advancement/cookbook/onion/toast.json", {"parent": "cnk:cookbook/toasts", "display": {"title": [{"translate": "book.cnk.toast.background", "font": "cnk.book:advancement"}, {"translate": "book.cnk.toast.unlock.seed", "font": "cnk.book:advancement_text", "color": "#7b613a"}], "icon": {"id": "minecraft:poisonous_potato", "components": {"minecraft:item_model": f"{NS}:onion"}}, "description": "", "announce_to_chat": False}, "criteria": {"requirement": {"trigger": "minecraft:impossible"}}})
    addon.changes += [
        {"path": f"assets/{NS}/textures/book/onion.png", "kind": "alignment_background", "source": "Farmer's Delight onion texture", "detail": "Add alpha=1 only to fully transparent pixels, following the Crop & Kettle icon convention; preserve visible source pixels."},
        {"path": f"assets/{NS}/lang/en_us.json", "key": f"book.{NS}.crop_seeds", "kind": "page_layout", "source": "Crop & Kettle crop-seed glyph template", "detail": "Reuse the frame, grass illustration, title, tabs and navigation; omit the six unused icons and unrelated seed-source illustrations. No new prose or drawn pixels."},
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", action="store_true", help="Also build the supplied Crop & Kettle base privately for tests")
    args = parser.parse_args()
    source_config=read_json(ROOT/'config/cnk-source.json')
    receipt=ROOT/'.cache/compiled-cnk/source.json'
    if args.base or not (ROOT / '.cache/compiled-cnk/data-pack').exists() or not receipt.exists() or read_json(receipt)!=source_config:
        compile_base(ROOT, CNK, ROOT / '.cache/compiled-cnk')
    destination = (ROOT / "build").resolve()
    if destination.parent != ROOT.resolve():
        raise ValueError("Build destination outside the project")
    if destination.exists():
        shutil.rmtree(destination)
    addon = Addon(destination)
    feedback(addon)
    from collision_visuals import collision_visuals
    collision_visuals(addon)
    onion(addon)
    onion_soup(addon)
    food_report = import_foods(addon)
    from brewery import brewery
    food_report['brewery']=brewery(addon)
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/Feasts.java','kind':'user_requested_hoglin_knife_hint','source':'User requested the words cut with knife above the hotbar before Stuffed Hoglin knife steps.','detail':'Show Cut with knife only when a required knife step has no knife in the active hand. Preserve the feast, its serving sequence and the source tool/container checks.'})
    from seed_grid import seed_grid
    food_report['seed_grid']=seed_grid(addon)
    food_report['crop_fortune'] = crop_fortune(addon)
    food_report['dimensions'] = dimension_support(addon)
    # Never overwrite canonical book icon translations: all resource namespaces
    # share language keys and Brewer's Digest uses the original icon font.
    addon.changes.append({'path':f'assets/{NS}/lang/*.json','kind':'shared_book_font_fix','source':'Original CNK cookbook and Brewers Digest icon translation/font contracts.','detail':'Do not override canonical book.item/book.block icon translations with glyphs from a different font. Preserve original pixels and measured slot advances across both books; extension-only icons keep their own font.'})
    original_icons=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
    for p in (addon.rp/f'assets/{NS}/lang').glob('*.json'):
        language=read_json(p)
        for key in list(language):
            if key.startswith(('book.item.','book.block.')) and key in original_icons:del language[key]
        write_json(p,language)
    branding(addon)
    catalog = inventory()
    food_report['structure_loot'] = structure_loot(addon, catalog['merges'], set(food_report['food_definitions']))
    from dumplings_delight import acquisition as dumpling_acquisition
    dumpling_acquisition(addon,food_report)
    food_report['summary']['structure_loot_tables'] = len(food_report['structure_loot']['implemented'])
    from village_structures import villages
    food_report['villages']=villages(addon)
    write_json(ROOT/'reports/world-generation.json', generation_inventory())
    food_report['harvest'] = knife_harvest(addon)
    food_report['advancements'] = own_advancements(addon, catalog['merges'], set(food_report['food_definitions']) | {'cabbage_seeds','camp_oven'} | set(food_report['materials']['material_items']) | set(food_report['soils']['available']) | set(food_report['colonies']['available']))
    farmer_bridges(addon)
    food_report['summary']['visible_advancements'] = food_report['advancements']['visible_nodes']
    from paper_recipes import manifest
    from composting import composting
    food_report['composting']=composting(addon,catalog['merges'])
    from trades import trades
    food_report['trades']=trades(addon,catalog['merges'])
    from veggies_delight import trades as veggie_trades
    veggie_trades(addon,food_report)
    from animal_food import animal_food
    food_report['animal_food']=animal_food(addon,catalog['merges'])
    food_report['special_recipes']=[{'source_recipe':'farmersdelight:food_serving','recipe':f'{NS}:food_serving','requires':'Paper companion','method':'Dynamic native crafting; exactly one filled Camp Oven and its saved serving container produce one meal and return the pot with one fewer serving. No static recipe-book display, matching the source special recipe.'}]
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/FoodServing.java','kind':'source_portable_pot_serving',
        'source':'FD FoodServingRecipe matches/assemble/getRemainingItems; CookingPotBlockEntity meal/container components; CookingPotItem maximum stack size one.',
        'detail':'Use existing saved Camp Oven meals/containers in native 2x2/3x3 crafting and automated crafters. One serving consumes one matching container and returns the original pot with one fewer stored meal. Preserve names, texture profile, food components and unrelated PDC; assembly/preview never mutates ingredients. Reject empty pots, wrong/extra inputs and malformed saved payloads. Special recipe has no static native-book entry or redundant cookbook page. New Camp Ovens have source max stack one; legacy stacks and their counts remain intact. No new wording or artwork.'})
    manifest(addon,food_report)
    from culinary_challenge import culinary_challenge
    food_report['culinary_challenge']=culinary_challenge(addon,food_report,catalog['merges'])
    food_report['advancements']['visible_nodes']+=1
    food_report['summary']['visible_advancements']+=1
    food_report['bug_fixes']={'held_pan':'Read equipment.offhand, not removed Inventory[-106].','depleted_pan_display':'Clear the food passenger before writing a zero-count item.','book_icons':'Preserve original canonical book icon translations across all CNK books, including Brewers Digest.','crop_stems':'Paper companion masks only stems owned by cnk.base_pumpkin display entities; vanilla stems and server growth remain unchanged. Network/client validation pending.'}
    food_report['bug_fixes'].update({'manifest_parser':'Native ItemStack JSON codec replaces JSON-to-command-SNBT interpolation.', 'book_reopening':'Native right-click bridge invokes original CNK book functions.', 'vanilla_block_names':'Use actual block.* localization keys for placeable vanilla food/items.', 'crop_stems':'Cover all CNK stem, wheat and waterlogged-propagule sensor families; preserve rice water.'})
    food_report['bug_fixes'].update({'book_reopening':'Route the clicked book/hand directly and recover missing per-player data without resetting existing discoveries.', 'pan_placement':'Native face/replaceability selection and placement protection events replace the stepped ray.', 'cookware_trays':'Original FD tray models follow lava, campfire and fire support.', 'camp_oven_gui':'Original FD pixels adapted to vanilla slots, with heat and progress.', 'pan_feedback':'Mirror session progress to the owner; Paper entity queries omit markers. Client-only orange bar and twelve-tick wobble preserve real durability.'})
    food_report['summary']['camp_oven_fd_recipes']=len(food_report['camp_oven']['implemented_definitions'])
    food_report['summary']['camp_oven_cnk_recipes']=len(food_report['camp_oven']['cnk_compatibility'])
    write_json(ROOT / 'reports/food-integrations.json', food_report)
    write_json(addon.destination / 'food-integrations.json', food_report)
    for pack, fmt in [(addon.dp, [121, 0]), (addon.rp, [97, 1])]:
        write_json(pack / "pack.mcmeta", {"pack": {"min_format": fmt, "max_format": fmt, "description": "Farmstead Feast"}})
        notices = pack / "licenses"
        notices.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FD / "LICENSE", notices / "FarmersDelight-LICENSE")
        shutil.copyfile(CNK / "LICENSE", notices / "CropAndKettle-LICENSE")
        shutil.copyfile(ROOT / 'full repos/Trail-And-Tales-Delight/LICENSE', notices / 'TrailAndTalesDelight-LICENSE')
        shutil.copyfile(ROOT / 'full repos/NethersDelight_Forge/LICENSE', notices / 'NethersDelight-LICENSE')
        shutil.copyfile(ROOT / 'full repos/moredelight/LICENSE', notices / 'MoreDelight-LICENSE')
        shutil.copyfile(ROOT / 'full repos/End-s-Delight/LICENSE', notices / 'EndsDelight-LICENSE')
        shutil.copyfile(ROOT / 'full repos/BarbequesDelight/LICENSE', notices / 'BarbequesDelight-LICENSE')
        flatten_functions(pack)
    from cookbook_contract import cookbook_contract
    cookbook_contract(addon)
    addon.changes.extend([
        {'path':'assets/minecraft/atlases/blocks.json','kind':'cnk_entity_atlas_preservation','source':'Original CNK blocks atlas and FSF canvas-sign atlas directory.','detail':'Retain CNK entity sprite sources and append the existing canvas-sign source. Restores Fizz textures without altering source pixels.'},
        {'path':'assets/farmstead_feast/font/icons.json','kind':'unique_cookbook_glyphs','source':'Original Trails & Tales vanilla icons, core ingredient icons and knife icons.','detail':'Move Trails & Tales vanilla glyphs to U+F300 and knife glyphs to U+ED20; fixes Pink Petals/Rice Panicle and Canvas/Stone Knife collisions. Pixels, advances and discovery flags are preserved.'},
        {'path':'data/cnk/tags/function/addons/cookbook','kind':'culinary_section_assignments','source':'User request for the existing six cookbook sections and canonical CNK recipe categories.','detail':'Preserve canonical CNK categories and classify new preparations by culinary role: staples, drinks/snacks, light dishes, hearty dishes, whole feasts and desserts. Native crafting and furnace recipes remain in the native book.'},
    ])
    write_json(ROOT / "reports/player-facing-changes.json", addon.changes)
    write_json(ROOT / "reports/cnk-bridges.json", addon.bridges)
    version = read_json(ROOT / 'project.json')['version']
    (ROOT / "dist").mkdir(exist_ok=True)
    for name, pack in [("Data-Pack", addon.dp), ("Resource-Pack", addon.rp)]:
        path = ROOT / "dist" / f"Farmstead-Feast-{version}-{name}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(pack.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(pack))
    update_status()
    print(json.dumps({"name": "Farmstead Feast", "namespace": NS, "status": "development_partial", "files": sum(p.is_file() for p in destination.rglob("*")), "food": food_report["summary"]}))


if __name__ == "__main__":
    main()
