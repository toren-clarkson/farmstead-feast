"""Reference unaltered vanilla icons with measured spacing in the CNK book."""

import base64

from catalog import CNK, NS, ROOT, read_json, write_json
from png_image import Raster


def vanilla_icons(addon):
    source = read_json(ROOT / 'config/vanilla-icons.json')
    material = read_json(ROOT / 'config/material-icons.json')
    source['icons'] += material['icons']
    source['icons'] += read_json(ROOT / 'config/salvaging-icons.json')['icons']
    font_path = addon.rp / f'assets/{NS}/font/icons.json'
    font = read_json(font_path)
    language_path = addon.rp / f'assets/{NS}/lang/en_us.json'
    language = read_json(language_path)
    base=read_json(CNK/'cnk/assets/cnk.book/lang/en_us.json')
    blanks = {}
    for index, entry in enumerate(source['icons']):
        name = entry['name']
        if 'book.'+entry.get('translation_key',f'item.minecraft.{name}') in base:
            continue
        path = addon.rp / f'assets/{NS}/textures/book/vanilla/{name}.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(entry['base64']))
        image = Raster.open(path)
        width, height = image.size
        frame_only = width == 16 and height > 16 and height % 16 == 0
        if frame_only:
            image = Raster((16, 16), image.pixels[:16 * 16 * 4])
            image.save(path)
            width, height = image.size
        if (width, height) != (16, 16):
            raise ValueError('Unexpected vanilla icon dimensions: ' + name)
        right = max(x + 1 for y in range(height) for x in range(width)
                    if image.pixels[(y * width + x) * 4 + 3])
        character, padding = chr(0xe400 + index), chr(0xe500 + index)
        font['providers'].append({'type': 'bitmap', 'file': f'{NS}:book/vanilla/{name}.png',
                                  'height': 16, 'ascent': 15, 'chars': [character]})
        blanks[padding] = 16 - right
        language['book.' + entry.get('translation_key', f'item.minecraft.{name}')] = character + padding
        addon.changes.append({'path': str(path.relative_to(addon.rp)), 'kind': 'unchanged_vanilla_icon',
                              'source': entry.get('source',source['repository'] + '@' + source['ref']),
                              'blob_sha': entry['sha'],
                              'detail': ('Extract the first 16x16 animation frame without changing its pixels. ' if frame_only else 'Original vanilla pixels, byte for byte. ') + 'Invisible font spacing supplies the standard 17px book advance.'})
    font['providers'].insert(0, {'type': 'space', 'advances': blanks})
    write_json(font_path, font)
    write_json(language_path, language)

