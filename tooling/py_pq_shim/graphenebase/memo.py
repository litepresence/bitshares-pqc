# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.memo`` stand-in."""

from __future__ import annotations

from .types import varint


def get_shared_secret(*args, **kwargs):
    return b""


def encode_memo(*args, **kwargs):
    return b""


def decode_memo(*args, **kwargs):
    return b""


def _unpad(data):
    return data


def _pad(data):
    return data
