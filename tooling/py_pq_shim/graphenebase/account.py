# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.account`` stand-in."""

from __future__ import annotations


class Address:
    def __init__(self, *args, **kwargs):
        pass


class BrainKey:
    def __init__(self, *args, **kwargs):
        pass


class PasswordKey:
    def __init__(self, *args, **kwargs):
        pass


class PrivateKey:
    def __init__(self, *args, **kwargs):
        pass


class PublicKey:
    def __init__(self, *args, **kwargs):
        self._key_data = kwargs.get("key_data", b"\x00" * 33)
        self.prefix = kwargs.get("prefix", "BTS")

    def __bytes__(self):
        return self._key_data

    def __repr__(self):
        return "PublicKey(%r)" % self.prefix


Prefix = "BTS"
