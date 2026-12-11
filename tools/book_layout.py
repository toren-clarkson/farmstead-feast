"""Measure the upstream bitmap advances and preserve them when hiding artwork."""

from __future__ import annotations

import math
import re

from catalog import CNK, NS, read_json, write_json
from png_image import Raster


def bitmap_advance(provider, character, assets):
    rows = provider['chars']
    row = next(i for i, chars in enumerate(rows) if character in chars)
    column = rows[row].index(character)
    namespace, name = provider['file'].split(':', 1)
    image = Raster.open(assets / namespace / 'textures' / name)
    width, height = image.size
    cell_width, cell_height = width // len(rows[row]), height // len(rows)
    right = 0
    for y in range(row * cell_height, (row + 1) * cell_height):
        for x in range(cell_width):
            if image.pixels[(y * width + column * cell_width + x) * 4 + 3]:
                right = max(right, x + 1)
    return math.floor(right * provider.get('height', 8) / cell_height + 0.5) + 1


def base_advances():
    assets = CNK / 'cnk/assets'
    font = read_json(assets / 'cnk.book/font/base.json')
    result = {}
    for provider in font['providers']:
        if provider['type'] == 'space':
            result.update(provider['advances'])
        elif provider['type'] == 'bitmap':
            for row in provider['chars']:
                for character in row:
                    result[character] = bitmap_advance(provider, character, assets)
    return result


def seed_layout(addon, template, visible_count=1):
    advances = base_advances()
    language = read_json(CNK / 'cnk/assets/cnk.book/lang/en_us.json')
    # All original item icons use a full 16px tile, including undiscovered icons.
    ingredient = language['book.cnk.ingredient_template'].replace('%1$s', '\uc999')
    ingredient_width = sum(advances[c] for c in ingredient)
    blanks = {'\ue100': ingredient_width}
    for index in range(visible_count+2, 9):
        template = template.replace(f'%{index}$s', '\ue100')
    for index, original in enumerate(('\ua024', '\ua025', '\ua026'), 1):
        blank = chr(0xe100 + index)
        blanks[blank] = advances[original]
        template = template.replace(original, blank)
    addon.json(f'assets/{NS}/font/seed_page.json', {'providers': [
        {'type': 'space', 'advances': blanks},
        {'type': 'reference', 'id': 'cnk.book:base'},
    ]}, asset=True)
    return template


def tab_positions(template, extra=None):
    """Independent per-line advance at the seven tab placeholders."""
    advances = base_advances()
    advances.update(extra or {})
    language = read_json(CNK / 'cnk/assets/cnk.book/lang/en_us.json')
    ingredient = language['book.cnk.ingredient_template'].replace('%1$s', '\uc999')
    width = sum(advances[c] for c in ingredient)
    result = {}
    for line in template.split('\n'):
        x = 0
        for token in re.findall(r'%\d+\$s|.', line):
            if token.startswith('%'):
                number = int(token[1:-2])
                if 9 <= number <= 15:
                    result[number] = x
                if 2 <= number <= 8 or 18 <= number <= 29:
                    x += width
            else:
                x += advances.get(token, 0)
    return result


def recipe_frame(base, count):
    """Keep CNK's page chrome and navigation argument order."""
    lines = base['book.cnk.5_recipe'].split('\n')
    def argument(match):
        number = int(match[1])
        return f'%{number + count - 5}$s' if number >= 7 else match[0]
    lines = [re.sub(r'%(\d+)\$s', argument, row) for row in lines]
    for y in range(4, 14):
        lines[y] = ''
    return lines


def grid_input_pages(addon):
    """Fit large feast preparations in a three-column CNK ingredient grid."""
    base = read_json(CNK / 'cnk/assets/cnk.book/lang/en_us.json')
    # Plain-message widgets subtract 8px padding from the 211px body width.
    spacing = {'\ue700': 17}
    def line(parts):
        x, out = 0, ''
        for at, value, width in parts:
            char = chr(0xe710 + len(spacing))
            spacing[char] = at - x
            out += char + value
            x = at + width
        return out
    path = addon.rp / f'assets/{NS}/lang/en_us.json'
    language = read_json(path)
    source = (CNK / 'cnk/data/cnk/function/cookbook/builder/5/main.mcfunction').read_text(encoding='utf-8')
    original = source[:source.index('function cnk:cookbook/builder/5/merge')]
    fifth = original[original.index('data modify storage cnk:temp cookbook.ingredient.id set from storage cnk:temp cookbook.current_page.ingredients[4]'):]
    for count in range(6,10):
        lines = recipe_frame(base, count)
        for y, first, tab in ((5,2,count+5),(7,5,count+6),(9,8,count+7)):
            cells = [(59+27*i, f'%{first+i}$s', 18) for i in range(3) if first+i<=count+1]
            lines[y] = line(cells + [(201, '', 0)])
        lines[14] = f'%{count+2}$s'
        language[f'book.cnk.{count}_recipe'] = '\n'.join(lines)
        prefix=original
        for n in range(6,count+1):
            prefix += fifth.replace('ingredients[4]', f'ingredients[{n-1}]').replace('font_5', f'font_{n}').replace('slot_5', f'slot_{n}').replace('position set value 5', f'position set value {n}').replace('cookbook.ingredient.5 ', f'cookbook.ingredient.{n} ')
        addon.function(f'cookbook/builder/{count}/main', prefix + f'function {NS}:cookbook/builder/{count}/merge with storage cnk:temp cookbook.ingredient')
        addon.function(f'cookbook/builder/{count}/merge', '$data modify storage cnk:temp cookbook.data.ingredients set value "'+''.join('$('+str(i)+')' for i in range(1,count+1))+'"')
    write_json(path, language)
    # The third ingredient row needs room above the station illustration.
    station = next(p.copy() for p in read_json(CNK/'cnk/assets/cnk.book/font/base.json')['providers'] if p.get('chars')==['\uc998'])
    station.update(height=40,ascent=39)
    addon.json(f'assets/{NS}/font/grid_page.json', {'providers': [{'type':'space','advances':spacing},station,{'type':'reference','id':'cnk.book:base'}]}, asset=True)
    addon.changes.append({'path':f'assets/{NS}/lang/en_us.json','key':'book.cnk.7_recipe','kind':'page_layout','source':'Original CNK ingredient frames, result arrows, station illustrations and navigation glyphs.','detail':'Three-column grid for six to nine ingredient groups; upstream inline tabs at x192, original discovery and quantity hovers. Render the original bowl at 40px to leave a gap below the third input row and above the result; no new source pixels or prose.'})
