# -*- coding: utf-8 -*-
"""Minimal ``graphenecommon.instance`` stand-in for offline PQ unit tests."""

from __future__ import annotations


class AbstractBlockchainInstanceProvider:
    """Minimal abstract blockchain instance provider."""

    def __init__(self, *args, **kwargs):
        pass

    @classmethod
    def inject(cls, klass):
        """No-op stand-in for the real ``inject`` class decorator."""
        return klass
