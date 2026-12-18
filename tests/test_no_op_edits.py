# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Every stored cell is already what the engine makes of it: setting an electrode again,
as an edit of that electrode does, changes neither the cell's mass nor its energy.

The engine keeps an anode at least as wide as its cathode, and a separator at least as
wide as the electrode it covers, but only when the layup recomputes. A cell stored
otherwise moved on its first edit, even one that set a value it already had: OpenCell
bug 4 (2026-12-18), where the TESLA 4680's mass rose as its cathode active material
fell.

Needs steer-opencell-design (CI installs the release the cells were saved with); the
module is skipped without it.
"""

from __future__ import annotations

import importlib.resources
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

ocd = pytest.importorskip("steer_opencell_design")

DATABASE = Path(str(importlib.resources.files("steer_opencell_data") / "database.db"))
TABLES = ("teardowns", "cell_references")
CELL_CLASSES = {
    "Pouch Cell": "PouchCell",
    "Cylindrical Cell": "CylindricalCell",
    "Prismatic Cell": "PrismaticCell",
}


def _query(sql: str, *args):
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        return con.execute(sql, args).fetchall()


def _cells():
    for table in TABLES:
        for (name,) in _query(f"SELECT name FROM {table} ORDER BY name"):
            yield pytest.param(table, name, id=f"{table}:{name}")


def _numbers(cell) -> tuple[float, float]:
    return float(cell.mass), float(cell.energy)


@pytest.mark.parametrize("electrode", ["cathode", "anode"])
@pytest.mark.parametrize(("table", "name"), list(_cells()))
def test_setting_an_electrode_again_changes_nothing(table, name, electrode):
    ((form_factor, blob),) = _query(f"SELECT form_factor, object FROM {table} WHERE name = ?", name)
    cell_class = getattr(ocd, CELL_CLASSES[form_factor])
    stored = _numbers(cell_class.deserialize(blob))

    cell = cell_class.deserialize(blob)
    assembly = cell.reference_electrode_assembly
    layup = assembly.layup
    setattr(layup, electrode, getattr(layup, electrode))
    assembly.layup = layup
    cell.reference_electrode_assembly = assembly

    # On x86 Linux (CI) the engine recomputes a cell's energy about 2e-5 apart from the
    # value saved on a Mac, through any setter, even one that changes nothing. The drift
    # this test catches is far larger: 0.13 g of separator and up, 1.2 Wh on the TESLA 4680.
    mass, energy = _numbers(cell)
    assert mass == pytest.approx(stored[0], abs=0.01)
    assert energy == pytest.approx(stored[1], rel=1e-4)
