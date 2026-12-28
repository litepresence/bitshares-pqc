# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.objects`` stand-in for offline PQ unit tests.

Only the symbols that ``bitsharesbase.objects`` imports are provided.
This shim exists because the real ``graphenelib`` package is unavailable in
the build environment; it is NOT a replacement for production code.
"""

from __future__ import annotations

import struct
from collections import OrderedDict
from typing import Any

from graphenebase.types import ObjectId


class GrapheneObject:
    """Minimal base class for graphene objects.

    Accepts *args and **kwargs and stores them as attributes for basic
    attribute access. Supports equality comparison based on __dict__.

    If the first positional argument is an OrderedDict (or dict), it is
    stored as ``self.data`` and serialized field-by-field in __bytes__.
    """

    def __init__(self, *args, **kwargs):
        self._args = args
        self._kwargs = kwargs
        for key, value in kwargs.items():
            setattr(self, key, value)
        # If an OrderedDict/dict is passed as the first positional arg,
        # store it as self.data for field-by-field serialization.
        if args and isinstance(args[0], (OrderedDict, dict)):
            self.data = OrderedDict(args[0])

    def __eq__(self, other):
        if not isinstance(other, GrapheneObject):
            return NotImplemented
        return self.__dict__ == other.__dict__

    def __repr__(self):
        return "%s(%s)" % (
            self.__class__.__name__,
            ", ".join("%s=%r" % (k, v) for k, v in self._kwargs.items()),
        )

    def __bytes__(self):
        """Serialize self.data fields field-by-field, matching graphene wire format."""
        if hasattr(self, "data") and self.data is not None:
            result = bytearray()
            for key, value in self.data.items():
                if isinstance(value, str):
                    # String values (e.g., time_point_sec expiration) need
                    # type-aware serialization. Try ISO-8601 timestamp first.
                    from datetime import datetime, timezone
                    try:
                        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                        result.extend(struct.pack("<I", int(dt.timestamp())))
                    except (ValueError, AttributeError):
                        result.extend(value.encode("utf-8"))
                elif isinstance(value, int):
                    # Field-type-aware integer sizing based on field name
                    if key == "ref_block_num":
                        result.extend(struct.pack("<H", value))  # uint16
                    elif key == "ref_block_prefix":
                        result.extend(struct.pack("<I", value))  # uint32
                    elif key == "expiration":
                        result.extend(struct.pack("<I", value))  # uint32 timestamp
                    else:
                        result.extend(struct.pack("<q", value))  # int64 default
                elif isinstance(value, list):
                    # List fields (operations, signatures, extensions):
                    # varint count prefix, then elements.
                    result.extend(struct.pack("<B", len(value)))  # varint count (small)
                    for item in value:
                        if isinstance(item, int):
                            result.extend(struct.pack("<B", item))  # static_variant tag
                        elif isinstance(item, list):
                            result.extend(bytes(item))  # nested
                        else:
                            result.extend(bytes(item))
                else:
                    result.extend(bytes(value))
            return bytes(result)
        # Fallback to kwargs-based serialization
        result = bytearray()
        for key, value in self._kwargs.items():
            if isinstance(value, bytes):
                result.extend(value)
            elif isinstance(value, str):
                result.extend(value.encode("utf-8"))
            elif isinstance(value, int):
                result.extend(value.to_bytes(4, "little"))
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, tuple) and len(item) == 2:
                        k, v = item
                        if isinstance(k, bytes):
                            result.extend(k)
                        elif isinstance(k, str):
                            result.extend(k.encode("utf-8"))
                        if isinstance(v, bytes):
                            result.extend(v)
                        elif isinstance(v, int):
                            result.extend(v.to_bytes(8, "little"))
                    elif isinstance(item, bytes):
                        result.extend(item)
                    elif isinstance(item, str):
                        result.extend(item.encode("utf-8"))
                    elif isinstance(item, int):
                        result.extend(item.to_bytes(4, "little"))
        return bytes(result)


class Operation(GrapheneObject):
    """Base class for graphene operations."""


def isArgsThisClass(obj, args):
    """Return True if *args* is an instance of the same type as *obj*,
    or a dict that can be used to construct one."""
    if isinstance(args, type(obj)):
        return True
    if isinstance(args, dict):
        return True
    return False


class Asset:
    """Minimal asset placeholder."""

    def __init__(self, amount=0, symbol=""):
        if isinstance(amount, dict):
            self.amount = amount.get("amount", 0)
            self.asset_id = amount.get("asset_id", "1.3.0")
        else:
            self.amount = amount
            self.asset_id = symbol or "1.3.0"

    def __eq__(self, other):
        if not isinstance(other, Asset):
            return NotImplemented
        return self.amount == other.amount and self.asset_id == other.asset_id

    def __bytes__(self):
        # Asset serializes as int64 LE amount + ObjectId asset_id
        from graphenebase.types import int64
        return int64(self.amount) + bytes(ObjectId(self.asset_id))

    def __repr__(self):
        return "Asset(%r, %r)" % (self.amount, self.symbol)
