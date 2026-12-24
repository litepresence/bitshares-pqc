# -*- coding: utf-8 -*-
"""Minimal ``graphenecommon.exceptions`` stand-in for offline PQ unit tests."""

from __future__ import annotations


class KeyAlreadyInStoreException(Exception):
    pass


class KeyNotFound(Exception):
    pass


class MissingKeyError(Exception):
    pass


class NoWalletException(Exception):
    pass


class OfflineHasNoRPCException(Exception):
    pass


class ProposalDoesNotExistException(Exception):
    pass


class VestingBalanceDoesNotExistsException(Exception):
    pass


class WalletExists(Exception):
    pass


class WalletLocked(Exception):
    pass


class WitnessDoesNotExistsException(Exception):
    pass


class WorkerDoesNotExistsException(Exception):
    pass


class WrongMemoKey(Exception):
    pass


class GenesisBalanceDoesNotExistsException(Exception):
    pass


class InvalidWifError(Exception):
    pass


class AccountDoesNotExistsException(Exception):
    pass


class AssetDoesNotExistsException(Exception):
    pass


class BlockDoesNotExistsException(Exception):
    pass


class CommitteeMemberDoesNotExistsException(Exception):
    pass


class InvalidAssetException(Exception):
    pass


class InvalidMemoKeyException(Exception):
    pass


class InvalidMessageSignature(Exception):
    pass
