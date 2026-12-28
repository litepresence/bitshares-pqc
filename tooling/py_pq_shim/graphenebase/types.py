# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.types`` stand-in for offline PQ unit tests.

Only the symbols that ``bitsharesbase.pq.variants`` imports are provided.
This shim exists because the real ``graphenelib`` package is unavailable in
the build environment; it is NOT a replacement for production code.
"""

from __future__ import annotations

import struct


def varint(n: int) -> bytes:
    """Encode a non-negative integer as an unsigned LEB128 varint."""
    if n < 0:
        raise ValueError("varint requires a non-negative integer")
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def varintdecode(data: bytes) -> int:
    result = 0
    shift = 0
    for byte in data:
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result
        shift += 7
    raise ValueError("truncated varint")


def uint16(n: int) -> bytes:
    return struct.pack("<H", n)


def uint32(n: int) -> bytes:
    return struct.pack("<I", n)


def uint64(n: int) -> bytes:
    return struct.pack("<Q", n)


class Array(list):
    """Minimal array type."""


class Bool:
    """Minimal bool type."""

    def __init__(self, value=False):
        self.value = bool(value)

    def __bool__(self):
        return self.value

    def __eq__(self, other):
        if isinstance(other, Bool):
            return self.value == other.value
        return bool(self.value) == bool(other)

    def __repr__(self):
        return "Bool(%r)" % self.value


class Bytes(bytes):
    """Minimal bytes type."""


class Fixed_array(bytes):
    """Minimal fixed-size array type."""


class Id(int):
    """Minimal id type."""


class Int16(int):
    """Minimal 16-bit integer type."""


class Int64(int):
    """Minimal 64-bit integer type."""


class Map(dict):
    """Minimal map type with bytes serialization matching graphenebase.types.Map."""

    def __init__(self, data):
        dict.__init__(self)
        self.data = data

    def __bytes__(self):
        b = b""
        b += varint(len(self.data))
        for e in self.data:
            b += bytes(e[0]) + bytes(e[1])
        return b


class ObjectId:
    """Minimal object id type."""

    def __init__(self, value=""):
        self.value = value

    def __str__(self):
        return str(self.value)

    def __eq__(self, other):
        if isinstance(other, ObjectId):
            return self.value == other.value
        return self.value == other

    def __repr__(self):
        return "ObjectId(%r)" % self.value


class Optional:
    """Minimal optional type."""

    def __init__(self, value=None):
        self.value = value

    def __eq__(self, other):
        if isinstance(other, Optional):
            return self.value == other.value
        return self.value == other


class PointInTime:
    """Minimal point-in-time type."""

    def __init__(self, value=0):
        self.value = value


class Set(set):
    """Minimal set type."""


class Signature(bytes):
    """Minimal signature type."""


class Static_variant:
    """Minimal static variant type."""

    def __init__(self, value=None, type_id=None):
        self.value = value
        self.type_id = type_id


class String(str):
    """Minimal string type."""


class Uint8(int):
    """Minimal 8-bit unsigned integer type."""


class Uint16(int):
    """Minimal 16-bit unsigned integer type."""

    def __bytes__(self):
        return struct.pack("<H", int(self))


class Uint32(int):
    """Minimal 32-bit unsigned integer type."""

    def __bytes__(self):
        return struct.pack("<I", int(self))


class Uint64(int):
    """Minimal 64-bit unsigned integer type."""


class Varint32(int):
    """Minimal varint32 type."""


class Void:
    """Minimal void type."""


class VoteId:
    """Minimal vote id type."""

    def __init__(self, value=0, type=0):
        self.value = value
        self.type = type

    def __str__(self):
        return "%d.%d" % (self.type, self.value)

    def __eq__(self, other):
        if isinstance(other, VoteId):
            return self.value == other.value and self.type == other.type
        return NotImplemented


class Ripemd160(bytes):
    """Minimal Ripemd160 hash type."""

    def __new__(cls, data=b"", *args, **kwargs):
        if len(data) != 20:
            raise ValueError("Ripemd160 requires exactly 20 bytes")
        return bytes.__new__(cls, data)


class Hash(bytes):
    """Minimal hash type."""


class Sha1(bytes):
    """Minimal SHA-1 hash type."""

    def __new__(cls, data=b"", *args, **kwargs):
        if len(data) != 20:
            raise ValueError("Sha1 requires exactly 20 bytes")
        return bytes.__new__(cls, data)


class Sha256(bytes):
    """Minimal SHA-256 hash type."""

    def __new__(cls, data=b"", *args, **kwargs):
        if len(data) != 32:
            raise ValueError("Sha256 requires exactly 32 bytes")
        return bytes.__new__(cls, data)


class Hash160(bytes):
    """Minimal Hash160 type."""

    def __new__(cls, data=b"", *args, **kwargs):
        if len(data) != 20:
            raise ValueError("Hash160 requires exactly 20 bytes")
        return bytes.__new__(cls, data)

