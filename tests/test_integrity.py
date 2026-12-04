from __future__ import annotations

import json
import base64
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from catalog import CNK, FD, NS, build_aliases, cnk_items, inventory
from png_image import Raster
from book_layout import tab_positions, bitmap_advance
from ingredients import Ingredients, assign


class CatalogTests(unittest.TestCase):
    def test_all_upstream_registrations_have_one_canonical_identity(self):
        catalog = inventory()
        self.assertEqual(184, len(catalog["items"]))
        self.assertEqual(184, len({i["upstream"] for i in catalog["items"]}))
        for item in catalog["items"]:
            self.assertEqual(item["kind"] == "reuse_cnk", item["canonical"].startswith("cnk:"))
        self.assertEqual(NS + ":cabbage", next(i["canonical"] for i in catalog["items"] if i["upstream"] == "farmersdelight:cabbage"))
        self.assertEqual(NS + ":cabbage_leaf", next(i["canonical"] for i in catalog["items"] if i["upstream"] == "farmersdelight:cabbage_leaf"))

    def test_invalid_merge_source_cannot_disappear_silently(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            build_aliases(["rice"], cnk_items())

    def test_full_local_recipe_inventory_includes_main_resources(self):
        catalog = inventory()
        self.assertEqual(333, len(catalog["recipes"]))
        self.assertEqual(333, len({r["id"] for r in catalog["recipes"]}))
        self.assertEqual(218, len(catalog["advancements"]))
        self.assertEqual(5, len(catalog["structures"]))


class AssetTests(unittest.TestCase):
    def test_station_illustrations_are_transparent_original_palette_pixel_art(self):
        from catalog import CNK
        colors = set()
        for name in ['cooking_pot', 'cutting_board', 'mixing_bowl']:
            source = Raster.open(CNK / f'cnk/assets/cnk.book/textures/icon/item/{name}.png')
            colors.update(tuple(source.pixels[i:i+3]) for i in range(0,len(source.pixels),4) if source.pixels[i+3] >= 128)
        for name in ['pan', 'crafting_table', 'furnace', 'smoker', 'campfire']:
            image = Raster.open(ROOT / f'build/resource-pack/assets/{NS}/textures/book/stations/{name}.png')
            self.assertEqual((64,64), image.size)
            for offset in range(0,len(image.pixels),4):
                alpha = image.pixels[offset+3]
                self.assertIn(alpha, (0,255))
                if alpha:
                    self.assertIn(tuple(image.pixels[offset:offset+3]), colors)
            self.assertEqual(0,image.pixels[3])
        font = json.loads((ROOT / f'build/resource-pack/assets/{NS}/font/icons.json').read_text())
        for provider in font['providers']:
            if provider.get('height') == 64:
                self.assertTrue(provider['file'].startswith(NS + ':book/stations/'))

    def test_extension_advancements_have_separate_roots_and_retain_book_controls(self):
        directory = ROOT / f'build/data-pack/data/{NS}/advancement'
        root = json.loads((directory / 'main/root.json').read_text())
        self.assertEqual('Farmstead Feast', root['display']['title']['text'])
        for path in directory.rglob('*.json'):
            data = json.loads(path.read_text())
            if data.get('parent'):
                self.assertTrue(data['parent'].startswith(NS + ':'), str(path))
        for name, action in [('reset','revoke'),('unlock','grant')]:
            source = (ROOT / f'build/data-pack/data/cnk/function/cookbook/{name}.mcfunction').read_text()
            self.assertIn(f'advancement {action} @s from {NS}:discovery/root',source)

    def test_assembly_counts_and_book_quantities_follow_upstream(self):
        from catalog import generated_resources, read_json
        report = read_json(ROOT / 'reports/food-integrations.json')
        self.assertGreaterEqual(len(report['assembly']['implemented']),27)
        sources = generated_resources('recipe')
        for row in report['assembly']['implemented']:
            original = read_json(sources[row['source_recipe']])
            units = len(original['ingredients']) if 'ingredients' in original else sum(c != ' ' for line in original['pattern'] for c in line)
            self.assertEqual(units,row['ingredient_units'])
            self.assertEqual(original['result'].get('count',1),row['quantity'])
    def test_all_imported_food_item_pixels_and_book_icons_preserve_sources(self):
        report = json.loads((ROOT / 'reports/food-integrations.json').read_text())
        for name in report['food_definitions']:
            if name in report.get('dumplings_delight',{}).get('available',[]):continue  # Source sprites checked by Dumplings tests.
            if name in report.get('veggies_delight',{}).get('available',[]):continue  # Verified against Veggies source models and sprite bytes.
            if name in report.get('vintage_delight',{}).get('available',[]):continue  # Checked against the complete source texture tree in VintageTests.
            source_name = name.removeprefix('whole_') if name.startswith('whole_') else name
            asset_name = 'whole_'+source_name if name.startswith('whole_') or name == 'chocolate_pie' else name
            source = FD / f'src/main/resources/assets/farmersdelight/textures/item/{source_name}.png'
            if name in report.get('trails_tales',{}).get('available',[]):
                source = ROOT / f'full repos/Trail-And-Tales-Delight/src/main/resources/assets/trailandtales_delight/textures/item/{source_name}.png'
            nether_texture=None
            if name in report.get('nethers_delight',{}).get('available',[]):
                from nethers_delight import ASSETS
                nether_texture=json.loads((ASSETS/f'models/item/{name}.json').read_text())['textures']['layer0'].split(':')[1]
                source=ASSETS/f'textures/{nether_texture}.png'
            if name in report.get('moredelight',{}).get('available',[]):
                from more_delight import ASSETS,GENERATED_ASSETS
                model_path=next(root/f'models/item/{name}.json' for root in [ASSETS,GENERATED_ASSETS] if (root/f'models/item/{name}.json').exists())
                nether_texture=json.loads(model_path.read_text(encoding='utf-8'))['textures']['layer0'].split(':')[1]
                source=ASSETS/f'textures/{nether_texture}.png'
            if name in report.get('ends_delight',{}).get('available',[]):
                from ends_delight import ASSETS
                nether_texture=json.loads((ASSETS/f'models/item/{name}.json').read_text(encoding='utf-8'))['textures']['layer0'].split(':')[1]
                source=ASSETS/f'textures/{nether_texture}.png'
            if name in report.get('barbeques_delight',{}).get('available',[]):
                from barbeques_delight import ASSETS,GENERATED
                nether_texture=json.loads((GENERATED/f'assets/barbequesdelight/models/item/{name}.json').read_text(encoding='utf-8'))['textures']['layer0'].split(':')[1]
                source=ASSETS/f'textures/{nether_texture}.png'
            original = Raster.open(source)
            built = ROOT / f'build/resource-pack/assets/{NS}/textures/item/{asset_name}.png'
            if nether_texture:built=ROOT/f'build/resource-pack/assets/{NS}/textures/{nether_texture}.png'
            self.assertEqual(source.read_bytes(), built.read_bytes(), name)
            book = Raster.open(ROOT / f'build/resource-pack/assets/{NS}/textures/book/{asset_name}.png')
            for offset in range(0, len(original.pixels), 4):
                pixel = original.pixels[offset:offset+4]
                self.assertEqual(pixel if pixel[3] else bytearray((0,0,0,1)), book.pixels[offset:offset+4], name)

    def test_added_vanilla_icons_are_unaltered(self):
        reference = json.loads((ROOT / 'config/vanilla-icons.json').read_text())
        canonical=json.loads((ROOT/'full repos/crop-and-kettle/cnk/assets/cnk.book/lang/en_us.json').read_text())
        for icon in reference['icons']:
            if 'book.'+icon.get('translation_key',f'item.minecraft.{icon["name"]}') in canonical:continue
            built = ROOT / f'build/resource-pack/assets/{NS}/textures/book/vanilla/{icon["name"]}.png'
            self.assertEqual(base64.b64decode(icon['base64']), built.read_bytes())

    def test_every_added_ingredient_icon_has_the_original_17px_advance(self):
        assets = ROOT / 'build/resource-pack/assets'
        font = json.loads((assets / NS / 'font/icons.json').read_text())
        widths = {}
        for provider in font['providers']:
            if provider['type'] == 'space':
                widths.update(provider['advances'])
            elif provider['type'] == 'bitmap':
                namespace = provider['file'].split(':')[0]
                source_assets = assets if namespace == NS else ROOT / 'full repos/crop-and-kettle/cnk/assets'
                if namespace == 'minecraft':
                    continue
                for row in provider['chars']:
                    for char in row:
                        widths[char] = bitmap_advance(provider, char, source_assets)
        language = json.loads((assets / NS / 'lang/en_us.json').read_text())
        for key, value in language.items():
            if key.startswith(('book.item.', 'book.block.')):
                self.assertEqual(17, sum(widths[c] for c in value), key)
    def test_seed_page_tab_positions_match_the_original_template(self):
        base = json.loads((ROOT / 'full repos/crop-and-kettle/cnk/assets/cnk.book/lang/en_us.json').read_text())
        added = json.loads((ROOT / f'build/resource-pack/assets/{NS}/lang/en_us.json').read_text())
        font = json.loads((ROOT / f'build/resource-pack/assets/{NS}/font/seed_page.json').read_text())
        self.assertEqual(tab_positions(base['book.cnk.crop_seeds']),
                         tab_positions(added[f'book.{NS}.crop_seeds'], dict(font['providers'][0]['advances'], **{c:bitmap_advance(p,c,ROOT/'build/resource-pack/assets' if p['file'].startswith(NS+':') else CNK/'cnk/assets') for p in font['providers'] if p['type']=='bitmap' for row in p['chars'] for c in row})))

    def test_book_icon_preserves_all_visible_source_pixels(self):
        source = Raster.open(FD / "src/main/resources/assets/farmersdelight/textures/item/onion.png")
        icon = Raster.open(ROOT / f"build/resource-pack/assets/{NS}/textures/book/onion.png")
        self.assertEqual((16, 16), source.size)
        self.assertEqual(source.size, icon.size)
        for offset in range(0, len(source.pixels), 4):
            old, new = source.pixels[offset:offset + 4], icon.pixels[offset:offset + 4]
            if old[3]:
                self.assertEqual(old, new)
            else:
                self.assertEqual(bytearray((0, 0, 0, 1)), new)

    def test_png_encoding_round_trip(self):
        source = Raster.open(FD / "src/main/resources/assets/farmersdelight/textures/item/onion.png")
        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as folder:
            path = Path(folder) / "roundtrip.png"
            source.save(path)
            decoded = Raster.open(path)
            self.assertEqual(source, decoded)

    def test_crop_display_name_has_a_real_upstream_translation(self):
        language = json.loads((ROOT / f"build/resource-pack/assets/{NS}/lang/en_us.json").read_text())
        source = (ROOT / f"build/data-pack/data/{NS}/function/crops/onion/place.mcfunction").read_text()
        self.assertIn('translate:"block.farmstead_feast.onions"', source)
        self.assertIn("block.farmstead_feast.onions", language)

    def test_crop_textures_are_byte_identical_to_upstream(self):
        for stage in range(4):
            source = FD / f"src/main/resources/assets/farmersdelight/textures/block/onions_stage{stage}.png"
            built = ROOT / f"build/resource-pack/assets/{NS}/textures/block/onions_stage{stage}.png"
            self.assertEqual(source.read_bytes(), built.read_bytes())

    def test_namespaces_do_not_retain_provisional_names(self):
        for pack in [ROOT / "build/data-pack", ROOT / "build/resource-pack"]:
            for path in pack.rglob("*"):
                if path.suffix in {".json", ".mcfunction", ".mcmeta"}:
                    text = path.read_text(encoding="utf-8").lower()
                    self.assertNotIn("hearth", text, str(path))
                    self.assertNotIn("crop-and-kettle-delight", text, str(path))


class MaterialTests(unittest.TestCase):
    def test_material_page_uses_its_discovery_filtered_outputs(self):
        template = (ROOT / f'build/data-pack/data/{NS}/function/materials/book/template.mcfunction').read_text()
        self.assertIn('$(material_output_hover)', template)
        self.assertIn('$(material_tool_name)', template)
        self.assertNotIn('$(result_count)', template)
        self.assertFalse((ROOT / f'build/data-pack/data/{NS}/function/cookbook/recipes/materials/tree_bark/register.mcfunction').exists())
        self.assertTrue((ROOT / f'build/data-pack/data/{NS}/function/materials/cutting/oak_log/finish.mcfunction').exists())

    def test_source_material_yields_tools_and_chances_are_preserved(self):
        from catalog import read_json, generated_resources,canonical,inventory
        aliases=inventory()['merges']
        report = read_json(ROOT / 'reports/food-integrations.json')['materials']
        sources = generated_resources('recipe')
        self.assertEqual(84, len(report['implemented']))
        for route in report['implemented']:
            source = read_json(sources[route['source_recipe']])
            expected = [(canonical(part['item']['id'],aliases), part['item'].get('count', 1), part.get('chance', 1)) for part in source['result']]
            self.assertEqual(expected, [(part['item'], part['count'], part['chance']) for part in route['outputs']])
            def explicit_alternatives(entry):
                return {entry['item']} if 'item' in entry else set().union(*(explicit_alternatives(part) for part in entry['children']))
            self.assertEqual({value.replace('farmersdelight:',NS+':') for part in source['ingredients'] for value in explicit_alternatives(part)}, set(route['accepted_ingredients']))
            required = {'knife': 'c:tools/knife', 'axe': 'minecraft:axes', 'shovel': 'minecraft:shovels', 'hoe': 'minecraft:hoes', 'pickaxe': 'minecraft:pickaxes', 'shears': 'c:tools/shear'}[route['tool']]
            self.assertIn({'tag': required}, source['tool'])

    def test_salvaging_bonuses_roll_each_source_unit_separately(self):
        from catalog import read_json
        root = ROOT / f'build/data-pack/data/{NS}'
        saddle = (root / 'function/materials/salvaging/saddle/finish.mcfunction').read_text()
        self.assertEqual(2, saddle.count('function ' + NS + ':materials/cutting/roll'))
        bonus = read_json(root / 'loot_table/materials/salvaging/saddle/bonus_1.json')
        self.assertEqual(1, bonus['pools'][0]['entries'][0]['modifier'][0]['count'])

    def test_unimplemented_cabinets_do_not_silently_drop_from_furniture_ingredients(self):
        from catalog import read_json
        report = read_json(ROOT / 'reports/food-integrations.json')['materials']
        self.assertEqual(33, report['salvaging']['implemented_count'])
        self.assertEqual([], report['salvaging']['pending'])

    def test_material_icons_preserve_source_frame_pixels(self):
        import hashlib
        from catalog import read_json
        entries = [entry for name in ['material-icons.json', 'salvaging-icons.json'] for entry in read_json(ROOT / 'config' / name)['icons']]
        for entry in entries:
            original = base64.b64decode(entry['base64'])
            self.assertEqual(entry['sha'], hashlib.sha1(b'blob ' + str(len(original)).encode() + b'\0' + original).hexdigest())
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'source.png'
                path.write_bytes(original)
                source = Raster.open(path)
            built = Raster.open(ROOT / f'build/resource-pack/assets/{NS}/textures/book/vanilla/{entry["name"]}.png')
            self.assertEqual((16,16), built.size)
            self.assertEqual(source.pixels[:16*16*4], built.pixels)

    def test_tree_bark_has_source_fuel_composting_and_nonfood_properties(self):
        from catalog import read_json
        built = read_json(ROOT / f'build/data-pack/data/{NS}/loot_table/materials/tree_bark.json')
        components = built['pools'][0]['entries'][0]['modifier'][0]['components']
        self.assertEqual({'burn_time':200,'speed_multiplier':1.0}, components['minecraft:cooking_fuel'])
        self.assertEqual({'layers':'minecraft:compostable/low'}, components['minecraft:compostable'])
        self.assertIn('!minecraft:food', components)
        self.assertIn('!minecraft:consumable', components)
        self.assertEqual((FD / 'src/main/resources/assets/farmersdelight/textures/item/tree_bark.png').read_bytes(),
                         (ROOT / f'build/resource-pack/assets/{NS}/textures/item/tree_bark.png').read_bytes())


class StrawTests(unittest.TestCase):
    def test_vanilla_loot_pools_and_modifiers_are_preserved(self):
        from catalog import read_json
        baseline = read_json(ROOT / 'config/vanilla-straw-loot.json')
        for name, data in baseline['tables'].items():
            built = read_json(ROOT / f'build/data-pack/data/minecraft/loot_table/blocks/{name}.json')
            pools = built.pop('pools')
            original = dict(data['table'])
            old_pools = original.pop('pools')
            self.assertEqual(original, built)
            self.assertEqual(old_pools, pools[:-1])
            self.assertEqual(NS + ':materials/straw', pools[-1]['entries'][0]['value'])
            conditions = pools[-1]['condition']['terms']
            self.assertEqual('minecraft:any_of', conditions[0]['type'])
            if name == 'wheat':
                self.assertEqual({'age':'7'}, conditions[1]['state'])
            else:
                self.assertEqual(0.2, conditions[1]['chance'])

    def test_straw_item_uses_source_texture_and_properties(self):
        from catalog import read_json
        assets = ROOT / f'build/resource-pack/assets/{NS}'
        self.assertEqual((FD / 'src/main/resources/assets/farmersdelight/textures/item/straw.png').read_bytes(), (assets / 'textures/item/straw.png').read_bytes())
        item = read_json(ROOT / f'build/data-pack/data/{NS}/loot_table/materials/straw.json')
        parts = item['pools'][0]['entries'][0]['modifier'][0]['components']
        self.assertEqual(100, parts['minecraft:cooking_fuel']['burn_time'])
        self.assertEqual('minecraft:compostable/low', parts['minecraft:compostable']['layers'])
        self.assertIn('!minecraft:consumable', parts)

    def test_straw_page_is_removed_but_discovery_remains(self):
        root=ROOT/f'build/data-pack/data/{NS}'
        self.assertFalse((root/'function/cookbook/pages/straw/register.mcfunction').exists())
        self.assertTrue((root/'advancement/main/harvest_straw.json').exists())



class CropFortuneTests(unittest.TestCase):
    def test_crop_bonus_uses_exact_source_probability_and_dynamic_trials(self):
        from catalog import read_json
        for crop, source_name in [('onion','onions'),('cabbage','cabbages')]:
            source = read_json(FD / f'src/generated/resources/data/farmersdelight/loot_table/blocks/{source_name}.json')
            expected = source['pools'][1]['entries'][0]['functions'][0]['parameters']
            built = read_json(ROOT / f'build/data-pack/data/{NS}/loot_table/crops/{crop}.json')
            modifier = built['pools'][1]['entries'][0]['modifier'][0]
            self.assertTrue(modifier['add'])
            self.assertEqual('minecraft:binomial', modifier['count']['type'])
            self.assertEqual(expected['probability'], modifier['count']['p'])
            provider = modifier['count']['n']
            self.assertEqual('minecraft:score', provider['type'])
            self.assertEqual(expected['extra'], provider['fallback'])
            self.assertEqual('$ff_crop_trials', provider['target']['name'])

    def test_crop_callbacks_keep_bonus_state_local_to_the_harvest(self):
        for crop in ['onion','cabbage']:
            content = (ROOT / f'build/data-pack/data/{NS}/function/crops/{crop}/break.mcfunction').read_text()
            prepare = content.index(f'function {NS}:crops/fortune/prepare')
            drops = content.index(f'loot spawn ~ ~0.5 ~ loot {NS}:crops/{crop}')
            reset = content.index('scoreboard players set $ff_crop_trials cnk.dummy 3')
            self.assertLess(prepare, drops)
            self.assertLess(drops, reset)


class WorldGenerationTests(unittest.TestCase):
    def test_complete_structure_loot_tables_and_native_pools_are_preserved(self):
        from catalog import read_json
        report = read_json(ROOT/'reports/food-integrations.json')['structure_loot']
        self.assertEqual(17,len(report['implemented']))
        self.assertEqual(4,len(report['pending']))
        vanilla = read_json(ROOT/'config/vanilla-structure-loot.json')['tables']
        for row in report['implemented']:
            ns,path = row['vanilla_table'].split(':')
            built = read_json(ROOT/f'build/data-pack/data/{ns}/loot_table/{path}.json')
            old = vanilla[row['vanilla_table']]['table']
            self.assertEqual(old['pools'],built['pools'][:len(old['pools'])])
            self.assertIn(row['addon_table'],[p['entries'][0]['value'] for p in built['pools'][len(old['pools']):]])
            source_root=FD/'src/generated/resources/data/farmersdelight/loot_table' if row['source_table'].startswith('farmersdelight:') else ROOT/'full repos/Dumplings-Delight-1.20.1/src/main/resources/data/dumplings_delight/loot_tables'
            source = read_json(source_root/(row['source_table'].split(':')[1]+'.json'))
            addon = read_json(ROOT/f'build/data-pack/data/{NS}/loot_table/{row["addon_table"].split(":")[1]}.json')
            self.assertEqual(len(source['pools']),len(addon['pools']))
            for a,b in zip(source['pools'],addon['pools']):
                self.assertEqual(a['rolls'],b['rolls'])
                self.assertEqual([e.get('weight',1) for e in a['entries']], [e.get('weight',1) for e in b['entries']])
                for original,converted in zip(a['entries'],b['entries']):
                    functions = original.get('functions',[])
                    self.assertEqual([{('type' if key=='function' else key):value for key,value in f.items()} for f in functions],converted.get('modifier',[]))

    def test_generation_inventory_preserves_filters_and_does_not_add_a_dimension(self):
        from world_generation import generation_inventory
        report = generation_inventory()
        self.assertFalse(report['adds_playable_dimension'])
        self.assertEqual(5,len(report['structures']))
        self.assertEqual([5,3,4,3,4],[r['weight'] for r in report['village_pools']])
        onions = report['source_generation']['neoforge/biome_modifier']['farmersdelight:wild_onions']
        self.assertEqual((0.4,0.9),(onions['min_temperature'],onions['max_temperature']))
        self.assertFalse((ROOT/f'build/data-pack/data/{NS}/dimension').exists())
        self.assertEqual(3,len(report['village_crop_rules']['temperateCropProcessor']))


class IngredientTests(unittest.TestCase):
    def test_stove_bridge_preserves_native_fallback_and_excludes_other_variants(self):
        base = ROOT/'full repos/crop-and-kettle/cnk/data/cnk/function/cooking_pot/cook.mcfunction'
        built = (ROOT/'build/data-pack/data/cnk/function/cooking_pot/cook.mcfunction').read_text()
        shared_guard=built.splitlines()[1]
        guard=built.splitlines()[2]
        self.assertEqual(base.read_text().strip(),built.replace(shared_guard+'\n','',1).replace(guard+'\n','',1).strip())
        self.assertEqual('scoreboard players set $cooking_pot_lock cnk.dummy 0',built.splitlines()[0])
        self.assertIn('tag=cnk.stove,tag=!cnk.panless_stove,tag=!cnk.fizz_oven',guard)
        report = json.loads((ROOT/'reports/food-integrations.json').read_text())['pan']
        self.assertEqual(len(report['recipes']),report['stove']['recipes'])
        for route in report['recipes']:
            path=ROOT/'build/data-pack/data/farmstead_feast/function/recipes/pot/stove'/ (route['source'].replace(':','/')+'/check.mcfunction')
            self.assertIn('tag=cnk.stove,tag=!cnk.panless_stove,tag=!cnk.fizz_oven',path.read_text().splitlines()[0])

    def test_knife_routes_keep_canonical_outputs_and_source_discovery(self):
        for source,target in [('flint_knife','stone_knife'),('iron_knife','iron_knife'),('golden_knife','golden_knife'),('diamond_knife','diamond_knife')]:
            source_recipe=json.loads((FD/f'src/generated/resources/data/farmersdelight/recipe/{source}.json').read_text())
            built=json.loads((ROOT/f'build/data-pack/data/{NS}/recipe/{source}.json').read_text())
            base=json.loads((ROOT/f'.cache/compiled-cnk/data-pack/data/cnk/recipe/{target}.json').read_text())
            self.assertEqual(source_recipe['pattern'],built['pattern'])
            self.assertEqual(base['result'],built['result'])
            original=json.loads((FD/f'src/generated/resources/data/farmersdelight/advancement/recipes/combat/{source}.json').read_text())
            advancement=json.loads((ROOT/f'build/data-pack/data/{NS}/advancement/recipes/{source}.json').read_text())
            self.assertEqual(original['requirements'],advancement['requirements'])
            for name,criterion in original['criteria'].items():
                if criterion['trigger']=='minecraft:inventory_changed':
                    self.assertEqual(criterion,advancement['criteria'][name])

    @classmethod
    def setUpClass(cls):
        cls.resolver = Ingredients(inventory()['merges'])

    def test_repeated_units_and_overlapping_domains_reserve_capacity(self):
        groups = [{'carrot'}, {'carrot', 'onion'}]
        self.assertIsNone(assign(groups, [('carrot', 1)]))
        self.assertEqual([0, 0], assign(groups, [('carrot', 2)]))
        self.assertEqual([0, 1], assign(groups, [('carrot', 1), ('onion', 1)]))

    def test_backtracking_preserves_a_restrictive_ingredient(self):
        self.assertIsNotNone(assign([{'a', 'b'}, {'b', 'c'}, {'a', 'c'}], [('a', 1), ('b', 1), ('c', 1)]))

    def test_surplus_same_identity_is_allowed_but_unrelated_identity_is_not(self):
        self.assertIsNotNone(assign([{'carrot'}, {'carrot'}], [('carrot', 1), ('carrot', 3)]))
        self.assertIsNone(assign([{'carrot'}, {'carrot'}], [('carrot', 2), ('sugar', 1)]))

    def test_vegetable_difference_keeps_new_crops_and_excludes_melon(self):
        options = self.resolver.resolve({'type': 'neoforge:difference', 'base': {'tag': 'c:foods/vegetable'}, 'subtracted': {'item': 'minecraft:melon_slice'}})
        self.assertIn(NS + ':onion', options)
        self.assertIn(NS + ':pumpkin_slice', options)
        self.assertIn('cnk:corn', options)
        self.assertNotIn('minecraft:melon_slice', options)

    def test_difference_happens_before_aliases_collapse_identity(self):
        options = self.resolver.resolve({'type': 'neoforge:difference', 'base': [{'item': 'farmersdelight:honey_glazed_ham'}, {'item': 'farmersdelight:honey_glazed_ham_block'}], 'subtracted': {'item': 'farmersdelight:honey_glazed_ham_block'}})
        self.assertEqual(frozenset({'cnk:honey-glazed_ham'}), options)

    def test_leafy_green_substitution_does_not_merge_distinct_plants(self):
        options = self.resolver.resolve({'tag': 'c:foods/leafy_green'})
        self.assertIn('cnk:lettuce', options)
        self.assertIn(NS + ':cabbage', options)
        self.assertIn(NS + ':cabbage_leaf', options)

    def test_skillet_duration_matches_source_seconds_and_minimum(self):
        from skillet import cooking_time
        self.assertEqual([120, 80, 60], [cooking_time(600, level) for level in range(3)])
        self.assertEqual(60, cooking_time(100))

    def test_tag_cycles_raise_an_explicit_error(self):
        with self.assertRaisesRegex(ValueError, 'Cyclic'):
            self.resolver.tag('c:eggs', ('c:eggs',))


if __name__ == "__main__":
    unittest.main()
