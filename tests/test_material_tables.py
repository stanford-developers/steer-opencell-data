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


# The cell tables' electrolyte_system column (data 0.1.9): every packaged cell has
# one, so the app's Cell Loader can filter by it without loading the cells.
SYSTEMS = {"liquid", "solid", "hybrid", "none"}


@pytest.mark.parametrize("table", ["cell_references", "teardowns"])
def test_every_cell_has_an_electrolyte_system(table):
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        rows = con.execute(f"SELECT name, electrolyte_system FROM {table}").fetchall()
    assert rows
    assert {name: system for name, system in rows if system not in SYSTEMS} == {}
    assert "electrolyte_system" in mr.metadata_columns(table)


def test_the_cylindrical_solid_state_reference_cell_is_packaged():
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        row = con.execute(
            "SELECT form_factor, chemistry, electrolyte_system FROM cell_references "
            "WHERE name = 'NMC811 Si-Composite Sulfide Cylindrical Cell'"
        ).fetchone()
    assert row == ("Cylindrical Cell", "Li/Li+", "solid")


def test_llzo_is_a_solid_electrolyte():
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        names = [name for (name,) in con.execute("SELECT name FROM solid_electrolyte_materials")]
    assert names == ["Li6PS5Cl", "LLZO"]


def test_the_anode_free_llzo_reference_cell_is_packaged():
    """An oxide solid separator with a liquid catholyte: the one hybrid reference."""
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        row = con.execute(
            "SELECT form_factor, internal_construction, chemistry, electrolyte_system "
            "FROM cell_references WHERE name = 'NMC811 Anode-Free LLZO Pouch Cell'"
        ).fetchone()
    assert row == ("Pouch Cell", "Punched Stack", "Li/Li+", "hybrid")


class _Writer:
    """Records the UpdateItem calls migrate_record makes."""

    def __init__(self):
        self.updates = []

    def update_attrs(self, table_name, name, set_attrs, remove_attrs=(), expect=None):
        self.updates.append((table_name, name, set_attrs))


def test_main_update_columns_refuses_other_modes_before_asking_anything(capsys):
    for other in (["--metadata-only"], ["--carry-from", "Old Name"]):
        argv = ["--table", "teardowns", "--name", "all", "--update-columns",
                "electrolyte_system", *other]
        assert mr.main(argv) == 1  # before the database, AWS or any prompt
        assert "cannot be combined" in capsys.readouterr().out


def test_main_update_columns_on_teardowns_asks_no_metadata_question(tmp_path, monkeypatch):
    writer = _Writer()
    writer.validate_access = lambda: None
    writer.item_exists = lambda table, name: True
    monkeypatch.setattr(mr, "AWSWriter", lambda *args: writer)
    monkeypatch.setenv("DYNAMODB_TABLE", "test-table")
    monkeypatch.setenv("S3_BUCKET", "test-bucket")
    monkeypatch.setattr(mr, "prompt_choice", lambda *a, **k: pytest.fail("asked a question"))
    monkeypatch.setattr("builtins.input", lambda *a: "y")  # "Proceed? [y/N]"
    db = tmp_path / "database.db"
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("CREATE TABLE teardowns (name, object, electrolyte_system)")
        conn.execute("INSERT INTO teardowns VALUES ('Cell A', 'x', 'liquid')")
        conn.commit()
    argv = ["--table", "teardowns", "--name", "all", "--update-columns",
            "electrolyte_system", "--sqlite-path", str(db)]
    assert mr.main(argv) == 0
    assert writer.updates == [("teardowns", "Cell A", {"electrolyte_system": "liquid"})]


def test_update_columns_sets_just_the_column_on_the_live_item():
    writer = _Writer()
    row = {"name": "NMC811 Anode-Free Sulfide Pouch Cell", "electrolyte_system": "solid",
           "object": "never uploaded"}
    mr.migrate_single_record(row, "cell_references", writer, quiet=True,
                             update_columns=("electrolyte_system",))
    assert writer.updates == [
        ("cell_references", row["name"], {"electrolyte_system": "solid"})
    ]
    with pytest.raises(ValueError, match="not metadata columns"):
        mr.migrate_single_record(row, "cell_references", writer, quiet=True,
                                 update_columns=("object",))
    with pytest.raises(ValueError, match="no value"):
        mr.migrate_single_record({"name": "x"}, "cell_references", writer, quiet=True,
                                 update_columns=("electrolyte_system",))
