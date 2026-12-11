"""Generate a complete source inventory and explicit canonical-content plan."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "full repos"
CNK = ROOT / json.loads((ROOT / "config/cnk-source.json").read_text(encoding="utf-8"))["source"]
FD = UPSTREAM / "FarmersDelight"
NS = "farmstead_feast"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def cnk_items():
    language = read_json(CNK / "cnk/assets/cnk/lang/en_us.json")
    found = {k.removeprefix("item.cnk."): {"name": v, "source": "cnk/assets/cnk/lang/en_us.json"} for k, v in language.items() if k.startswith("item.cnk.") and "." not in k.removeprefix("item.cnk.")}
    for path in (CNK / "cnk/data/cnk/cnk_recipe").glob("*.json"):
        recipe = read_json(path)
        found[recipe["id"]] = {"name": recipe["name"], "source": path.relative_to(CNK).as_posix()}
    actual = {path.stem for path in (CNK / 'cnk/data/cnk/loot_table').rglob('*.json')} | {read_json(path)['id'] for path in (CNK / 'cnk/data/cnk/cnk_recipe').glob('*.json')}
    for path in (CNK/'cnk/data/cnk/recipe').rglob('*.json'):
        result=read_json(path).get('result',{})
        if not isinstance(result,dict):
            continue
        components=result.get('components',{})
        model=components.get('minecraft:item_model','')
        if model.startswith('cnk:'):
            name=model.split(':')[1]
            label=components.get('minecraft:item_name',{}).get('fallback',language.get('item.cnk.'+name,name))
            found.setdefault(name,{'name':label,'source':path.relative_to(CNK).as_posix()})
            actual.add(name)
    # Some real tools (Stone Knife) supply their name as a loot component's
    # translation fallback instead of registering a language-table entry.
    for path in (CNK / 'cnk/data/cnk/loot_table/tools').glob('*.json'):
        text = path.read_text(encoding='utf-8')
        match = re.search(r'"fallback"\s*:\s*"([^"]+)"', text)
        if path.stem not in found and match:
            found[path.stem] = {'name':match.group(1), 'source':path.relative_to(CNK).as_posix()}
    for item, definition in found.items():
        definition['implemented_item'] = item in actual
    return found


def build_aliases(visible, base):
    explicit = read_json(ROOT / "config/merges.json")
    unknown = set(explicit) - set(visible)
    if unknown:
        raise ValueError(f"Merge entries absent from upstream registry: {sorted(unknown)}")
    aliases = {}
    for item in visible:
        if item=='cooking_pot':continue # User requested a distinct Camp Oven.
        if item in explicit:
            row = explicit[item]
        elif item in base and base[item]['implemented_item']:
            row = {"target": "cnk:" + item, "reason": "Same item or dish already exists in Crop & Kettle."}
        else:
            continue
        namespace, target = row["target"].split(":", 1)
        if namespace != "cnk" or target not in base:
            raise ValueError(f"Unresolved canonical item: {item} -> {row['target']}")
        aliases[item] = dict(row, status="planned", canonical_name=base[target]["name"])
    return aliases


def canonical(identifier, aliases):
    if identifier=='minecraft:chain':return 'minecraft:iron_chain'
    if identifier.startswith("farmersdelight:"):
        item = identifier.split(":", 1)[1]
        from feast_states import FEASTS
        if item in FEASTS:return NS+':whole_'+item
        if item=="cooking_pot":return NS+":camp_oven"
        return aliases[item]["target"] if item in aliases else NS + ":" + item
    return identifier


def generated_resources(kind):
    resources = {}
    # Main overrides generated resources just as it does in the upstream build.
    for tree in [FD / "src/generated/resources/data", FD / "src/main/resources/data"]:
        for path in tree.glob("*/" + kind + "/**/*"):
            if path.is_file():
                relative = path.relative_to(tree)
                identifier = relative.parts[0] + ":" + Path(*relative.parts[1 + len(Path(kind).parts):]).with_suffix("").as_posix()
                resources[identifier] = path
    return resources


def inventory():
    registry_path = FD / "src/main/java/vectorwing/farmersdelight/common/registry/ModItems.java"
    registry = registry_path.read_text(encoding="utf-8")
    visible = re.findall(r'registerWithTab\("([a-z0-9_]+)"', registry)
    if len(visible) != len(set(visible)):
        raise ValueError("Duplicate upstream item registration")
    hidden = re.findall(r'registerHidden\("([a-z0-9_]+)"', registry)
    aliases = build_aliases(visible, cnk_items())
    language = read_json(FD / "src/main/resources/assets/farmersdelight/lang/en_us.json")
    items = []
    for item in visible:
        label = language.get("item.farmersdelight." + item, language.get("block.farmersdelight." + item))
        if label is None:
            raise ValueError(f"Missing upstream display name: {item}")
        from feast_states import FEASTS
        variant=item in FEASTS and item in aliases
        items.append({"upstream": "farmersdelight:" + item, "name": label, "canonical": canonical("farmersdelight:" + item, aliases), "kind": "cnk_preparation_state" if variant else "reuse_cnk" if item in aliases else "new", "canonical_family":aliases[item]['target'] if variant else None,"status": "planned"})
    recipes = []
    for identifier, path in sorted(generated_resources("recipe").items()):
        recipe = read_json(path)
        recipes.append({"id": identifier, "type": recipe["type"], "source": path.relative_to(FD).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "status": "pending_conversion"})
    advancements = [{"id": identifier, "source": path.relative_to(FD).as_posix(), "status": "pending_conversion"} for identifier, path in sorted(generated_resources("advancement").items())]
    structures = [{"id": identifier, "source": path.relative_to(FD).as_posix(), "status": "pending_conversion"} for identifier, path in sorted(generated_resources("structure").items())]
    return {"name": "Farmstead Feast", "namespace": NS, "minecraft": "26.3", "items": items, "hidden_items": hidden, "deprecated_registry_aliases": {"BASKET": "BAMBOO_BASKET"}, "merges": aliases, "recipes": recipes, "advancements": advancements, "structures": structures, "totals": {"visible_items": len(items), "canonical_cnk_merges": len(aliases), "new_item_concepts": len(items) - len(aliases), "recipes": len(recipes), "advancements": len(advancements), "structures": len(structures)}, "recipe_types": dict(Counter(r["type"] for r in recipes))}


def main():
    catalog = inventory()
    write_json(ROOT / "reports/content-catalog.json", catalog)
    sources = []
    for project, root in [("crop-and-kettle", CNK), ("farmers-delight", FD)]:
        for path in sorted(root.rglob("*")):
            if path.is_file() and ".git" not in path.relative_to(root).parts:
                sources.append({"project": project, "path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    write_json(ROOT / "reports/source-inventory.json", {"source": "User-supplied local repositories", "files": sources})
    lines = ["# Farmstead Feast merge log", "", "These entries define the canonical-content plan. The status column distinguishes a decision from an implemented and tested feature.", "", "| Farmer's Delight | Canonical content | Decision | Status |", "| --- | --- | --- | --- |"]
    for source, row in sorted(catalog["merges"].items()):
        lines.append(f"| {source} | {row['target']} ({row['canonical_name']}) | {row['reason']} | {row['status']} |")
    lines += ["", "## Reversed decisions", "", "- FD Cooking Pot no longer maps to CNK Cooking Pot. The user explicitly requested a separate Camp Oven: original FD assets, six ingredient slots and dedicated book art; keep the original CNK station and its pages.", "- Cabbage, cabbage leaves and cabbage seeds stay separate from lettuce and its seeds. A shared leafy-green recipe role does not establish item identity.", "- Cabbage rolls stay separate from lettuce wraps; preserve the named plant and its preparation.", "- Fried Egg uses the actual CNK native-recipe item. The earlier audit overlooked native JSON results; the duplicate FF egg is removed and old inventory copies migrate to CNK.", "", "The skillet mapping now extends CNK's Pan; connected-player validation and client flipping/progress remain pending. Canonical item selections do not mark every associated source recipe or mechanic complete.", "", "Cooked meat remains separate from raw prepared meat. Feast placement and servings remain explicit integration tasks even when their item maps to an existing dish.", "", "All new crops must pass planting, growth, bonemeal, ordinary harvest, scythe bulk harvest/replant, immature-crop preservation, break cleanup, and per-player cookbook discovery checks.", ""]
    lines += ['', '## Implemented in 0.10.0-dev', '',
        '- FD skillet cooking also uses the attached skillet on CNK stoves: all 16 FD/vanilla campfire routes, canonical outputs and source skillet durations. Original hopper input and finishing behavior stay in place. Cooking pots, panless stoves and ovens are excluded.',
        '- FD Flint Knife maps to CNK Stone Knife. Four source knife crafting patterns produce canonical CNK tools, retaining their name, stats, durability and repair materials. Source ingredient unlock conditions remain intact. Flint crafting and butcher loot now use Stone Knife; no duplicate tool is added.', '']
    (ROOT / "MERGE-LOG.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(catalog["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
