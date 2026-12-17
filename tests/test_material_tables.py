# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
The packaged database's material tables and the upload tool's whitelist.

Read-only sqlite3 alone: neither the engine nor AWS is needed.
"""

from __future__ import annotations

import importlib.resources
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from steer_opencell_data.cli import migrate_record as mr

DATABASE = Path(str(importlib.resources.files("steer_opencell_data") / "database.db"))


def _material_tables() -> set[str]:
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        rows = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_materials'"
        ).fetchall()
    return {name for (name,) in rows}


def test_every_material_table_can_be_uploaded():
    # A table migrate_record does not list is refused by --table and skipped by
    # --section materials (and the data API's MATERIAL_TABLES refuses it too).
    assert _material_tables() <= set(mr.MATERIAL_TABLES)


@pytest.mark.parametrize("table", ["solid_electrolyte_materials", "interlayer_materials"])
def test_the_solid_state_tables_are_populated(table):
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        names = [name for (name,) in con.execute(f"SELECT name FROM {table}")]
    assert names


def test_the_solid_state_reference_cell_is_packaged():
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        row = con.execute(
            "SELECT form_factor, internal_construction, chemistry FROM cell_references "
            "WHERE name = 'NMC811 Anode-Free Sulfide Pouch Cell'"
        ).fetchone()
    assert row == ("Pouch Cell", "Punched Stack", "Li/Li+")
