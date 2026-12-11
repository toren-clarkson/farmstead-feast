"""Read edible-item properties from the supplied Farmer's Delight Java sources."""

from __future__ import annotations

import json
import re
import shutil

from catalog import CNK, FD, NS, read_json, write_json
from png_image import Image, Raster


EFFECTS = {"MOVEMENT_SPEED": "speed", "REGENERATION": "regeneration", "GLOWING": "glowing", "CONFUSION": "nausea", "HUNGER": "hunger", "ABSORPTION":"absorption"}


def food_metadata():
    source = (FD / "src/main/java/vectorwing/farmersdelight/common/FoodValues.java").read_text(encoding="utf-8")
    durations = {name: int(value) for name, value in re.findall(r"public static final int (\w+) = (\d+);", source)}
    values = {}
    for block in re.split(r"public static final FoodProperties ", source)[1:]:
        name = block.split("=", 1)[0].strip()
        block = block.split(";", 1)[0]
        nutrition = re.search(r"\.nutrition\((\d+)\)", block)
        saturation = re.search(r"\.saturationModifier\(([\d.]+)[fF]?\)", block)
        direct = re.search(r"new FoodProperties\((\d+),\s*([\d.]+),\s*(true|false),\s*([\d.]+)f", block)
        if nutrition and saturation:
            n, sat, seconds = int(nutrition[1]), round(int(nutrition[1]) * 2 * float(saturation[1]), 6), 0.8 if ".fast()" in block else 1.6
        elif direct:
            n, sat, seconds = int(direct[1]), float(direct[2]), float(direct[4])
        elif 'new FoodProperties.Builder()' in block:
            n,sat,seconds=0,0,1.6
        else:
            continue
        effects = []
        pattern = r"new MobEffectInstance\(MobEffects\.(\w+),\s*(\d+)(?:,\s*(\d+))?(?:,\s*false,\s*false)?\),\s*([\d.]+)[fF]"
        for effect, ticks, amplifier, chance in re.findall(pattern, block):
            if effect not in EFFECTS:
                raise ValueError("Unmapped vanilla effect: " + effect)
            effects.append({"type": "minecraft:apply_effects", "effects": [{"id": "minecraft:" + EFFECTS[effect], "duration": int(ticks), "amplifier": int(amplifier or 0)}], "probability": float(chance)})
        nourishment = re.search(r"nourishment\((\w+)\)", block)
        values[name] = {"nutrition": n, "saturation": sat, "consume_seconds": seconds, "can_always_eat": ".alwaysEdible()" in block, "effects": effects, "nourishment_seconds": durations[nourishment[1]] // 20 if nourishment else None}
    registry = (FD / "src/main/java/vectorwing/farmersdelight/common/registry/ModItems.java").read_text(encoding="utf-8")
    result = {}
    for block in re.split(r"public static final Supplier<Item> ", registry)[1:]:
        item, key = re.search(r'registerWithTab\("([a-z_]+)"', block), re.search(r"FoodValues\.(\w+)", block)
        if not item:
            continue
        if not key:
            if any(kind in block for kind in ['MilkBottleItem','HotCocoaItem','MelonJuiceItem']):
                result[item[1]]={'nutrition':0,'saturation':0,'consume_seconds':1.6,'can_always_eat':True,'effects':[],
                    'nourishment_seconds':None,'source_property':None,'remainder':'minecraft:glass_bottle','drink':True,'special_consumer':False,'requires_companion':True,'has_food':False}
            continue
        if key[1] not in values:continue
        remainder = "minecraft:bowl" if "bowlFoodItem" in block or "craftRemainder(Items.BOWL)" in block else "minecraft:glass_bottle" if "drinkItem()" in block or "craftRemainder(Items.GLASS_BOTTLE)" in block else None
        result[item[1]] = dict(values[key[1]], source_property=key[1], remainder=remainder, drink="DrinkableItem" in block, special_consumer=False, requires_companion=item[1] in {"dog_food", "melon_popsicle"})
    return result


def add_discovery(addon, item, vanilla=False, key=None, carrier='minecraft:poisonous_potato'):
    namespace, name = item.split(":", 1)
    key = key or f"item.{namespace}.{name}"
    path = name if namespace == NS else "vanilla_" + name
    if (addon.dp / f"data/{NS}/advancement/cookbook/{path}/item.json").exists():
        return
    if vanilla and (CNK / f"cnk/data/cnk/advancement/cookbook/{name}/item.json").exists():
        return
    predicate = {"items": item} if vanilla else {"items": carrier, "predicates": {"minecraft:custom_data": {NS: {"id": name}}}}
    addon.json(f"data/{NS}/advancement/cookbook/{path}/item.json", {"parent": "cnk:cookbook/root", "criteria": {"requirement": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [predicate]}}}, "rewards": {"function": f"{NS}:cookbook/grant/{path}"}})
    addon.function(f"cookbook/grant/{path}", [f'function farmstead_feast:cookbook/database/set {{flag:"{key}"}}', f"execute unless score $set_success cnk.dummy matches 1 run return run advancement revoke @s only {NS}:cookbook/{path}/item", f"advancement grant @s[tag=!cnk.cookbook_unlock,tag=!cnk.no_toasts] only {NS}:cookbook/{path}/toast"])
    icon = {"id": item} if vanilla else {"id": carrier, "components": {"minecraft:item_model": f"{NS}:{name}"}}
    addon.json(f"data/{NS}/advancement/cookbook/{path}/toast.json", {"parent": "cnk:cookbook/toasts", "display": {"title": [{"translate": "book.cnk.toast.background", "font": "cnk.book:advancement"}, {"translate": "book.cnk.toast.unlock.ingredient" if vanilla else "book.cnk.toast.unlock.recipe", "font": "cnk.book:advancement_text", "color": "#7b613a"}], "icon": icon, "description": "", "announce_to_chat": False}, "criteria": {"requirement": {"trigger": "minecraft:impossible"}}})


def add_foods(addon, aliases):
    metadata = food_metadata()
    names = sorted(set(metadata) - set(aliases) - {"onion", "onion_soup"})
    languages = {path.name: read_json(path) for path in (FD / "src/main/resources/assets/farmersdelight/lang").glob("*.json")}
    built_languages = {name: read_json(addon.rp / f"assets/{NS}/lang/{name}") if (addon.rp / f"assets/{NS}/lang/{name}").exists() else {} for name in languages}
    font_path = addon.rp / f"assets/{NS}/font/icons.json"
    font = read_json(font_path)
    for index, item in enumerate(names, 2):
        info = metadata[item]
        consumable = {"consume_seconds": info["consume_seconds"]}
        if info["effects"]:
            consumable["on_consume_effects"] = info["effects"]
        if info["drink"]:
            consumable.update(animation="drink", sound="minecraft:entity.generic.drink", has_consume_particles=False)
        cnk = {"ingredient": {"type": f"{NS}.{item}"}}
        if item in {"pumpkin_slice", "cabbage", "cabbage_leaf"}:
            cnk["ingredient"]["generic"] = ["vegetable"]
        if item == "ham":
            cnk["ingredient"]["generic"] = ["meat"]
        components = {"minecraft:item_name": {"translate": f"item.{NS}.{item}"}, "minecraft:item_model": f"{NS}:{item}", "minecraft:food": {"nutrition": info["nutrition"], "saturation": info["saturation"], "can_always_eat": info["can_always_eat"]}, "minecraft:consumable": consumable, "minecraft:custom_data": {"cnk": cnk, NS: {"id": item}, "smithed": {"ignore": {"functionality": True, "crafting": True}}}}
        if info.get('has_food') is False:
            components.pop('minecraft:food');components['!minecraft:food']={}
        if info['nourishment_seconds']:
            seconds=info['nourishment_seconds']
            components['minecraft:lore']=[{'text':'','extra':[{'translate':f'effect.{NS}.nourishment'},{'text':f' ({seconds//60}:{seconds%60:02d})'}],'color':'blue','italic':False}]
        if info["remainder"]:
            components.update({"minecraft:max_stack_size": 16, "minecraft:use_remainder": {"id": info["remainder"], "count": 1}})
        addon.json(f"data/{NS}/loot_table/food/{item}.json", {"pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:poisonous_potato", "modifier": [{"type": "minecraft:set_components", "components": components}, "cnk:tooltip"]}]}]})
        texture = FD / f"src/main/resources/assets/farmersdelight/textures/item/{item}.png"
        if not texture.exists():
            raise ValueError("Missing upstream item texture: " + item)
        target = addon.rp / f"assets/{NS}/textures/item/{item}.png"
        shutil.copyfile(texture, target)
        addon.json(f"assets/{NS}/models/item/{item}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/{item}"}}, asset=True)
        addon.json(f"assets/{NS}/items/{item}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{item}"}}, asset=True)
        raster = Raster.open(texture)
        Image.alpha_composite(Image.new("RGBA", raster.size, (0, 0, 0, 1)), raster).save(addon.rp / f"assets/{NS}/textures/book/{item}.png")
        character = chr(0xe000 + index)
        font["providers"].append({"type": "bitmap", "file": f"{NS}:book/{item}.png", "ascent": 15, "height": 16, "chars": [character]})
        for filename, source in languages.items():
            key = "item.farmersdelight." + item
            if key not in source:
                continue
            language = built_languages[filename]
            language[f"item.{NS}.{item}"] = source[key]
            if filename == "en_us.json":
                language[f"book.item.{NS}.{item}"] = character
        add_discovery(addon, NS + ":" + item)
        if info["nourishment_seconds"]:
            duration = info["nourishment_seconds"]
            addon.json(f"data/{NS}/advancement/consume/{item}.json", {"criteria": {"requirement": {"trigger": "minecraft:consume_item", "conditions": {"item": {"items": "minecraft:poisonous_potato", "predicates": {"minecraft:custom_data": {NS: {"id": item}}}}}}}, "rewards": {"function": f"{NS}:effects/{item}"}})
            template = (addon.dp / f"data/{NS}/function/effects/onion_soup.mcfunction").read_text(encoding="utf-8")
            addon.function(f"effects/{item}", template.replace(f"{NS}:consume/onion_soup", f"{NS}:consume/{item}").replace("matches ..3600", f"matches ..{duration * 20}").replace("saturation 180 0", f"saturation {duration} 0"))
        addon.changes.append({"path": f"assets/{NS}/textures/book/{item}.png", "kind": "alignment_background", "source": str(texture.relative_to(FD)), "detail": "Alpha=1 on fully transparent pixels only; visible source pixels and item texture remain unchanged."})
    write_json(font_path, font)
    for filename, language in built_languages.items():
        if language:
            write_json(addon.rp / f"assets/{NS}/lang/{filename}", language)
    return metadata, {"onion", "onion_soup", *names}
