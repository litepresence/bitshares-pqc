# -*- coding: utf-8 -*-
"""Minimal ``graphenestorage.exceptions`` stand-in for offline PQ unit tests."""

from __future__ import annotations


class WrongMasterPasswordException(Exception):
    """Raised when a wallet password is incorrect."""
