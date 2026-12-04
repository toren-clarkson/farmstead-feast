"""Small lossless PNG reader/writer for deterministic cookbook icon builds.

The source item pixels stay unchanged; only completely transparent pixels receive
the one-alpha background used by Crop & Kettle's cookbook icon compiler.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Raster:
    size: tuple[int, int]
    pixels: bytearray

    @classmethod
    def open(cls, path: Path) -> "Raster":
        raw = path.read_bytes()
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Not a PNG: {path}")
        cursor, compressed, palette, transparency = 8, bytearray(), b"", b""
        while cursor < len(raw):
            length = struct.unpack_from(">I", raw, cursor)[0]
            kind = raw[cursor + 4:cursor + 8]
            payload = raw[cursor + 8:cursor + 8 + length]
            if kind == b"IHDR":
                width, height, depth, colour, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            elif kind == b"IDAT":
                compressed.extend(payload)
            elif kind == b"PLTE":
                palette = payload
            elif kind == b"tRNS":
                transparency = payload
            elif kind == b"IEND":
                break
            cursor += length + 12
        if interlace or compression or filtering or depth not in (1, 2, 4, 8):
            raise ValueError(f"Unsupported PNG format: {path}")
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
        if colour not in (0, 3) and depth != 8:
            raise ValueError(f"Unsupported colour depth: {path}")
        stride = (width * depth * channels + 7) // 8
        step = max(1, (depth * channels + 7) // 8)
        inflated = zlib.decompress(compressed)
        previous = bytearray(stride)
        result = bytearray()
        for y in range(height):
            offset = y * (stride + 1)
            mode, row = inflated[offset], bytearray(inflated[offset + 1:offset + stride + 1])
            for x in range(stride):
                a, b, c = (row[x - step] if x >= step else 0), previous[x], (previous[x - step] if x >= step else 0)
                if mode == 1:
                    predictor = a
                elif mode == 2:
                    predictor = b
                elif mode == 3:
                    predictor = (a + b) // 2
                elif mode == 4:
                    p = a + b - c
                    predictor = min((a, b, c), key=lambda v: abs(p - v))
                elif mode == 0:
                    predictor = 0
                else:
                    raise ValueError(f"Unknown PNG filter {mode}: {path}")
                row[x] = (row[x] + predictor) & 255
            previous = row
            for x in range(width):
                if colour in (0, 3):
                    sample = (row[(x * depth) // 8] >> (8 - depth - (x * depth) % 8)) & ((1 << depth) - 1)
                    if colour == 3:
                        rgb = palette[sample * 3:sample * 3 + 3]
                        alpha = transparency[sample] if sample < len(transparency) else 255
                    else:
                        value = sample * 255 // ((1 << depth) - 1)
                        rgb = bytes((value, value, value))
                        alpha = 0 if transparency and sample == int.from_bytes(transparency, "big") else 255
                    result.extend(rgb + bytes((alpha,)))
                elif colour == 6:
                    result.extend(row[x * 4:x * 4 + 4])
                elif colour == 2:
                    rgb = row[x * 3:x * 3 + 3]
                    transparent = transparency and tuple(rgb) == struct.unpack(">HHH", transparency)
                    result.extend(rgb + bytes((0 if transparent else 255,)))
                else:
                    grey, alpha = row[x * 2:x * 2 + 2]
                    result.extend((grey, grey, grey, alpha))
        return cls((width, height), result)

    def save(self, path: Path) -> None:
        def chunk(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
        width, height = self.size
        scanlines = b"".join(b"\0" + self.pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
        encoded = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        encoded += chunk(b"IDAT", zlib.compress(scanlines, 9)) + chunk(b"IEND", b"")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded)


class Image:
    @staticmethod
    def new(mode: str, size: tuple[int, int], colour: tuple[int, int, int, int]) -> Raster:
        if mode != "RGBA":
            raise ValueError(mode)
        return Raster(size, bytearray(colour) * (size[0] * size[1]))

    @staticmethod
    def alpha_composite(background: Raster, foreground: Raster) -> Raster:
        if background.size != foreground.size:
            raise ValueError("Image sizes differ")
        pixels = bytearray(foreground.pixels)
        for offset in range(0, len(pixels), 4):
            if pixels[offset + 3] == 0:
                pixels[offset:offset + 4] = background.pixels[offset:offset + 4]
        return Raster(foreground.size, pixels)
