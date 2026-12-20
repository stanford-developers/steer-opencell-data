# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``LCO.csv``: a measured half-cell curve (vs Li/Li+) for LiCoO2.

Source: J. Qian, L. Liu, J. Yang, S. Li, X. Wang, H. L. Zhuang, Y. Lu,
"Electrochemical surface passivation of LiCoO2 particles at ultrahigh voltage and its
applications in lithium-based batteries", Nature Communications 9, 4918 (2018),
doi:10.1038/s41467-018-07296-6 (CC BY 4.0). The curve is in the paper's source data
for Fig. 4 (``41467_2018_7296_MOESM4_ESM.xlsx``, sheet "Figure 4c").

The half cells: reagent-grade LiCoO2 (Aladdin, 99.8 %, used as received), electrodes
of 12.6 mg/cm2 in CR2032 coin cells against lithium with an EC/DEC (1:1) electrolyte,
at room temperature, cycled between 3.0 V and 4.6 V: two cycles at 13.7 mA/g, then at
27.4 mA/g (0.1C of LiCoO2's theoretical 274 mAh/g).

How the curve is built:

* the bare LCO's third cycle ("Bare LCO 3rd", columns D and E): the first cycle at
  27.4 mA/g. The source data hold no earlier cycle.
* the column lists the charge, then the discharge from zero capacity again; it is cut
  where the capacity restarts. Points are kept while the capacity rises strictly.
* the readings are thinned (Ramer-Douglas-Peucker) to those needed to keep the
  curve within 0.01 mAh/g or 0.1 mV of every reading.
* the capacities are the paper's, per gram of LiCoO2: 212.6 mAh/g on charge and
  208.1 mAh/g on discharge, as its Fig. 4a gives for cycle 3 (97.88 %).

The publisher's file has no published checksum; this script records its SHA-256.

usage: python -I LCO_from_Qian2018.py <path to 41467_2018_7296_MOESM4_ESM.xlsx>
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import openpyxl

SOURCE_SHA256 = "ba8346f952c974112d23a3686f83a44c43db3e9f747e05bf2fbe58ec65c98435"
OUTPUT = Path(__file__).with_name("LCO.csv")
SHEET, LABEL, COLUMN = "Figure 4c", "Bare LCO 3rd", 2  # label in column C, data in D, E



# the thinned curve stays within this of every reading: (mAh/g, V)
TOLERANCE = (0.01, 0.0001)


def _thin(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker: the fewest readings that keep the curve within TOLERANCE
    of all of them. The first and last readings are always kept."""
    scaled = np.asarray(points, dtype=float) / TOLERANCE
    keep = np.zeros(len(scaled), dtype=bool)
    keep[[0, -1]] = True
    stack = [(0, len(scaled) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        chord = scaled[b] - scaled[a]
        rel = scaled[a + 1 : b] - scaled[a]
        length = float(np.hypot(*chord))
        if length:
            dist = np.abs(chord[0] * rel[:, 1] - chord[1] * rel[:, 0]) / length
        else:
            dist = np.hypot(rel[:, 0], rel[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > 1.0:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return [points[i] for i in np.flatnonzero(keep)]

def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _rising(points):
    kept: list[tuple[float, float]] = []
    for q, v in points:
        if not kept or q > kept[-1][0]:
            kept.append((q + 0.0, v))
    return kept


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        sys.exit(f"{path}: not the expected file (sha256 {digest})")
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(workbook[SHEET].iter_rows(min_row=3, values_only=True))
    if rows[0][COLUMN] != LABEL:
        sys.exit(f"'{LABEL}' is not where expected")
    points = [
        (_number(row[COLUMN + 1]), _number(row[COLUMN + 2]))
        for row in rows
        if _number(row[COLUMN + 1]) is not None and _number(row[COLUMN + 2]) is not None
    ]
    restart = next(k for k in range(1, len(points)) if points[k][0] < points[k - 1][0] - 1)
    charge, discharge = _thin(_rising(points[:restart])), _thin(_rising(points[restart:]))
    if not (charge[-1][1] > charge[0][1] and discharge[-1][1] < discharge[0][1]):
        sys.exit("the branches are not a charge and a discharge")
    return charge, discharge


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-1])
        return 2
    charge, discharge = build(Path(argv[0]))
    with OUTPUT.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Specific Capacity (mAh/g)", "Voltage (V)", "Step Name", "Step_ID"])
        for q, v in charge:
            writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_Chg", 1])
        for q, v in discharge:
            writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_DChg", 2])
    print(
        f"wrote {OUTPUT.name}: charge {len(charge)} points to {charge[-1][0]:.1f} mAh/g "
        f"({charge[0][1]:.3f}-{charge[-1][1]:.3f} V), discharge {len(discharge)} points to "
        f"{discharge[-1][0]:.1f} mAh/g ({discharge[0][1]:.3f}-{discharge[-1][1]:.3f} V)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
