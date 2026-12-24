# -*- coding: utf-8 -*-
"""Minimal ``graphenestorage`` stand-in for offline PQ unit tests."""

from __future__ import annotations

from .exceptions import WrongMasterPasswordException


class _ConfigStore:
    _defaults = {}

    @classmethod
    def setdefault(cls, key, value):
        cls._defaults.setdefault(key, value)

    @classmethod
    def get(cls, key, default=None):
        return cls._defaults.get(key, default)


class InRamConfigurationStore(_ConfigStore):
    pass


class InRamEncryptedKeyStore:
    def __init__(self, *args, **kwargs):
        pass


class InRamPlainKeyStore:
    def __init__(self, *args, **kwargs):
        pass


class SqliteConfigurationStore(_ConfigStore):
    pass


class SqliteEncryptedKeyStore:
    def __init__(self, *args, **kwargs):
        pass


class SQLiteFile:
    def __init__(self, *args, **kwargs):
        pass


class SqlitePlainKeyStore:
    def __init__(self, *args, **kwargs):
        pass
