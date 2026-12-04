"""Run the upstream recipe compiler with a minimal local pack adapter.

This leaves the supplied repository untouched and needs only Python 3.11.
It does not replace beet for upstream development. It provides a private build
of the exact supplied CNK data/assets for integration testing when PyPI is offline.
"""

from __future__ import annotations

import __future__
import ast
import copy
import json
import logging
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

from png_image import Image, Raster


class JsonResource:
    scope = ""

    def __init__(self, data):
        self.data = data


def resource(name, scope):
    return type(name, (JsonResource,), {"scope": scope})


Advancement = resource("Advancement", "advancement")
Font = resource("Font", "font")
FunctionTag = resource("FunctionTag", "tags/function")
ItemModel = resource("ItemModel", "items")
Language = resource("Language", "lang")
LootTable = resource("LootTable", "loot_table")
LootTableTag = resource("LootTableTag", "tags/loot_table")
Model = resource("Model", "models")


class Function(JsonResource):
    scope = "function"

    def __init__(self, lines):
        self.lines = lines.splitlines() if isinstance(lines, str) else list(lines)


class Texture(JsonResource):
    scope = "textures"

    def __init__(self, image):
        self.image = image


class RecipeDefinition(JsonResource):
    scope = "cnk_recipe"


class ResourceMap(dict):
    def __init__(self, root: Path, resource_class):
        super().__init__()
        self.root, self.resource_class = root, resource_class

    def __missing__(self, key):
        namespace, name = key.split(":", 1)
        cls = self.resource_class
        suffix = ".mcfunction" if cls is Function else ".png" if cls is Texture else ".json"
        path = self.root / namespace / cls.scope / (name + suffix)
        if cls is Function:
            obj = Function(path.read_text(encoding="utf-8"))
        elif cls is Texture:
            obj = Texture(Raster.open(path))
        else:
            obj = cls(json.loads(path.read_text(encoding="utf-8")))
        self[key] = obj
        return obj

    def get(self, key, default=None):
        try:
            return self[key]
        except FileNotFoundError:
            return default


class Pack:
    def __init__(self, root: Path, asset=False):
        self.root = root
        self.classes = [Font, ItemModel, Language, Model, Texture] if asset else [Advancement, Function, FunctionTag, LootTable, LootTableTag, RecipeDefinition]
        self.maps = {cls: ResourceMap(root, cls) for cls in self.classes}
        for name, cls in {"advancements": Advancement, "functions": Function, "function_tags": FunctionTag, "loot_tables": LootTable, "loot_table_tags": LootTableTag, "fonts": Font, "item_models": ItemModel, "languages": Language, "models": Model, "textures": Texture}.items():
            if cls in self.maps:
                setattr(self, name, self.maps[cls])

    def __getitem__(self, key):
        return self.maps[key]

    def __setitem__(self, key, value):
        self.maps[type(value)][key] = value

    def write(self, output: Path):
        shutil.copytree(self.root, output, dirs_exist_ok=True)
        for cls, mapping in self.maps.items():
            if cls is RecipeDefinition:
                continue
            for key, obj in mapping.items():
                namespace, name = key.split(":", 1)
                suffix = ".mcfunction" if cls is Function else ".png" if cls is Texture else ".json"
                path = output / namespace / cls.scope / (name + suffix)
                path.parent.mkdir(parents=True, exist_ok=True)
                if cls is Function:
                    path.write_text("\n".join(obj.lines) + "\n", encoding="utf-8")
                elif cls is Texture:
                    obj.image.save(path)
                else:
                    path.write_text(json.dumps(obj.data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        for directory in output.glob("*/cnk_recipe"):
            shutil.rmtree(directory)


def flatten_functions(root: Path):
    def compact(line):
        quote, escaped, pending, result = None, False, False, []
        for char in line.strip():
            if quote:
                result.append(char)
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
            elif char.isspace():
                pending = True
            else:
                if pending and result:
                    result.append(" ")
                pending = False
                result.append(char)
                if char in ('"', "'"):
                    quote = char
        return "".join(result)

    for path in root.rglob("*.mcfunction"):
        source = path.read_text(encoding="utf-8")
        source = re.sub(r"\\\r?\n[ \t]*", "", source)
        source = "\n".join(compact(line) for line in source.splitlines()) + "\n"
        path.write_text(source, encoding="utf-8")


def compile_base(project: Path, upstream: Path, output: Path):
    output = output.resolve()
    safe_root = (project / ".cache").resolve()
    if safe_root not in output.parents:
        raise ValueError("Private base builds must stay under this project's .cache")
    if output.exists():
        shutil.rmtree(output)
    data = Pack(upstream / "cnk/data")
    assets = Pack(upstream / "cnk/assets", asset=True)
    for path in sorted((upstream / "cnk/data/cnk/cnk_recipe").glob("*.json")):
        recipe = dict(quantity=None, loot_table=None, plateable=False)
        recipe.update(json.loads(path.read_text(encoding="utf-8")))
        data[RecipeDefinition]["cnk:" + path.stem] = RecipeDefinition(SimpleNamespace(**recipe))
    source = (upstream / "cnk/plugins/recipes.py").read_text(encoding="utf-8")
    # Python 3.12 permits a nested same-quote f-string used by this one line.
    # Equivalent syntax lets the unchanged compiler algorithm run under 3.11.
    lines = source.splitlines()
    for i, line in enumerate(lines):
        if "trade_function.append" in line:
            lines[i] = '    trade_function.append("execute if entity @s[advancements={cnk:cookbook/" + recipe.id + "/item=true}] run data modify storage cnk:temp fizz.food_trades append value {loot_table:" + repr(loot_table) + ", count:" + str(count) + "}")'
    tree = ast.parse("\n".join(lines))
    allowed_constants = {"GENERIC_INGREDIENTS", "COOKBOOK_CATEGORIES"}
    kept = [node for node in tree.body if isinstance(node, ast.FunctionDef) or isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in allowed_constants for t in node.targets)]
    blocks_source = ast.parse((upstream / "cnk/plugins/blocks.py").read_text(encoding="utf-8"))
    block_values = next(ast.literal_eval(node.value) for node in blocks_source.body if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "blocks" for t in node.targets))
    environment = {"copy": copy, "LOGGER": logging.getLogger("cnk.compiler"), "Image": Image, "RecipeDefinition": RecipeDefinition, "blocks": block_values}
    for cls in [Advancement, Font, Function, FunctionTag, ItemModel, Language, LootTable, LootTableTag, Model, Texture]:
        environment[cls.__name__] = cls
    module = ast.fix_missing_locations(ast.Module(body=kept, type_ignores=[]))
    exec(compile(module, str(upstream / "cnk/plugins/recipes.py"), "exec", flags=__future__.annotations.compiler_flag), environment)
    environment["generate_recipes"](SimpleNamespace(data=data, assets=assets))
    for name, pack, fmt in [("data-pack", data, [121, 0]), ("resource-pack", assets, [97, 1])]:
        target = output / name
        target.mkdir(parents=True, exist_ok=True)
        pack.write(target / ("data" if name == "data-pack" else "assets"))
        flatten_functions(target)
        (target / "pack.mcmeta").write_text(json.dumps({"pack": {"min_format": fmt, "max_format": fmt, "description": "Crop & Kettle"}}, indent=2), encoding="utf-8")
    return output
