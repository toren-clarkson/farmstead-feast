"""Import food preparations while retaining base items, stations and book pages."""

from __future__ import annotations

import json
from collections import Counter

from catalog import CNK, FD, NS, ROOT, canonical, generated_resources, inventory, read_json, write_json
from food_content import add_discovery, add_foods
from ingredients import Ingredients, ingredient_pattern, MUSHROOMS
from recipe_compiler import compile_pot, shared_consumption
from vanilla_icons import vanilla_icons
from generic_ingredients import generic_ingredients
from book_layout import grid_input_pages
from book_groups import book_groups


class Book:
    def __init__(self, addon, available):
        self.addon, self.available = addon, available
        from food_book import FoodBook
        self.food_filter=FoodBook(addon)
        self.station_fonts = {}
        addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','kind':'vanilla_localization_key_fix','source':'Target Minecraft block/item localization keys and original CNK icon glyphs.','detail':'Use actual block.* keys for placeable vanilla food/item names; reuse original icon pixels/font and built-in translations.'})
        self.base = read_json(CNK / "cnk/assets/cnk.book/lang/en_us.json")
        self.base.update({"book.item.cnk." + read_json(p)["id"]: "" for p in (CNK / "cnk/data/cnk/cnk_recipe").glob("*.json")})
        self.added_icons = read_json(addon.rp / f"assets/{NS}/lang/en_us.json")
        template = (CNK / "cnk/data/cnk/function/cookbook/builder/template.mcfunction").read_text(encoding="utf-8")
        template = template.replace('"value":{"translate":$(source_key)}', '"value":{"translate":$(source_key),"font":"minecraft:default"}')
        from book_art import install_source_marker
        install_source_marker(addon)
        old = '{"translate":"book.$(page_name)","font":"$(recipe_icon_font)"}'
        new = '{"translate":"book.$(page_name)","font":"$(recipe_icon_font)","hover_event":{"action":"show_text","value":[{"translate":$(page_name)},{"text":" x$(result_count)"}]}}'
        if old not in template:
            raise ValueError("Upstream book result template changed")
        addon.function("cookbook/recipe_template", template.replace(old, new))
        addon.function("cookbook/grid_template", template.replace(old, new).replace('"font":"cnk.book:base","shadow_color"', f'"font":"{NS}:grid_page","shadow_color"'))
        addon.function("cookbook/recipe_open", [f"function {NS}:cookbook/build_layout with storage cnk:temp cookbook.data", "data modify storage cnk:temp cookbook.data.result_count set from storage cnk:temp cookbook.current_page.result_count"] + [f'execute if data storage cnk:temp cookbook.data{{ingredient_count:{n}}} run return run function {NS}:cookbook/grid_template with storage cnk:temp cookbook.data' for n in range(6,10)] + [f"function {NS}:cookbook/recipe_template with storage cnk:temp cookbook.data"])
        addon.function("cookbook/build_layout", [f'execute if data storage cnk:temp cookbook.data{{ingredient_count:{n}}} run return run function {NS}:cookbook/builder/{n}/main' for n in range(6,10)] + ["$function cnk:cookbook/builder/$(ingredient_count)/main"])

    def entry(self, item):
        namespace, name = item.split(":", 1)
        prefixes=('item','block')
        if namespace=='minecraft' and name in read_json(ROOT/'config/vanilla-block-labels.json')['block_items']:
            prefixes=('block','item')
            key='book.block.minecraft.'+name
            original='book.item.minecraft.'+name
            if key not in self.base and original in self.base:
                # Keep original icon pixels/font; fix its semantic localization
                # and discovery key so every client language uses the block name.
                self.base[key]=self.base[original]
                path=self.addon.rp/f'assets/{NS}/lang/en_us.json'
                language=read_json(path);language[key]=self.base[key];write_json(path,language)
            elif key not in self.added_icons and original in self.added_icons:
                self.added_icons[key]=self.added_icons[original]
                path=self.addon.rp/f'assets/{NS}/lang/en_us.json'
                language=read_json(path);language[key]=self.added_icons[key];write_json(path,language)
        if namespace == NS:
            return {"key": f"item.{NS}.{name}", "font": f"{NS}:icons"}
        # Translations are global across asset namespaces. Preserve original
        # icons/fonts for canonical items used by Brewer's Digest as well.
        for prefix in prefixes:
            key=f'{prefix}.{namespace}.{name}'
            if 'book.'+key in self.base:
                if namespace=='minecraft':add_discovery(self.addon,item,vanilla=True,key=key)
                return {'key':key,'font':'cnk.book:icons'}
        for prefix in prefixes:
            key = f"{prefix}.{namespace}.{name}"
            if 'book.' + key in self.added_icons:
                if namespace == "minecraft":
                    add_discovery(self.addon, item, vanilla=True, key=key)
                return {"key": key, "font": f"{NS}:icons"}
        for prefix in prefixes:
            key = f"{prefix}.{namespace}.{name}"
            if "book." + key in self.base:
                if namespace == "minecraft":
                    add_discovery(self.addon, item, vanilla=True, key=key)
                return {"key": key, "font": "cnk.book:icons"}
        raise KeyError("Missing existing cookbook icon: " + item)

    def group(self, options):
        if options == MUSHROOMS:
            return {"key": "item.cnk.any_mushroom", "font": "cnk.book:icons"}
        if {"cnk:corn", "cnk:lettuce", NS + ":onion"} <= options:
            return {"key": "item.cnk.any_vegetable", "font": "cnk.book:icons"}
        # Match the base book's convention of illustrating a canonical ingredient
        # while the runtime accepts its compatible variants.
        egg_group="minecraft:egg" in options and len(options)>1 and set(options)<={"minecraft:egg","minecraft:blue_egg","minecraft:brown_egg","minecraft:turtle_egg","minecraft:sniffer_egg"}
        ordered = sorted(options, key=lambda item: (-1 if egg_group and item=="minecraft:egg" else 0 if item.startswith("cnk:") else 1 if item.startswith(NS + ":") else 2, item))
        entries = []
        for item in ordered:
            try:
                entries.append(self.entry(item))
            except KeyError:
                continue
        if entries:
            result=dict(entries[0], alternatives=entries) if len(entries)>1 else entries[0]
            if egg_group:result["representative"]="item.minecraft.egg"
            return result
        raise KeyError("No upstream book icon for ingredient group: " + repr(sorted(options)))

    def register(self, recipe, result, groups, station, category, count, compress=False):
        from book_categories import category as section
        category=section(self.addon,result,category)
        if station in {"crafting_table", "furnace", "smoker", "blast_furnace"}:
            return False
        if not self.food_filter.keep(recipe,result,groups):
            return False
        units = [1] * len(groups)
        if compress:
            grouped = Counter(tuple(sorted(group)) for group in groups)
            groups = [frozenset(group) for group in grouped]
            units = list(grouped.values())
        if len(groups) > 9:
            raise ValueError("Book page needs a deliberate layout for more than nine inputs")
        ingredients = [self.group(group) for group in groups]
        for entry, number in zip(ingredients, units):
            if number > 1:
                entry['units'] = number
        entry = self.entry(result)
        self.addon.function(f"cookbook/recipes/{recipe}/register", [
            "execute store result storage cnk:temp register.page_number int 1 run scoreboard players get $global_cookbook_page cnk.dummy",
            f'data modify storage cnk:temp register.tool set value "cnk.{station}"',
            f'data modify storage cnk:temp register.tool_font set value "{self.station_fonts.get(station, NS+":grid_page" if len(groups)>=6 else "cnk.book:base")}"',
            f'data modify storage cnk:temp register.page_name set value "{entry["key"]}"',
            f'data modify storage cnk:temp register.recipe_icon_font set value "{entry["font"]}"',
            "data modify storage cnk:temp register.ingredients set value " + json.dumps(ingredients),
            f"data modify storage cnk:temp register.result_count set value {count}",
            f'data modify storage cnk:temp register.dialog_function set value "{NS}:cookbook/recipe_open"',
            f'data modify storage cnk:temp register.source set value {{key:"{NS}.source",font:"{NS}:book_source"}}',
            f"data remove storage {NS}:temp saved_page_lookup",
            f'data modify storage {NS}:temp saved_page_lookup set from storage cnk:cookbook page_lookup."{entry["key"]}"',
            "function cnk:cookbook/pages/register",
            f'execute if data storage {NS}:temp saved_page_lookup run data modify storage cnk:cookbook page_lookup."{entry["key"]}" set from storage {NS}:temp saved_page_lookup',
        ])
        self.addon.tag("cnk", "function", "addons/cookbook/" + category, [f"{NS}:cookbook/recipes/{recipe}/register"])
        return True


def import_foods(addon):
    catalog = inventory()
    aliases = catalog["merges"]
    metadata, available = add_foods(addon, aliases)
    from trails_tales import available_names
    available.update(available_names())
    from more_delight import available_names as more_names
    available.update(more_names())
    from ends_delight import available_names as end_names
    available.update(end_names())
    from barbeques_delight import available_names as bbq_names
    available.update(bbq_names())
    from vintage_delight import available_names as vintage_names
    available.update(vintage_names())
    from veggies_delight import available_names as veggie_names
    available.update(veggie_names())
    from dumplings_delight import available_names as dumpling_names
    available.update(dumpling_names())
    from cabbage import cabbage
    cabbage(addon)
    from consumer_items import consumer_items
    consumer_report=consumer_items(addon)
    available.update(consumer_report['additional_items'])
    from feasts import assets as feast_assets
    feast_report=feast_assets(addon,aliases)
    available.update(feast_report['available'])
    from egg_integration import native_egg,egg_book
    native_egg(addon)
    vanilla_icons(addon)
    generic_ingredients(addon)
    grid_input_pages(addon)
    book_groups(addon)
    resolver, book = Ingredients(aliases), Book(addon, available)
    from rice import rice_items
    rice_report=rice_items(addon,book)
    book.food_filter.food.update(row['item'] for row in feast_report['definitions'])
    book.register('horse_feed',NS+':horse_feed',[{'minecraft:hay_block'},{'minecraft:apple'},{'minecraft:apple'},{'minecraft:golden_carrot'}],'crafting_table','staple',1,compress=True)
    egg_book(addon,book)
    shared_consumption(addon)
    decisions, compiled_signatures, active = [], {}, []
    recipes = generated_resources("recipe")
    discover = {}
    for name, path in generated_resources("advancement").items():
        data = read_json(path)
        for recipe in data.get("rewards", {}).get("recipes", []):
            discover.setdefault(recipe, []).append({"id": name, "criteria": data.get("criteria", {}), "requirements": data.get("requirements")})

    for identifier, path in sorted(recipes.items()):
        source = read_json(path)
        output = source.get("result")
        if not isinstance(output, dict) or "id" not in output:
            continue
        original = output["id"]
        if not original.startswith("farmersdelight:") or original.split(":")[1] not in metadata:
            continue
        item = original.split(":", 1)[1]
        row = {"source_recipe": identifier, "source_type": source["type"], "source_advancements": discover.get(identifier, []), "canonical_output": canonical(original, aliases)}
        if item in aliases:
            row.update(status="retained_cnk", target=aliases[item]["target"], reason=aliases[item]["reason"])
            decisions.append(row)
            continue
        if item == "onion":
            row.update(status="pending", reason="Crate unpacking belongs to the storage-block integration; cultivation already exists.")
            decisions.append(row)
            continue
        if source["type"] in {"minecraft:smelting", "minecraft:smoking", "minecraft:campfire_cooking"}:
            row.update(status="pending_station", reason="Keep this original heating station and cooking duration; never substitute the cooking pot.")
            decisions.append(row)
            continue
        if source["type"] != "farmersdelight:cooking":
            row.update(status="pending", reason="Requires mixing, shaped assembly or special-item integration.")
            decisions.append(row)
            continue
        if metadata[item]["special_consumer"]:
            row.update(status="pending", reason="Special consumer behavior must accompany the survival recipe.")
            decisions.append(row)
            continue
        raw = source.get("ingredients", [source["ingredient"]] if "ingredient" in source else [])
        try:
            groups = [resolver.resolve(value) for value in raw]
            if metadata[item]["remainder"]:
                groups.append(frozenset({metadata[item]["remainder"]}))
            if any(v.startswith(NS + ":") and v.split(":")[1] not in available for group in groups for v in group):
                raise ValueError("Ingredient depends on a feature outside the implemented food definitions")
            if len(groups) > 6:
                raise ValueError("More than six book inputs including the serving container; needs deliberate adaptation")
            # Validate every book entry before emitting runtime files.
            for group in groups:
                book.group(group)
            signature = (tuple(sorted(tuple(sorted(g)) for g in groups)), item, output.get("count", 1))
            if signature in compiled_signatures:
                row.update(status="duplicate_source_recipe", target=compiled_signatures[signature], reason="Identical source cooking-pot recipe.")
            else:
                recipe_id = identifier.split(":")[1]
                quantity = output.get("count", 1)
                compile_pot(addon, recipe_id, groups, f"{NS}:food/{item}", quantity, source.get('cookingtime', 200), metadata[item]['remainder'])
                book.register(recipe_id, NS + ":" + item, groups, "cooking_pot", "staple" if item.startswith("cooked_") or item in {"tomato_sauce", "beef_patty", "smoked_ham"} else "hearty", quantity)
                compiled_signatures[signature] = f"{NS}:recipes/pot/{recipe_id}/check"
                row.update(status="implemented", target=compiled_signatures[signature], accepted_ingredients=[sorted(g) for g in groups], quantity=quantity, cooking_ticks=source.get('cookingtime', 200))
                active.append(row)
        except (KeyError, ValueError) as error:
            row.update(status="pending", reason=str(error))
        decisions.append(row)
    cutting = import_cutting(addon, aliases, resolver, book, available)
    from skillet import skillet
    pan = skillet(addon, aliases, resolver, book, available)
    from feasts import sounds as feast_sounds
    feast_sounds(addon)
    from basic_tools import basic_tools
    basic_tool_report = basic_tools(addon, book)
    from shared_food import shared_food
    shared_report = shared_food(addon,aliases,resolver,book,available)
    from native_food import native_food
    from heating_art import heating_art
    heating_art(addon,book)
    native_report = native_food(addon,aliases,resolver,book,available)
    from station_recipes import station_recipes,campfire_icon
    campfire_icon(addon,book)
    station_report=station_recipes(addon,resolver,book)
    from assembly import import_assembly
    assembly = import_assembly(addon, aliases, resolver, book, available, metadata)
    from cabinets import cabinets
    cabinet_report = cabinets(addon)
    from crates import crates
    crate_report = crates(addon)
    from tatami import tatami
    tatami_report=tatami(addon)
    crate_report['available']+=tatami_report['available']
    from mats import mats
    mat_report=mats(addon)
    crate_report['available']+=mat_report['available']
    from baskets import baskets
    basket_report=baskets(addon)
    crate_report['available']+=basket_report['available']
    from canvas_signs import signs
    sign_report=signs(addon)
    from backstabbing import backstabbing
    backstabbing(addon)
    from ropes import ropes
    rope_report=ropes(addon)
    from tomatoes import tomatoes
    tomato_report=tomatoes(addon)
    crate_report['available']+=rope_report['available']
    from soils import soils
    from colonies import colonies
    soil_report=soils(addon)
    colony_report=colonies(addon)
    from wild_plants import wild_plants
    wild_report=wild_plants(addon,aliases)
    book.food_filter.food.update(NS+':'+name for name in wild_report['available'] if name!='sandy_shrub')
    crate_report['available']+=soil_report['available']+colony_report['available']+wild_report['available']
    from materials import install_materials
    materials = install_materials(addon, aliases, book)
    from paper_recipes import paper_recipes
    handled={r['source_recipe'] for r in native_report['implemented']+basic_tool_report['recipes']+station_report['implemented']}
    handled.add('farmersdelight:skillet')
    handled.add('farmersdelight:horse_feed')
    paper_report=paper_recipes(addon,aliases,resolver,book,available | set(cabinet_report['available']) | set(crate_report['available']) | set(sign_report['available']) | set(materials['material_items']),metadata,handled-{'farmersdelight:horse_feed'})
    from wild_plants import stew_recipes
    paper_report['implemented']+=stew_recipes(addon)
    consumer_report['recipes'][0]['status']='implemented'
    consumer_report['recipes'][0]['remaining']=[]
    addon.changes.append({"path": f"data/{NS}/function/cookbook/recipe_template.mcfunction", "kind": "derived_quantity_tooltip", "source": "Existing Crop & Kettle recipe template and upstream recipe result counts", "detail": "Keep page geometry, fonts, navigation and ingredient discovery; add only a multiplication mark and the source result count to the result hover text."})
    assembled = {row['source_recipe']: row for row in assembly['implemented']}
    for row in decisions:
        if row['source_recipe'] in assembled:
            row.update(status='implemented_assembly', target=f'{NS}:recipes/assembly/' + row['source_recipe'].split(':',1)[1] + '/check')
        for report_rows, status in [(shared_report['implemented'],'implemented_shared_pot'),(native_report['implemented'],'implemented_native')]:
            for integrated in report_rows:
                if integrated['source_recipe']==row['source_recipe']:
                    row.update(status=status,target=integrated.get('recipe',integrated['canonical_output']))
    report = {"food_definitions": sorted(available), "implemented_pot_recipes": active, "recipe_decisions": decisions, "cutting": cutting, "pan": pan, "assembly": assembly, "summary": {"food_definitions": len(available), "new_pot_recipes": len(active), "cutting_recipes": len(cutting["implemented"]), "pan_recipes": len(pan['recipes']), "assembly_recipes": len(assembly['implemented']), "pot_decisions": dict(Counter(row["status"] for row in decisions))}, "limitations": ["Several food definitions still depend on future survival acquisition or special consumer/feast systems; definitions alone do not mark those features complete.", "Book pages follow the base convention of showing a canonical ingredient icon for compatible alternatives; every accepted alternative is listed per recipe in this report."]}
    report['materials'] = materials
    report['cabinets'] = cabinet_report
    report['crates'] = crate_report
    report['tatami'] = tatami_report
    report['mats']=mat_report
    report['baskets']=basket_report
    report['canvas_signs']=sign_report
    report['ropes']=rope_report
    report['tomatoes']=tomato_report
    report['rice']=rice_report
    report['soils']=soil_report
    report['colonies']=colony_report
    report['wild_plants']=wild_report
    report['basic_tools'] = basic_tool_report
    report['shared_food'] = shared_report
    report['native_food'] = native_report
    report['station_recipes']=station_report
    report['paper_recipes']=paper_report
    report['consumer_effects']=consumer_report
    report['feasts']=feast_report
    report['summary']['paper_native_recipes']=len(paper_report['implemented'])
    report['summary']['station_crafting_alternatives']=len(station_report['implemented'])
    report['summary']['native_food_recipes'] = len(native_report['implemented'])
    report['summary']['shared_pot_alternatives'] = len(shared_report['implemented'])
    report['summary']['material_cutting_recipes'] = len(materials['implemented'])
    report['summary']['material_items'] = len(materials['material_items'])
    report['summary']['salvaging_recipes'] = materials['salvaging']['implemented_count']
    from camp_oven import camp_oven
    report['camp_oven']=camp_oven(addon,aliases,resolver,book,available,metadata)
    from trails_tales import install as trails_tales
    trails_tales(addon,book,report)
    from nethers_delight import install as nether_foods
    nether_foods(addon,book,report)
    from more_delight import install as more_foods
    more_foods(addon,book,report)
    from ends_delight import install as end_foods
    end_foods(addon,book,report)
    from barbeques_delight import install as barbeque_foods
    barbeque_foods(addon,book,report)
    from vintage_delight import install as vintage_foods
    vintage_foods(addon,book,report)
    from veggies_delight import install as veggie_foods
    veggie_foods(addon,book,report)
    from dumplings_delight import install as dumpling_foods
    dumpling_foods(addon,book,report)
    from food_book import filter_original_pages
    filter_original_pages(addon,book.food_filter)
    report['cookbook_filter']={'removed_pages':book.food_filter.removed,'gameplay_recipes_removed':0}
    addon.changes.extend([{'path': 'data/farmstead_feast/function/cookbook/*template.mcfunction', 'kind': 'shared_quantity_encoding_fix', 'source': 'Observed Camp Oven hover and previous UTF-8 template reread with Windows default encoding.', 'detail': 'Read derived templates explicitly as UTF-8 and use ASCII xN in shared output hovers, preserving source yields and names.'}, {'path': 'data/farmstead_feast/loot_table/materials/canvas.json', 'kind': 'source_material_and_native_crafting', 'source': 'FD ModItems.CANVAS and generated canvas, book_from_canvas, painting_from_canvas, scaffolding_from_canvas, lead_from_straw, packed_mud_from_straw and paper_from_tree_bark recipes.', 'detail': 'Keep original Canvas name/texture, non-edible/non-compostable behavior and source DataMaps 400-tick fuel, exact recipe patterns/yields and ingredient identities. Native recipe book only; no extra cookbook prose/pages.'}])
    addon.changes.extend([{'path': 'assets/farmstead_feast/lang/en_us.json', 'kind': 'user_requested_camp_page_simplification', 'source': 'User image 1 and existing CNK ingredient frames/navigation.', 'detail': 'Center contiguous 3x2 ingredients, remove pot/horizontal arrow, preserve scoop/container coordinates and the single bottom result.'}, {'path': 'data/farmstead_feast/advancement/main/root.json', 'kind': 'target_version_asset_identifier', 'source': 'Original FD minecraft:textures/block/bricks.png and target 26.3 ClientAsset.ResourceTexture.', 'detail': 'Use minecraft:block/bricks so the client resolves the same FD brick background.'}, {'path': 'plugin/src/main/java/io/farmsteadfeast/FarmsteadFeast.java', 'kind': 'native_recipe_book_grouping', 'source': 'Native Java recipe group behavior and canonical output identities.', 'detail': 'All imported native variants share the canonical output group; preserve ingredient patterns, counts and discovery conditions.'}])
    addon.changes.append({'path':'plugin/src/main/java/io/farmsteadfeast/CampOvens.java','kind':'shared_metadata_and_tooltip_fix','source':'Observed native break/pickup and texture profile before/after Bukkit SkullMeta conversion.','detail':'Edit item PDC directly, preserve texture profiles and custom names/stored meals, and repair carried oven profiles on join. Hide filler tooltips; native client slot highlights require a client mod for selective suppression.'})
    addon.changes.extend([
        {'path':'plugin/src/main/java/io/farmsteadfeast/Cabinets.java','kind':'outside_block_display_lighting','source':'Observed dark cabinet display in daylight and native display brightness sampling inside its opaque barrel carrier.','detail':'Sample adjacent block/sky light for the display, keeping the original textures and source shading. Update with ambient light changes; do not force full brightness or emit world light.'},
        {'path':'plugin/src/main/java/io/farmsteadfeast/RecipeBookVisuals.java','kind':'native_recipe_book_craftability','source':'Vanilla 26.3 RecipeDisplayEntry.canCraft and ingredient stream codec, plus Paper StackedItemContents native predicate support.','detail':'Send component-aware server craftability to the native recipe book while retaining original ingredient/result previews, canonical grouping, discovery, flags and actual recipe validation. Refresh after inventory or crafting-grid changes; unrelated custom foods sharing a base carrier cannot count as slices.'}])
    report['summary']['straw_harvest_sources'] = len(materials['straw']['sources'])
    write_json(addon.destination / "food-integrations.json", report)
    write_json(addon.destination.parent / "reports/food-integrations.json", report)
    return report


def import_cutting(addon, aliases, resolver, book, available):
    base = {}
    for path in (CNK / "cnk/data/cnk/cnk_recipe").glob("*.json"):
        data = read_json(path)
        if data["tool"] == "cutting_board" and len(data["ingredients"]) == 1:
            base[data["ingredients"][0]] = "cnk:" + data["id"]
    dispatch, extras, active, retained, pending = [], [], [], [], []
    for identifier, path in sorted(generated_resources("recipe").items()):
        source = read_json(path)
        if source["type"] != "farmersdelight:cutting":
            continue
        try:
            inputs = resolver.resolve(source["ingredients"][0])
            outputs = []
            for part in source["result"]:
                value = part["item"]
                item_id = value if isinstance(value, str) else value["id"]
                count = part.get("count", 1) if isinstance(value, str) else value.get("count", 1)
                outputs.append({"item": canonical(item_id, aliases), "count": count, "chance": part.get("chance", 1)})
            if not any(part["item"].startswith(NS + ":") or part["item"].startswith("cnk:") for part in outputs) and not any(item.startswith(NS + ':') for item in inputs):
                continue
            if any(item.startswith(NS + ":") and item.split(":")[1] not in available for item in inputs | {p["item"] for p in outputs}):
                continue
            # Food cuts use knives. Axe, shear and block-decomposition recipes
            # remain with the future material/tool integration.
            knife = "knife" in json.dumps(source.get("tool", {}))
            if not knife:
                continue
            recipe_id = identifier.split(":")[1]
            if len(inputs) == 1 and all(part["item"] in inputs for part in outputs):
                retained.append({"source_recipe": identifier, "canonical_input": next(iter(inputs)),
                                 "canonical_output": outputs[0]["item"], "secondary_outputs": [],
                                 "reason": "Source cutting step collapses to the same canonical item; omit it to prevent item multiplication."})
                continue
            existing = len(inputs) == 1 and base.get(next(iter(inputs))) == outputs[0]["item"]
            drops = outputs[1:] if existing else outputs
            if existing:
                retained.append({"source_recipe": identifier, "canonical_input": next(iter(inputs)), "canonical_output": outputs[0]["item"], "secondary_outputs": drops})
            else:
                book.register(recipe_id, outputs[0]["item"], [inputs], "cutting_board", "staple" if not outputs[0]["item"].endswith("slice") else "desserts", outputs[0]["count"])
            pools = []
            for part in drops:
                namespace, name = part["item"].split(":", 1)
                value = f"cnk:food/{name}" if namespace == "cnk" else f"{NS}:food/{name}"
                entry = {"type": "minecraft:item", "name": part["item"]} if namespace == "minecraft" else {"type": "minecraft:loot_table", "value": value}
                entry["modifier"] = [{"type": "minecraft:set_count", "count": part["count"]}]
                if part["chance"] < 1:
                    entry["condition"] = {"type": "minecraft:random_chance", "chance": part["chance"]}
                pools.append({"rolls": 1, "entries": [entry]})
            if not pools:
                continue
            addon.json(f"data/{NS}/loot_table/recipe_drops/{recipe_id}.json", {"pools": pools})
            action = [f"loot spawn ~ ~-0.3 ~ loot {NS}:recipe_drops/{recipe_id}"]
            if not existing:
                action.append("function cnk:cutting_board/cut/finish")
            addon.function(f"recipes/{recipe_id}/cut", action)
            for item in sorted(inputs):
                (extras if existing else dispatch).append(f"execute if data storage cnk:temp cutting_board.item{ingredient_pattern(item)} run return run function {NS}:recipes/{recipe_id}/cut")
            if not existing:
                active.append({"source_recipe": identifier, "accepted_ingredients": sorted(inputs), "outputs": outputs})
        except (KeyError, ValueError) as error:
            pending.append({"source_recipe": identifier, "reason": str(error)})
    addon.function("recipes/cutting/byproducts", extras or "return fail")
    addon.function("recipes/cutting/check", [f"execute if score $cut_check cnk.dummy matches 1 run return run function {NS}:recipes/cutting/byproducts", *dispatch])
    addon.tag("cnk", "function", "addons/recipes/cutting_board", [f"{NS}:recipes/cutting/check"])
    return {"implemented": active, "retained_cnk_with_secondary_outputs": retained, "pending": pending}
