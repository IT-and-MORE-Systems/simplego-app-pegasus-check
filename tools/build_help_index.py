#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Regenerate shared/help/index.json after a change to a help text or docs/SOURCES.md.

    python tools/build_help_index.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engine"))
from pegasus_check import helpindex  # noqa: E402

helpindex.write()
print("wrote shared/help/index.json")
