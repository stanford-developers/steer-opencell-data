# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Tests for the packaged ``processes`` and ``machines`` tables, which
production_processes/processes.py builds.

They read the packaged database.db read-only with sqlite3 alone, so they need
neither the engine nor AWS. The last test also loads every machine with the
engine, and is skipped where the engine is not installed (as in CI).
"""

from __future__ import annotations

import ast
import importlib.resources
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Iterator

import pytest

from steer_opencell_data.cli import migrate_record as mr

REPO = Path(__file__).resolve().parents[1]
DATABASE = Path(str(importlib.resources.files("steer_opencell_data") / "database.db"))
TABLES = ("processes", "machines")


def engine_series() -> str:
    """``ENGINE_SERIES`` of processes.py, read without running the script."""
    tree = ast.parse((REPO / "production_processes" / "processes.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "ENGINE_SERIES"
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("processes.py sets no ENGINE_SERIES")


@pytest.fixture(scope="module")
def db() -> Iterator[sqlite3.Connection]:
    with closing(sqlite3.connect(f"{DATABASE.as_uri()}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        yield conn


def rows(db: sqlite3.Connection, table_name: str) -> list[dict[str, Any]]:
    """Every row of the table, in chain order."""
    return [
        dict(r) for r in db.execute(f"SELECT * FROM [{table_name}] ORDER BY position")
    ]


def columns(db: sqlite3.Connection, table_name: str) -> dict[str, str]:
    """``column -> declared type``, in table order."""
    return {r[1]: r[2] for r in db.execute(f"PRAGMA table_info([{table_name}])")}


def test_the_columns_are_the_ones_the_upload_carries(db: sqlite3.Connection) -> None:
    processes = columns(db, "processes")
    machines = columns(db, "machines")
    assert list(processes) == mr.MANUFACTURING_METADATA_COLUMNS["processes"]
    assert list(machines) == [
        "name",
        "position",
        "process_id",
        "kind",
        "object",
        "date_created",
        "version",
        "reference",
    ]
    assert [c for c in machines if c != "object"] == (
        mr.MANUFACTURING_METADATA_COLUMNS["machines"]
    )
    assert processes["position"] == machines["position"] == "INTEGER"


def test_a_process_is_named_by_its_id(db: sqlite3.Connection) -> None:
    assert [r["name"] for r in rows(db, "processes")] == [
        r["process_id"] for r in rows(db, "processes")
    ]


@pytest.mark.parametrize("table_name", TABLES)
def test_names_are_unique_and_hold_no_slash(
    db: sqlite3.Connection, table_name: str
) -> None:
    names = [r["name"] for r in rows(db, table_name)]
    assert names and all(isinstance(n, str) and n for n in names)
    assert len(names) == len(set(names))
    assert [n for n in names if "/" in n] == []


def test_every_machine_has_a_process_and_every_process_a_machine(
    db: sqlite3.Connection,
) -> None:
    processes = {r["process_id"] for r in rows(db, "processes")}
    served = {r["process_id"] for r in rows(db, "machines")}
    assert served - processes == set(), "machines of unknown processes"
    assert processes - served == set(), "processes without a machine"


def test_input_types_is_a_json_list_of_class_paths(db: sqlite3.Connection) -> None:
    for row in rows(db, "processes"):
        input_types = json.loads(row["input_types"])
        assert isinstance(input_types, list) and input_types, row["name"]
        assert all(isinstance(t, str) and "." in t for t in input_types), row["name"]
        assert isinstance(row["output_type"], str) and "." in row["output_type"]


def test_every_machine_has_an_object(db: sqlite3.Connection) -> None:
    stored = db.execute("SELECT name, typeof(object), length(object) FROM machines")
    for name, kind, size in stored:
        assert kind == "blob" and size > 0, name


@pytest.mark.parametrize("table_name", TABLES)
def test_positions_run_from_1_to_n(db: sqlite3.Connection, table_name: str) -> None:
    stored = db.execute(f"SELECT typeof(position), position FROM [{table_name}]")
    kinds, positions = zip(*stored)
    assert set(kinds) == {"integer"}  # not the bytes of a numpy integer
    assert sorted(positions) == list(range(1, len(positions) + 1))


def test_the_machines_follow_their_processes(db: sqlite3.Connection) -> None:
    place = {r["process_id"]: r["position"] for r in rows(db, "processes")}
    chain = [place[r["process_id"]] for r in rows(db, "machines")]
    assert chain == sorted(chain)


def test_every_row_has_one_version(db: sqlite3.Connection) -> None:
    versions = {r["version"] for t in TABLES for r in rows(db, t)}
    assert len(versions) == 1, versions
    assert versions.pop().startswith(engine_series())


def test_every_machine_loads_with_the_engine(db: sqlite3.Connection) -> None:
    pytest.importorskip("steer_opencell_production")
    from steer_opencell_production.Machines.Machine import _Machine

    for row in rows(db, "machines"):
        machine = _Machine.deserialize(row["object"])
        assert (machine.name, machine.kind) == (row["name"], row["kind"])
