"""Lossless binary NBT codec for upstream structure conversion and local tests."""

from __future__ import annotations

import gzip
import io
import struct
from dataclasses import dataclass


@dataclass
class Tag:
    kind: int
    value: object


def read(data: bytes):
    stream = io.BytesIO(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data)

    def scalar(format):
        return struct.unpack(">" + format, stream.read(struct.calcsize(format)))[0]

    def text():
        return stream.read(scalar("H")).decode("utf-8")

    def payload(kind):
        if kind in range(1, 7):
            value = scalar({1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}[kind])
        elif kind == 7:
            value = stream.read(scalar("i"))
        elif kind == 8:
            value = text()
        elif kind == 9:
            element, length = scalar("b"), scalar("i")
            value = (element, [payload(element) for _ in range(length)])
        elif kind == 10:
            value = {}
            while (element := scalar("b")) != 0:
                name = text()
                value[name] = payload(element)
        elif kind in (11, 12):
            length = scalar("i")
            value = [scalar("i" if kind == 11 else "q") for _ in range(length)]
        else:
            raise ValueError(f"Unknown NBT kind: {kind}")
        return Tag(kind, value)

    kind = scalar("b")
    name = text()
    return name, payload(kind)


def encode(name: str, tag: Tag, compressed=True):
    stream = io.BytesIO()

    def scalar(format, value):
        stream.write(struct.pack(">" + format, value))

    def text(value):
        raw = value.encode("utf-8")
        scalar("H", len(raw))
        stream.write(raw)

    def payload(tag):
        kind, value = tag.kind, tag.value
        if kind in range(1, 7):
            scalar({1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}[kind], value)
        elif kind == 7:
            scalar("i", len(value))
            stream.write(value)
        elif kind == 8:
            text(value)
        elif kind == 9:
            element, values = value
            scalar("b", element)
            scalar("i", len(values))
            for child in values:
                payload(child)
        elif kind == 10:
            for key, child in value.items():
                scalar("b", child.kind)
                text(key)
                payload(child)
            scalar("b", 0)
        elif kind in (11, 12):
            scalar("i", len(value))
            for child in value:
                scalar("i" if kind == 11 else "q", child)
        else:
            raise ValueError(f"Unknown NBT kind: {kind}")

    scalar("b", tag.kind)
    text(name)
    payload(tag)
    raw = stream.getvalue()
    return gzip.compress(raw, mtime=0) if compressed else raw
