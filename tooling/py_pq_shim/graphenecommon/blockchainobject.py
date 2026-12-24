# -*- coding: utf-8 -*-
"""Minimal ``graphenecommon.blockchainobject`` stand-in for offline PQ unit tests."""

from __future__ import annotations


class BlockchainObject:
    """Minimal blockchain object base class."""

    def __init__(self, *args, **kwargs):
        pass


class Object:
    """Minimal chain object base class."""

    def __init__(self, *args, **kwargs):
        pass


class ObjectCache:
    """Minimal object cache stand-in."""

    def __init__(self, *args, **kwargs):
        pass

    def __getitem__(self, key):
        raise KeyError(key)

    def __contains__(self, key):
        return False

    def get(self, key, default=None):
        return default
