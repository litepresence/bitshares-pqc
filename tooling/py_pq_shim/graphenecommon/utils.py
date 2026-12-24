# -*- coding: utf-8 -*-
"""Minimal ``graphenecommon.utils`` stand-in for offline PQ unit tests."""

from __future__ import annotations

from datetime import datetime


def formatTime(*args, **kwargs):
    return ""


def timeFormat(*args, **kwargs):
    return "%Y-%m-%dT%H:%M:%S"


def formatTimeString(*args, **kwargs):
    return ""


def formatTimeFromNow(*args, **kwargs):
    return datetime.utcnow()


def parse_time(*args, **kwargs):
    return datetime.utcnow()


def assets_from_string(*args, **kwargs):
    return []
