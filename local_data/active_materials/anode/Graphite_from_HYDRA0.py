# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``Graphite (Vianode).csv``: a measured half-cell curve (vs Li/Li+) for the
graphite of the EU HYDRA project's 1 Ah graphite/LNMO cell.

Source: C. Schmitt, A. Johansson, X. Raynaud, E. J. Flores Cedeño, J. Mugisa,
D. Sotta, A. Martin, N. Schaeffer, C. Debruyne, Y. Reynier, S. Clark, D. Kopljar,
"Comprehensive parameter set and electrochemical data for a 1 Ah graphite/LNMO
battery cell for physical modelling as a blueprint for data reporting in battery
research", Scientific Data 13, 1793 (2026), doi:10.1038/s41597-026-08762-3. Data:
Zenodo, doi:10.5281/zenodo.21677554 (version 7, CC BY 4.0), file
``hydra0_lithium_graphite_qocv.bdf.csv``.

The half cells: 18 mm discs of the HYDRA0 negative electrode (96 wt % graphite from
Vianode, 1 wt % Super C45, 1.5 wt % CMC, 1.5 wt % SBR; 7.3 mg/cm2 of graphite, the
paper's Table 2) in a three-electrode EL-CELL against lithium with a lithium reference
ring, 1.2 M LiPF6 in EC:EMC 3:7 with 0.5 wt % FEC, at 25 C, after two C/5 formation
cycles.

How the curve is built:

* the file's lithiation (to 0.01 V) and the delithiation after it (to 1.5 V), both at
  a constant 0.128 mA, C/50 (50 h per branch). A short set-up step before the
  lithiation is left out.
* capacity is the current integrated over time (trapezoid), per gram of the paper's
  mean active loading times the disc area: 7.3 mg/cm2 x pi (0.9 cm)^2 = 18.58 mg.
* readings are kept while the capacity rises strictly. The lithiation is written
  first (``CC_DChg``), as in the database's other anode curves.
* the readings are thinned (Ramer-Douglas-Peucker) to those needed to keep the
  curve within 0.01 mAh/g or 0.1 mV of every reading.

usage: python -I Graphite_from_HYDRA0.py <path to hydra0_lithium_graphite_qocv.bdf.csv>
"""

from __future__ import annotations

import csv
import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE_MD5 = "56c958549d580f739665a7f4c40bc429"  # Zenodo's checksum of the file
OUTPUT = Path(__file__).with_name("Graphite (Vianode).csv")
GRAMS = 7.3e-3 * math.pi * 0.9**2  # active loading (g/cm2) x disc area (cm2)
MIN_MAH = 0.5  # the set-up step is far smaller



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

def _runs(frame: pd.DataFrame):
    """Constant-current runs as (sign of the current, mAh from the run's start, V)."""
    t = frame["Test Time / s"].to_numpy(float)
    amps = frame["Current / A"].to_numpy(float)
    volts = frame["Voltage / V"].to_numpy(float)
    floor = 0.05 * np.median(np.abs(amps[amps != 0]))
    sign = np.where(amps > floor, 1, np.where(amps < -floor, -1, 0))
    edges = np.flatnonzero(np.diff(sign)) + 1
    for a, b in zip(np.r_[0, edges], np.r_[edges, len(sign)]):
        if sign[a] == 0 or b - a < 20:
            continue
        step = np.diff(t[a:b]) * (np.abs(amps[a + 1 : b]) + np.abs(amps[a : b - 1])) / 2
        mah = np.concatenate([[0.0], np.cumsum(step)]) / 3.6
        if mah[-1] >= MIN_MAH:
            yield int(sign[a]), mah, volts[a:b]


def _points(mah: np.ndarray, volts: np.ndarray) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for q, v in zip(mah / GRAMS, volts):  # mAh per gram of graphite
        if not points or q > points[-1][0]:
            points.append((float(q) + 0.0, float(v)))
    return points


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """(lithiation, delithiation) as (mAh/g, V) points from capacity 0."""
    raw = path.read_bytes()
    # md5: Zenodo publishes the file's md5 (not a security use)
    digest = hashlib.md5(raw).hexdigest()  # noqa: S324
    if digest != SOURCE_MD5:
        sys.exit(f"{path}: not the published file (md5 {digest})")
    runs = list(_runs(pd.read_csv(path, encoding="latin-1")))
    first = next(k for k, run in enumerate(runs) if run[0] < 0)
    if len(runs) < first + 2 or runs[first + 1][0] < 0:
        sys.exit("expected a lithiation followed by a delithiation")
    lithiation = _thin(_points(runs[first][1], runs[first][2]))
    delithiation = _thin(_points(runs[first + 1][1], runs[first + 1][2]))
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
