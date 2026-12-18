# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Tests for the manufacturing upload (``--section manufacturing``): a process is
a metadata-only item, a machine or a factory goes to S3 and then to DynamoDB,
and every table refuses a name with "/", a name used twice in one batch, and a column
that the upload would drop.

The upload runs against an in-memory stand-in for DynamoDB and S3, so nothing
here reaches AWS or needs the engine installed.
"""

from __future__ import annotations

import copy
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from steer_opencell_data.cli import migrate_record as mr

# The data API's contract: MANUFACTURING_METADATA_COLUMNS in
# steer-data-infrastructure lambda/functions/config.py.
LAMBDA_COLUMNS = {
    "processes": [
        "name",
        "position",
        "process_id",
        "process_name",
        "input_types",
        "output_type",
        "form_factor",
        "internal_construction",
        "date_created",
        "version",
    ],
    "machines": [
        "name",
        "position",
        "process_id",
        "kind",
        "date_created",
        "version",
        "reference",
    ],
    "factories": [
        "name",
        "description",
        "form_factor",
        "internal_construction",
        "cell_name",
        "date_created",
        "version",
        "reference",
    ],
}


# -- an in-memory AWS ------------------------------------------------------


class FakeWriter:
    """``AWSWriter`` in memory, with conditional writes.

    Copied from tests/test_teardown_metadata.py. It also keeps the uploaded
    objects, counts the puts, can fail a put, and answers the access checks
    that ``main`` makes.
    """

    def __init__(self) -> None:
        self.items: dict[tuple[str, str], dict[str, Any]] = {}
        self.uploaded: list[str] = []
        self.objects: dict[str, bytes] = {}
        self.deleted_objects: list[str] = []
        self.puts = 0
        self.fail_put = False
        self.before_write = None  # hook: simulate a concurrent admin edit

    def validate_access(self) -> None:
        pass

    def item_exists(self, table_name: str, name: str) -> bool:
        return (table_name, name) in self.items

    def _check(self, key, expect) -> None:
        if expect is None:
            return
        item = self.items.get(key)
        if expect.new:
            if item is not None:
                raise mr.ConditionFailed("exists")
        elif item is None or item.get("metadata_updated_at") != expect.updated_at:
            raise mr.ConditionFailed("changed")

    def upload_object(self, key: str, blob: bytes) -> None:
        self.uploaded.append(key)
        self.objects[key] = blob

    def delete_object(self, key: str) -> None:
        self.deleted_objects.append(key)
        self.objects.pop(key, None)

    def get_item(self, table_name: str, name: str):
        item = self.items.get((table_name, name))
        return copy.deepcopy(item) if item else None

    def query_table(self, table_name: str):
        return [
            copy.deepcopy(i) for (t, _n), i in self.items.items() if t == table_name
        ]

    def put_item(self, item, expect=None) -> None:
        if self.before_write:
            hook, self.before_write = self.before_write, None
            hook()
        if self.fail_put:
            raise RuntimeError("DynamoDB is down")
        key = (item["table_name"], item["name"])
        self._check(key, expect)
        assert not any(
            isinstance(v, float) for v in _walk(item)
        ), "floats reach DynamoDB"
        self.puts += 1
        self.items[key] = copy.deepcopy(
            {k: v for k, v in item.items() if v is not None}
        )

    def update_attrs(self, table_name, name, set_attrs, remove_attrs=(), expect=None):
        if self.before_write:
            hook, self.before_write = self.before_write, None
            hook()
        key = (table_name, name)
        item = self.items.get(key)
        if item is None or item.get("deleted"):
            raise mr.ConditionFailed("gone")
        self._check(key, expect)
        item.update(copy.deepcopy(set_attrs))
        for attr in remove_attrs:
            item.pop(attr, None)


def _walk(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v)
    else:
        yield value


# -- rows ------------------------------------------------------------------


def process_row(name="anode_mixing", position=1, **extra) -> dict[str, Any]:
    return {
        "name": name,
        "position": position,
        "process_id": name,
        "process_name": "Anode mixing",
        "input_types": '["steer_opencell_design.Materials.Binders.Binder"]',
        "output_type": "steer_opencell_production.Components.Slurry.Slurry",
        "form_factor": None,
        "internal_construction": None,
        "date_created": "2026-12-01 12:00:00",
        "version": "1.2.0",
        **extra,
    }


def machine_row(name="Dummy anode mixer", position=1, **extra) -> dict[str, Any]:
    return {
        "name": name,
        "position": position,
        "process_id": "anode_mixing",
        "kind": "AnodeMixer",
        "object": b"\x82serialized machine",
        "date_created": "2026-12-01 12:00:00",
        "version": "1.2.0",
        "reference": "Dummy values",
        **extra,
    }


def factory_row(name="Cylindrical cell factory, wound", **extra) -> dict[str, Any]:
    return {
        "name": name,
        "description": "Mixing to cylindrical assembly, with a winder. 10 processes.",
        "form_factor": "Cylindrical Cell",
        "internal_construction": "Wound Jelly Roll",
        "cell_name": "LFP Cylindrical Tabless Cell",
        "object": b"\x82serialized factory",
        "date_created": "2026-12-14 12:00:00",
        "version": "1.2.0",
        "reference": "Dummy values",
        **extra,
    }


def material_row(name="LFP", **extra) -> dict[str, Any]:
    return {
        "name": name,
        "object": b"blob",
        "date": "2026-01-01",
        "version": "0.1.49",
        "reference": "Vendor",
        **extra,
    }


def cell_row(name="Cell A", **extra) -> dict[str, Any]:
    return {
        "name": name,
        "object": b"blob",
        "form_factor": "cylindrical",
        "internal_construction": "wound",
        "date_created": "2026-10-14 16:00:00",
        "version": "1.3.3",
        "chemistry": "Li/Li+",
        **extra,
    }


def full_row(table_name: str, name: str) -> dict[str, Any]:
    """A row with every column that the upload of ``table_name`` carries."""
    row: dict[str, Any] = {c: "x" for c in mr.uploaded_columns(table_name)}
    row["name"] = name
    if "object" in row:
        row["object"] = b"blob"
    if "position" in row:
        row["position"] = 1
    if "metadata" in row:
        row["metadata"] = "{}"  # JSON text, as the build scripts store it
    return row


def upload(row, table_name, writer=None, dry_run=False):
    writer = writer or FakeWriter()
    mr.migrate_single_record(row, table_name, writer, dry_run=dry_run, quiet=True)
    return writer


def write_db(path: Path, tables: dict[str, list[dict[str, Any]]]) -> Path:
    """A throwaway SQLite database with these rows (columns from the first)."""
    with closing(sqlite3.connect(path)) as conn:
        for table_name, rows in tables.items():
            columns = list(rows[0])
            conn.execute(f"CREATE TABLE [{table_name}] ({', '.join(columns)})")
            conn.executemany(
                f"INSERT INTO [{table_name}] VALUES ({', '.join('?' * len(columns))})",
                [tuple(row[c] for c in columns) for row in rows],
            )
        conn.commit()
    return path


# -- the section -----------------------------------------------------------


def test_the_columns_equal_the_data_api_contract() -> None:
    assert mr.MANUFACTURING_METADATA_COLUMNS == LAMBDA_COLUMNS


def test_manufacturing_is_a_section() -> None:
    assert list(mr.SECTIONS) == ["materials", "cells", "manufacturing"]
    assert mr.SECTIONS["manufacturing"] == ["factories", "machines", "processes"]
    assert {"factories", "machines", "processes"} <= mr.ALL_TABLES
    assert mr.METADATA_ONLY_TABLES == {"processes"}
    args = mr.parse_args(["--table", "all", "--section", "manufacturing"])
    assert (args.table, args.section) == ("all", "manufacturing")
    with pytest.raises(SystemExit):
        mr.parse_args(["--table", "all", "--section", "factories"])


@pytest.mark.parametrize(
    ("table_name", "route"),
    [
        ("processes", "GET /manufacturing/processes/x"),
        ("machines", "GET /manufacturing/machines/x"),
        ("factories", "GET /manufacturing/factories/x"),
        ("cathode_materials", "GET /materials/cathode_materials/x"),
        ("teardowns", "GET /cells/teardowns/x"),
    ],
)
def test_the_verify_route_follows_the_section(table_name: str, route: str) -> None:
    assert mr.verify_endpoint(table_name, "x") == route


# -- processes: metadata-only items ----------------------------------------


def test_a_process_is_one_put_with_no_s3_object() -> None:
    writer = upload(process_row(), "processes")
    assert writer.puts == 1
    assert writer.uploaded == []
    item = writer.items[("processes", "anode_mixing")]
    assert "s3_key" not in item and "object" not in item
    assert item["visibility"] == "public"
    assert item["position"] == 1 and isinstance(item["position"], int)
    carried = [c for c in LAMBDA_COLUMNS["processes"] if process_row()[c] is not None]
    assert set(item) == {"table_name", "visibility", *carried}


def test_a_process_upload_replaces_the_whole_item() -> None:
    writer = FakeWriter()
    writer.items[("processes", "anode_mixing")] = {
        "table_name": "processes",
        "name": "anode_mixing",
        "s3_key": "processes/anode_mixing/old.msgpack",
        "form_factor": "Pouch Cell",
    }
    upload(process_row(), "processes", writer)
    item = writer.items[("processes", "anode_mixing")]
    assert "s3_key" not in item and "form_factor" not in item


def test_the_single_process_preview_has_no_object(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    writer = fake_aws(monkeypatch)
    db = write_db(tmp_path / "database.db", {"processes": [process_row()]})
    argv = ["--table", "processes", "--name", "anode_mixing", "--yes"]
    assert mr.main(argv + ["--sqlite-path", str(db)]) == 0
    out = capsys.readouterr().out
    assert "no object (a metadata-only item)" in out
    assert "Verify: GET /manufacturing/processes/anode_mixing" in out
    assert writer.uploaded == [] and writer.puts == 1


# -- machines: S3, then DynamoDB -------------------------------------------


def test_a_machine_goes_to_s3_then_dynamodb() -> None:
    writer = upload(machine_row(), "machines")
    item = writer.items[("machines", "Dummy anode mixer")]
    key = item["s3_key"]
    assert key.startswith("machines/Dummy anode mixer/") and key.endswith(".msgpack")
    assert writer.uploaded == [key]
    assert writer.objects[key] == b"\x82serialized machine"
    assert set(item) == {
        "table_name",
        "s3_key",
        "visibility",
        *LAMBDA_COLUMNS["machines"],
    }
    assert item["kind"] == "AnodeMixer" and item["position"] == 1


def test_a_factory_goes_to_s3_then_dynamodb() -> None:
    writer = upload(factory_row(), "factories")
    item = writer.items[("factories", "Cylindrical cell factory, wound")]
    key = item["s3_key"]
    assert key.startswith("factories/Cylindrical cell factory, wound/")
    assert key.endswith(".msgpack")
    assert writer.uploaded == [key]
    assert writer.objects[key] == b"\x82serialized factory"
    assert set(item) == {
        "table_name",
        "s3_key",
        "visibility",
        *LAMBDA_COLUMNS["factories"],
    }
    assert item["cell_name"] == "LFP Cylindrical Tabless Cell"


def test_a_failed_machine_write_removes_its_s3_object() -> None:
    writer = FakeWriter()
    writer.fail_put = True
    with pytest.raises(RuntimeError, match="DynamoDB is down"):
        upload(machine_row(), "machines", writer)
    assert writer.items == {}
    assert len(writer.uploaded) == 1
    assert writer.deleted_objects == writer.uploaded
    assert writer.objects == {}


def test_values_go_to_dynamodb_as_decimals_never_floats() -> None:
    writer = upload(process_row(position=3.0), "processes")
    assert writer.items[("processes", "anode_mixing")]["position"] == Decimal("3")
    item = mr.build_dynamodb_item(machine_row(position=2.5), "machines", "key")
    assert item["position"] == Decimal("2.5")


def test_a_dry_run_writes_nothing() -> None:
    writer = FakeWriter()
    upload(process_row(), "processes", writer, dry_run=True)
    upload(machine_row(), "machines", writer, dry_run=True)
    assert writer.items == {} and writer.uploaded == [] and writer.puts == 0


# -- refusals, for every table ---------------------------------------------


@pytest.mark.parametrize("table_name", sorted(mr.ALL_TABLES))
def test_a_name_with_a_slash_is_refused(table_name: str) -> None:
    row = full_row(table_name, "Dummy prismatic assembler, 30 cells/min")
    assert mr.row_problems(full_row(table_name, "fine"), table_name) == []
    writer = FakeWriter()
    with pytest.raises(ValueError, match="holds a '/'"):
        upload(row, table_name, writer)
    assert writer.items == {} and writer.uploaded == []


def test_a_name_used_twice_in_a_batch_is_refused_before_any_write() -> None:
    writer = FakeWriter()
    batch = {
        "processes": [process_row()],
        "machines": [machine_row(position=1), machine_row(position=2)],
    }
    with pytest.raises(ValueError, match="2 rows have this name"):
        mr.migrate_batch(batch, writer)
    assert writer.items == {} and writer.uploaded == []


def test_one_name_in_two_tables_is_fine() -> None:
    batch = {"processes": [process_row(name="x")], "machines": [machine_row(name="x")]}
    assert mr.upload_problems(batch) == []


@pytest.mark.parametrize(
    ("table_name", "row", "column"),
    [
        ("processes", process_row(object=b"blob"), "object"),
        ("machines", machine_row(notes="x"), "notes"),
        ("factories", factory_row(position=1), "position"),
        ("cathode_materials", material_row(colour="red"), "colour"),
        ("cell_references", cell_row(slug="cell-a"), "slug"),
    ],
)
def test_a_column_the_upload_would_drop_is_refused(
    table_name: str, row: dict[str, Any], column: str
) -> None:
    writer = FakeWriter()
    with pytest.raises(
        ValueError, match=rf"would drop the SQLite column\(s\) {column}"
    ):
        upload(row, table_name, writer)
    assert writer.items == {} and writer.uploaded == []


def test_a_teardowns_metadata_and_slug_are_carried() -> None:
    row = cell_row(metadata='{"model": "4680"}', slug="cell-a")
    assert mr.row_problems(row, "teardowns") == []


def test_a_manufacturing_row_needs_every_contract_column() -> None:
    row = process_row()
    del row["position"]
    problems = mr.row_problems(row, "processes")
    assert problems == [
        "processes: SQLite has no position column (rebuild database.db)"
    ]
    with pytest.raises(ValueError, match="no position column"):
        upload(row, "processes")


# -- main(), end to end ----------------------------------------------------


def fake_aws(monkeypatch) -> FakeWriter:
    writer = FakeWriter()
    monkeypatch.setattr(mr, "AWSWriter", lambda *args: writer)
    monkeypatch.setenv("DYNAMODB_TABLE", "test-table")
    monkeypatch.setenv("S3_BUCKET", "test-bucket")
    return writer


SECTION = ["--table", "all", "--section", "manufacturing", "--yes"]


def test_main_uploads_the_manufacturing_section(tmp_path: Path, monkeypatch) -> None:
    writer = fake_aws(monkeypatch)
    db = write_db(
        tmp_path / "database.db",
        {
            "processes": [process_row(), process_row("cathode_mixing", 2)],
            "machines": [machine_row(), machine_row("Dummy cathode mixer", 2)],
        },
    )
    assert mr.main(SECTION + ["--sqlite-path", str(db)]) == 0
    assert sorted(writer.items) == [
        ("machines", "Dummy anode mixer"),
        ("machines", "Dummy cathode mixer"),
        ("processes", "anode_mixing"),
        ("processes", "cathode_mixing"),
    ]
    processes = [i for (t, _), i in writer.items.items() if t == "processes"]
    assert all("s3_key" not in i for i in processes)
    assert len(writer.uploaded) == 2


@pytest.mark.parametrize("dry_run", [False, True])
def test_main_refuses_a_bad_batch_and_writes_nothing(
    tmp_path: Path, monkeypatch, capsys, dry_run: bool
) -> None:
    writer = fake_aws(monkeypatch)
    db = write_db(
        tmp_path / "database.db",
        {
            "processes": [process_row()],
            "machines": [
                machine_row("Dummy prismatic assembler, 30 cells/min", 1),
                machine_row("Dummy pouch assembler", 2),
                machine_row("Dummy pouch assembler", 3),
            ],
        },
    )
    argv = SECTION + ["--sqlite-path", str(db)] + (["--dry-run"] if dry_run else [])
    assert mr.main(argv) == 1
    out = capsys.readouterr().out
    assert "nothing was uploaded" in out
    assert (
        "machines/Dummy prismatic assembler, 30 cells/min: the name holds a '/'" in out
    )
    assert "machines/Dummy pouch assembler: 2 rows have this name" in out
    assert writer.items == {} and writer.uploaded == []


def test_main_refuses_tables_without_name_and_position(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    # The first build of these tables (PR #24) gave the processes no name or
    # position, and the machines no position.
    writer = fake_aws(monkeypatch)
    old_process = {
        k: v for k, v in process_row().items() if k not in ("name", "position")
    }
    old_machine = {k: v for k, v in machine_row().items() if k != "position"}
    db = write_db(
        tmp_path / "database.db",
        {"processes": [old_process], "machines": [old_machine]},
    )
    assert mr.main(SECTION + ["--sqlite-path", str(db)]) == 1
    out = capsys.readouterr().out
    assert "processes: SQLite has no name, position column" in out
    assert "machines: SQLite has no position column" in out
    assert writer.items == {} and writer.uploaded == []


def test_the_packaged_tables_upload_cleanly(monkeypatch) -> None:
    writer = fake_aws(monkeypatch)
    assert mr.main(SECTION) == 0

    db = mr.find_default_database()
    with closing(sqlite3.connect(f"{Path(db).as_uri()}?mode=ro", uri=True)) as conn:
        counts = {
            t: conn.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
            for t in ("processes", "machines", "factories")
        }
        blobs = {
            t: dict(conn.execute(f"SELECT name, object FROM [{t}]"))
            for t in ("machines", "factories")
        }

    processes = {n: i for (t, n), i in writer.items.items() if t == "processes"}
    machines = {n: i for (t, n), i in writer.items.items() if t == "machines"}
    factories = {n: i for (t, n), i in writer.items.items() if t == "factories"}
    assert (len(processes), len(machines), len(factories)) == (
        counts["processes"],
        counts["machines"],
        counts["factories"],
    )
    assert all("s3_key" not in i for i in processes.values())
    assert len(writer.uploaded) == len(machines) + len(factories)
    for table_name, items in (("machines", machines), ("factories", factories)):
        for name, item in items.items():
            assert writer.objects[item["s3_key"]] == blobs[table_name][name]


# -- the interactive picker ------------------------------------------------


def test_the_picker_offers_the_manufacturing_section(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    # Chain order, name order and insertion order all disagree here, so the test
    # tells ORDER BY position from ORDER BY name and from no ORDER BY at all.
    db = write_db(
        tmp_path / "database.db",
        {
            "processes": [
                process_row("cathode_mixing", 2),
                process_row("anode_mixing", 3),
                process_row("separator_cutting", 1),
            ],
            "machines": [machine_row()],
        },
    )
    answers = iter(["3", "0", "1"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    with mr.SQLiteReader(str(db)) as reader:
        assert [s["name"] for s in reader.get_records_summary("processes")] == [
            "separator_cutting",
            "cathode_mixing",
            "anode_mixing",
        ]
        assert mr.select_table_interactive(reader) == ["machines", "processes"]
        # the records come in chain order, so record 1 is position 1
        assert (
            mr.select_record_interactive(reader, "processes")["name"]
            == "separator_cutting"
        )
    out = capsys.readouterr().out
    assert "Manufacturing (2 tables)" in out
    assert "All manufacturing tables (2 tables, 4 records)" in out
