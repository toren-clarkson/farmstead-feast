"""First cooking-pot integration, including repeated inputs and containers."""

from __future__ import annotations

import json
import shutil

from catalog import CNK, FD, NS, read_json, write_json
from png_image import Image, Raster


def onion_soup(addon):
    components = {
        "minecraft:item_name": {"translate": f"item.{NS}.onion_soup"},
        "minecraft:item_model": f"{NS}:onion_soup",
        "minecraft:food": {"nutrition": 12, "saturation": 19.2},
        "minecraft:consumable": {},
        "minecraft:max_stack_size": 16,
        "minecraft:use_remainder": {"id": "minecraft:bowl", "count": 1},
        "minecraft:lore": [{"text":"","extra":[{"translate":f"effect.{NS}.nourishment"},{"text":" (3:00)"}],"color":"blue","italic":False}],
        "minecraft:custom_data": {"cnk": {"ingredient": {"type": f"{NS}.onion_soup"}}, NS: {"id": "onion_soup"}, "smithed": {"ignore": {"functionality": True, "crafting": True}}},
    }
    addon.json(f"data/{NS}/loot_table/food/onion_soup.json", {"pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:poisonous_potato", "modifier": [{"type": "minecraft:set_components", "components": components}, "cnk:tooltip"]}]}]})
    item_texture = addon.rp / f"assets/{NS}/textures/item/onion_soup.png"
    item_texture.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FD / "src/main/resources/assets/farmersdelight/textures/item/onion_soup.png", item_texture)
    addon.json(f"assets/{NS}/models/item/onion_soup.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/onion_soup"}}, asset=True)
    addon.json(f"assets/{NS}/items/onion_soup.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/onion_soup"}}, asset=True)
    for source in (FD / "src/main/resources/assets/farmersdelight/lang").glob("*.json"):
        upstream_language = read_json(source)
        source_key = "item.farmersdelight.onion_soup"
        if source_key not in upstream_language:
            continue
        path = addon.rp / f"assets/{NS}/lang/{source.name}"
        language = read_json(path) if path.exists() else {}
        language[f"item.{NS}.onion_soup"] = upstream_language[source_key]
        if source.stem == "en_us":
            language[f"book.item.{NS}.onion_soup"] = "\ue001"
        write_json(path, language)
    image = Raster.open(item_texture)
    icon = Image.alpha_composite(Image.new("RGBA", image.size, (0, 0, 0, 1)), image)
    icon.save(addon.rp / f"assets/{NS}/textures/book/onion_soup.png")
    font_path = addon.rp / f"assets/{NS}/font/icons.json"
    font = read_json(font_path)
    font["providers"].append({"type": "bitmap", "file": f"{NS}:book/onion_soup.png", "ascent": 15, "height": 16, "chars": ["\ue001"]})
    write_json(font_path, font)
    addon.json(f"data/{NS}/advancement/cookbook/onion_soup/item.json", {"parent": "cnk:cookbook/root", "criteria": {"requirement": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": "minecraft:poisonous_potato", "predicates": {"minecraft:custom_data": {NS: {"id": "onion_soup"}}}}]}}}, "rewards": {"function": f"{NS}:cookbook/grant/onion_soup"}})
    addon.function("cookbook/grant/onion_soup", [
        f'function farmstead_feast:cookbook/database/set {{flag:"item.{NS}.onion_soup"}}',
        f"execute unless score $set_success cnk.dummy matches 1 run return run advancement revoke @s only {NS}:cookbook/onion_soup/item",
        f"advancement grant @s[tag=!cnk.cookbook_unlock,tag=!cnk.no_toasts] only {NS}:cookbook/onion_soup/toast",
    ])
    toast = read_json(addon.dp / f"data/{NS}/advancement/cookbook/onion/toast.json")
    toast["display"]["title"][1]["translate"] = "book.cnk.toast.unlock.recipe"
    toast["display"]["icon"]["components"]["minecraft:item_model"] = f"{NS}:onion_soup"
    addon.json(f"data/{NS}/advancement/cookbook/onion_soup/toast.json", toast)
    if not (CNK / "cnk/data/cnk/advancement/cookbook/bowl/item.json").exists():
        addon.json(f"data/{NS}/advancement/cookbook/bowl/item.json", {"parent": "cnk:cookbook/root", "criteria": {"requirement": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": "minecraft:bowl"}]}}}, "rewards": {"function": f"{NS}:cookbook/grant/bowl"}})
        addon.function("cookbook/grant/bowl", [
            'function farmstead_feast:cookbook/database/set {flag:"item.minecraft.bowl"}',
            f"execute unless score $set_success cnk.dummy matches 1 run return run advancement revoke @s only {NS}:cookbook/bowl/item",
            f"advancement grant @s[tag=!cnk.cookbook_unlock,tag=!cnk.no_toasts] only {NS}:cookbook/bowl/toast",
        ])
        bowl_toast = read_json(addon.dp / f"data/{NS}/advancement/cookbook/onion/toast.json")
        bowl_toast["display"]["title"][1]["translate"] = "book.cnk.toast.unlock.ingredient"
        bowl_toast["display"]["icon"] = {"id": "minecraft:bowl"}
        addon.json(f"data/{NS}/advancement/cookbook/bowl/toast.json", bowl_toast)
    # Keep old public callbacks harmless; the companion applies source Nourishment on consumption.
    addon.function("effects/onion_soup", f"advancement revoke @s only {NS}:consume/onion_soup")
    addon.function("effects/restore_feast", "return fail")
    addon.changes.append({"path": f"assets/{NS}/textures/book/onion_soup.png", "kind": "alignment_background", "source": "Farmer's Delight onion soup texture", "detail": "Add alpha=1 only to fully transparent background pixels; preserve the source item image."})
    write_json(addon.destination / "onion-soup-integration.json", {"upstream": "farmersdelight:cooking/onion_soup", "canonical_result": f"{NS}:onion_soup", "station": "cnk:cooking_pot", "ingredients": [f"{NS}:onion", f"{NS}:onion", "minecraft:bread", "cnk:milk_bottle", "minecraft:bowl"], "adaptations": ["Put the serving bowl into the existing pot as an ingredient instead of adding a separate Farmer's Delight pot serving interface.", "Milk bottles, milk buckets and milk pails use the base ingredient and remainder handling.", "The companion applies FD exhaustion-protection Nourishment for 180 seconds, preserving longer active Nourishment; no vanilla Saturation is granted."], "pending": ["Connected-player consumption, bowl return, effect and discovery tests"]})
