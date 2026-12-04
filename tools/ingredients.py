"""Resolve upstream ingredient sets before applying canonical item aliases."""

from __future__ import annotations

from catalog import FD, NS, ROOT, canonical, generated_resources, read_json


# NeoForge supplies these common vanilla memberships separately from the mod.
# Local FD tag definitions are merged with them below, rather than replacing them.
MUSHROOMS={'minecraft:brown_mushroom','minecraft:red_mushroom','minecraft:shelf_mushroom'}

COMMON = {
    'c:ingots/iron':{'minecraft:iron_ingot'},
    'c:buckets/water':{'minecraft:water_bucket'},
    "c:bones": {"minecraft:bone"},
    "c:mushrooms": MUSHROOMS,
    "c:eggs": {"minecraft:egg", "minecraft:blue_egg", "minecraft:brown_egg"},
    "c:crops/carrot": {"minecraft:carrot"}, "c:crops/potato": {"minecraft:potato"},
    "c:crops/beetroot": {"minecraft:beetroot"}, "c:crops/wheat": {"minecraft:wheat"},
    "c:foods/bread": {"minecraft:bread"},
    "c:foods/leafy_green": {"cnk:lettuce"},
    "c:foods/berry": {"minecraft:sweet_berries", "minecraft:glow_berries", NS+":gearo_berry"},
    "c:foods/vegetable": {"minecraft:carrot", "minecraft:potato", "minecraft:beetroot", "minecraft:melon_slice", "cnk:lettuce", "cnk:corn", "cnk:chili_pepper", "minecraft:dried_kelp", "minecraft:pumpkin", "minecraft:sea_pickle", NS + ":pumpkin_slice", NS + ":pitcher_taro", NS + ":diced_potatoes", NS + ":chorus_succulent", NS+":cucumber", NS+":ghost_pepper", NS+":peanut", "farmersdelight:cabbage", "farmersdelight:cabbage_leaf"} | {NS+":"+n for n in ["bellpepper","broccoli","cauliflower","cauliflower_floret","garlic","garlic_clove","sweet_potato","turnip","zucchini","zucchini_slice","dandelion_leaf","chinese_cabbage","chinese_cabbage_leaf","greenonion","eggplant","garlic_chive","fennel"]} | MUSHROOMS,
    "c:drinks/milk": {"minecraft:milk_bucket", "farmersdelight:milk_bottle", NS+":nut_milk_bottle"},
    "c:foods/raw_beef": {"minecraft:beef"}, "c:foods/raw_chicken": {"minecraft:chicken"},
    "c:foods/raw_pork": {"minecraft:porkchop"}, "c:foods/raw_mutton": {"minecraft:mutton"},
    "c:foods/raw_cod": {"minecraft:cod"}, "c:foods/raw_salmon": {"minecraft:salmon"},
    "c:foods/cooked_beef": {"minecraft:cooked_beef"}, "c:foods/cooked_chicken": {"minecraft:cooked_chicken"},
    "c:foods/cooked_pork": {"minecraft:cooked_porkchop"}, "c:foods/cooked_mutton": {"minecraft:cooked_mutton"},
    "c:foods/cooked_cod": {"minecraft:cooked_cod"}, "c:foods/cooked_salmon": {"minecraft:cooked_salmon"},
    "c:foods/safe_raw_fish": {"minecraft:cod", "minecraft:salmon"},
}


class Ingredients:
    def __init__(self, aliases):
        self.aliases = aliases
        self.tags = generated_resources("tags/item")

    def tag(self, key, trail=()):
        if key in trail:
            raise ValueError("Cyclic ingredient tag: " + " -> ".join((*trail, key)))
        values = set(COMMON.get(key, ()))
        values.update(read_json(ROOT/'config/vanilla-ingredient-tags.json')['tags'].get(key,[]))
        path = self.tags.get(key)
        common=read_json(ROOT/'config/source-common-item-tags.json')['tags'].get(key)
        definitions=([common] if common else [])+([read_json(path)] if path else [])
        if not definitions and not values:raise KeyError("Unresolved ingredient tag: " + key)
        for definition in definitions:
            if definition.get("replace", False):
                values.clear()
            for entry in definition.get("values", []):
                required = True
                if isinstance(entry, dict):
                    required, entry = entry.get("required", True), entry["id"]
                if entry.startswith("#"):
                    try:
                        values.update(self.tag(entry[1:], (*trail, key)))
                    except KeyError:
                        if required:
                            raise
                else:
                    values.add(entry)
        return values

    def original(self, value):
        if isinstance(value, str):
            return self.tag(value[1:]) if value.startswith("#") else {value}
        if isinstance(value, list):
            return set().union(*(self.original(v) for v in value))
        if "item" in value:
            return {value["item"]}
        if "tag" in value:
            return self.tag(value["tag"])
        kind = value.get("type")
        if kind == "neoforge:compound":
            return set().union(*(self.original(child) for child in value["children"]))
        if kind == "neoforge:difference":
            return self.original(value["base"]) - self.original(value["subtracted"])
        if kind == "neoforge:intersection":
            children = [self.original(child) for child in value["children"]]
            return set.intersection(*children)
        raise ValueError("Unsupported ingredient: " + repr(value))

    def resolve(self, value):
        # Difference/intersection happen before aliasing: otherwise an excluded
        # source item could remove another source item sharing its canonical ID.
        return frozenset(canonical(item, self.aliases) for item in self.original(value))


def assign(groups, slots):
    """Reference multiset matcher: slots are (canonical ID, available units)."""
    order = sorted(range(len(groups)), key=lambda i: len(groups[i]))
    remaining = [count for _, count in slots]
    selection = [-1] * len(groups)

    def visit(depth):
        if depth == len(order):
            used_ids = {slots[i][0] for i in selection}
            return all(not count or item in used_ids for item, count in slots)
        group = order[depth]
        for slot, (item, _) in enumerate(slots):
            if remaining[slot] and item in groups[group]:
                remaining[slot] -= 1
                selection[group] = slot
                if visit(depth + 1):
                    return True
                remaining[slot] += 1
        return False

    return selection if visit(0) else None


def ingredient_pattern(item):
    namespace, name = item.split(":", 1)
    if namespace == "minecraft":
        return '{id:"' + item + '"}'
    if namespace == "cnk":
        return '{components:{"minecraft:custom_data":{cnk:{ingredient:{type:"' + name + '"}}}}}'
    if namespace == NS:
        return '{components:{"minecraft:custom_data":{' + NS + ':{id:"' + name + '"}}}}'
    raise ValueError("Unsupported canonical namespace: " + item)
