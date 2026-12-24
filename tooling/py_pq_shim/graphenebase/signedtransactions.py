# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.signedtransactions`` stand-in."""

from __future__ import annotations

from .objects import GrapheneObject


class SignedTransaction(GrapheneObject):
    """Minimal signed transaction placeholder."""


# Alias for bitsharesbase.signedtransactions import style.
Signed_Transaction = SignedTransaction


def encode_transaction(*args, **kwargs):
    return b""


def decode_transaction(*args, **kwargs):
    return None
