# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``TNO.csv``: a measured half-cell curve (vs Li/Li+) for TiNb2O7.

Source: Y. Son, H. Jang, B. Wen, C. Jo, A. S. Groombridge, A. Boies, M. G. Kim,
M. De Volder, "Compositional study of Ti-Nb oxide (TiNb2O7, Ti2Nb10O29, Ti2Nb14O39,
and TiNb24O62) anodes for high power Li ion batteries", Journal of Materials
Chemistry A 13, 9878-9885 (2025), doi:10.1039/d4ta08141b (CC BY 3.0). Data:
M. De Volder, Apollo, University of Cambridge (2025), doi:10.17863/CAM.116030
(CC BY 4.0), file ``Raw Data Set (Figure).xlsx``.

The half cells (the paper, open access as PMC11891643): lab-synthesised TiNb2O7 in
coin cells against lithium, TiNb2O7 : CMC/SBR : Super-P 8:1:1 on Cu foil at
1.5-2.0 mg/cm2, 1.3 M LiPF6 in EC:EMC:DEC 3:5:2 with 10 wt % FEC, cut-off 0.1-2.5 V,
tested in triplicate. The data set gives the first 0.05C (C/20) formation cycle of the
paper's Fig. 2a (sheet "figure 2", columns B and C: "Figure 2a (Formation: Voltage
Profile)", TiNb2O7). The text gives 278 mAh/g reversible at 88.1 % for that cycle; this
curve gives 274.9 mAh/g at 89.5 %, so it is probably one of the three cells. The
temperature is not stated.

How the curve is built:

* the column lists a short rest (2.01-2.10 V, at zero capacity), the lithiation from
  2.10 V down to 0.1 V, then the delithiation up to 2.5 V from zero capacity again. It
  is cut where the capacity restarts; each branch starts at its last zero-capacity
  reading.
* points are kept while the capacity rises strictly. The lithiation is written first
  (``CC_DChg``), as in the database's other anode curves.

usage: python -I TNO_from_Son2025.py <path to "Raw Data Set (Figure).xlsx">
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import openpyxl

SOURCE_MD5 = "ba1bedd430fc31ac88e1bed081cb90d3"  # Apollo's checksum of the file
OUTPUT = Path(__file__).with_name("TNO.csv")
SHEET, COLUMN = "figure 2", 1  # column B: capacity (mAh/g); C: voltage (V)


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _rising(points):
    """Strictly rising capacity, from the last reading at the branch's first capacity
    (a rest before the current starts is left out)."""
    start = 0
    while start + 1 < len(points) and points[start + 1][0] == points[0][0]:
        start += 1
    kept: list[tuple[float, float]] = []
    for q, v in points[start:]:
        if not kept or q > kept[-1][0]:
            kept.append((q + 0.0, v))
    return kept


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """(lithiation, delithiation) as (mAh/g, V) points from capacity 0."""
    # md5: Apollo publishes the file's md5 (not a security use)
    digest = hashlib.md5(path.read_bytes()).hexdigest()  # noqa: S324
    if digest != SOURCE_MD5:
        sys.exit(f"{path}: not the published file (md5 {digest})")
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(workbook[SHEET].iter_rows(min_row=1, values_only=True))
    if not str(rows[1][COLUMN]).startswith("Figure 2a") or rows[2][COLUMN] != "TiNb2O7":
        sys.exit("the TiNb2O7 formation profile is not where expected")
    points = [
        (_number(row[COLUMN]), _number(row[COLUMN + 1]))
        for row in rows[4:]
        if _number(row[COLUMN]) is not None and _number(row[COLUMN + 1]) is not None
    ]
    restart = next(k for k in range(1, len(points)) if points[k][0] < points[k - 1][0] - 1)
    lithiation, delithiation = _rising(points[:restart]), _rising(points[restart:])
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
        f"{lithiation[-1][0]:.1f} mAh/g ({lithiation[0][1]:.3f}-{lithiation[-1][1]:.3f} V), "
        f"delithiation {len(delithiation)} points to {delithiation[-1][0]:.1f} mAh/g"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
