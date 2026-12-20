# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``Nb18W16O93.csv``: a measured half-cell curve (vs Li/Li+) for the niobium
tungsten oxide Nb18W16O93.

Source: K. J. Griffith, K. M. Wiaderek, G. Cibin, L. E. Marbella, C. P. Grey,
"Niobium tungsten oxides for high-rate lithium-ion energy storage", Nature 559,
556-563 (2018), doi:10.1038/s41586-018-0347-0. Data: K. J. Griffith, K. M. Wiaderek,
G. Cibin, L. E. Marbella, C. P. Grey, "Supporting Data - Niobium Tungsten Oxides for
High-rate Lithium-ion Energy Storage", Apollo, University of Cambridge (2018),
doi:10.17863/CAM.25332 (CC BY 4.0), file ``Electrochemistry.zip``.

The half cells: lab-synthesised Nb18W16O93 in coin cells against lithium, cycled
between 1.0 V and 3.0 V.

How the curve is built:

* the Nb18W16O93 columns of ``Electrochemistry/Nb-W-O vs LTO VvsQgravimetric.txt``:
  its lithiation ("discharge", 3.0 V down to 1.0 V) and delithiation ("charge", up to
  3.0 V), the C/5 step of the rate test (the same curves as the C/5 columns of
  ``Nb18W16O93 VvsQ f-of-rate.txt``; the lithiation matches cycle 3 of
  ``Nb18W16O93 cycles1-5 VvsQ.txt``). C/5 is the slowest rate in the data.
* points are kept while the capacity rises strictly. The lithiation is written first
  (``CC_DChg``), as in the database's other anode curves.

The paper's other oxide, Nb16W5O55, is not used: its only full C/5 pair gives back
more than it took (248 against 237 mAh/g).

usage: python -I NbW_from_Griffith2018.py <path to Electrochemistry.zip>
"""

from __future__ import annotations

import csv
import hashlib
import io
import sys
import zipfile
from pathlib import Path

SOURCE_MD5 = "2e034dd1b299f5d559c07263829bee26"  # Apollo's checksum of the archive
MEMBER = "Electrochemistry/Nb-W-O vs LTO VvsQgravimetric.txt"
MATERIAL = "Nb18W16O93"
OUTPUT = Path(__file__).with_name("Nb18W16O93.csv")


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def _rising(points):
    kept: list[tuple[float, float]] = []
    for q, v in points:
        if not kept or q > kept[-1][0]:
            kept.append((q + 0.0, v))
    return kept


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """(lithiation, delithiation) as (mAh/g, V) points from capacity 0."""
    raw = path.read_bytes()
    # md5: Apollo publishes the archive's md5 (not a security use)
    digest = hashlib.md5(raw).hexdigest()  # noqa: S324
    if digest != SOURCE_MD5:
        sys.exit(f"{path}: not the published archive (md5 {digest})")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        text = archive.read(MEMBER).decode("utf-8", errors="replace")
    lines = text.replace("\r", "").split("\n")
    materials = [cell.strip() for cell in lines[0].split("\t")]
    kinds = [cell.strip() for cell in lines[2].split("\t")]
    columns = [k for k, name in enumerate(materials) if name == MATERIAL]
    if len(columns) != 4 or not kinds[columns[0]].startswith("discharge"):
        sys.exit(f"the {MATERIAL} columns are not where expected")
    lith, delith = [], []
    for line in lines[3:]:
        cells = line.split("\t")
        if len(cells) <= columns[3]:
            continue
        values = [_number(cells[k]) for k in columns]
        if values[0] is not None and values[1] is not None:
            lith.append((values[0], values[1]))
        if values[2] is not None and values[3] is not None:
            delith.append((values[2], values[3]))
    lithiation, delithiation = _rising(lith), _rising(delith)
    if not (lithiation[-1][1] < lithiation[0][1] and delithiation[-1][1] > delithiation[0][1]):
        sys.exit("the branches are not a lithiation and a delithiation")
    return lithiation, delithiation


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-1])
        return 2
    lithiation, delithiation = build(Path(argv[0]))
    with OUTPUT.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Specific Capacity (mAh/g)", "Voltage (V)", "Step Name", "Step_ID"])
        for q, v in lithiation:
            writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_DChg", 1])
        for q, v in delithiation:
            writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_Chg", 2])
    print(
        f"wrote {OUTPUT.name}: lithiation {len(lithiation)} points to "
        f"{lithiation[-1][0]:.1f} mAh/g, delithiation {len(delithiation)} points to "
        f"{delithiation[-1][0]:.1f} mAh/g"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
