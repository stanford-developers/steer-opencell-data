#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Add and fill the cell tables' ``electrolyte_system`` column without rebuilding cells.

``electrolyte_system`` is what conducts ions in a cell: ``liquid``, ``solid``,
``hybrid`` (both) or ``none`` (steer-opencell-design 1.7.0's
``cell.electrolyte_system``). The cell listings carry it so the app's Cell Loader can
filter by it without loading every cell. The scripts store it when they are run; this
fills it for rows stored before the column existed, reading each row's own cell, so
the cells and their ``date_created`` are untouched.

Usage:
    python -m steer_opencell_data.cli.backfill_electrolyte_system            # update SQLite
    python -m steer_opencell_data.cli.backfill_electrolyte_system --dry-run  # show values only
    python -m steer_opencell_data.cli.backfill_electrolyte_system --check    # exit 1 if any is missing

Then ``migrate_record --update-columns electrolyte_system`` sets the column on the
items already in production (nothing goes to S3).

Needs steer-opencell-design 1.7.0 or later (``pip install -e .[scripts]``).
"""

from __future__ import annotations

import argparse
import os
import sys

# the cell tables this repository stores (production also has user_designs)
CELL_TABLES = ("cell_references", "teardowns")
COLUMN = "electrolyte_system"
SYSTEMS = ("liquid", "solid", "hybrid", "none")


def electrolyte_system_of(blob: str) -> str:
    """The stored cell's electrolyte system (deserialized with the engine)."""
    from steer_core.Mixins.Serializer import SerializerMixin

    cell = SerializerMixin.deserialize(blob)
    system = str(cell.electrolyte_system)
    if system not in SYSTEMS:
        raise ValueError(f"unexpected electrolyte system {system!r}")
    return system


def backfill(dry_run: bool = False, check: bool = False) -> int:
    """Fill the column; returns the number of rows that lack it (``check``) or were set."""
    os.environ.setdefault("OPENCELL_ENV", "development")
    from steer_opencell_data.DataManager import DataManager

    db = DataManager()
    cursor = db._cursor
    tables = [t for t in CELL_TABLES if t in set(db.get_table_names())]
    pending = 0
    for table in tables:
        if not check and not dry_run:
            db.ensure_columns(table, {COLUMN: "TEXT"})
        cursor.execute(f"PRAGMA table_info([{table}])")
        has_column = COLUMN in {row[1] for row in cursor.fetchall()}
        selected = f"name, object, {COLUMN}" if has_column else "name, object, NULL"
        rows = cursor.execute(f"SELECT {selected} FROM [{table}] ORDER BY name").fetchall()
        for name, blob, current in rows:
            if current in SYSTEMS:
                continue
            pending += 1
            if check:
                print(f"{table}/{name}: no {COLUMN}")
                continue
            system = electrolyte_system_of(blob)
            print(f"{table}/{name}: {system}" + (" (dry run)" if dry_run else ""))
            if not dry_run:
                cursor.execute(f"UPDATE [{table}] SET {COLUMN} = ? WHERE name = ?", (system, name))
    if not dry_run and not check:
        db._connection.commit()
    return pending


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="show the values, change nothing")
    parser.add_argument("--check", action="store_true", help="exit 1 if a row has no value")
    args = parser.parse_args(argv)
    pending = backfill(dry_run=args.dry_run, check=args.check)
    if args.check:
        print(f"{pending} row(s) without {COLUMN}")
        return 1 if pending else 0
    print(f"{pending} row(s) {'would be ' if args.dry_run else ''}set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
