# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``NMC111.csv`` and ``NMC532.csv``: measured half-cell curves (vs Li/Li+) for
NMC111 and NMC532 on commercial electrode sheets.

Source: E. Flores, S. Krishnamurthi, K. Stokes-Rodriguez, J. C. Guldahl, C. Hakim,
S. Clark, N. P. Wagner, S. Obrador Rey, A. Bernabeu-Santisteban, "Half-Cell
Open-Circuit Voltage of Several Lithium-Ion Battery Active Materials Measured under
Various Electrochemical Protocols", version 3, Zenodo (2026),
doi:10.5281/zenodo.20086298 (CC BY 4.0). No companion paper yet.

The half cells (SINTEF): 14 mm discs in R2032 coin cells against lithium, at room
temperature, on the data set's p-OCV protocol: five cycles at C/50 with an 8 h rest at
each cut-off, 3.0-4.3 V.

* NMC111: a commercial electrode (90 wt % active, 13.3 mg/cm2, 69 um; batch ID
  ``customcells``), cell ``sintef-nmc111-R2032-customcells-9d3ce5``.
* NMC532: a commercial electrode (96.62 wt % active, 20.4 mg/cm2, 96 um; batch ID
  ``gelon``), cell ``sintef-nmc532-R2032-gelon-2a2be3``.

The data set does not name the electrodes' makers; the batch IDs probably do.

How each curve is built:

* the first cycle's charge and discharge (``Cycle Count / 1`` = 1), each the run of
  readings at its constant current; the rests are left out.
* capacity is the current integrated over time (trapezoid), per gram of the active
  mass in ``metadata.csv``: for NMC111, 20.43 mg, the coating's measured mass times the
  maker's 90 wt %; for NMC532, 31.40 mg, from the maker's nominal loading (the data
  set's version 3 notes). Each is one value for both cells of its batch.
* readings are kept while the capacity rises strictly.
* the readings are thinned (Ramer-Douglas-Peucker) to those needed to keep the
  curve within 0.01 mAh/g or 0.1 mV of every reading.

Reading the Parquet files needs ``pyarrow``.

usage: python -I NMC_from_SINTEF.py <directory holding metadata.csv and the two files>
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
METADATA = ("metadata.csv", "daa9d9229c6fbe53cf099ea1a9645a9d")  # Zenodo's md5s
CELLS = {
    "NMC111": (
        "sintef__sintef-nmc111-R2032-customcells-9d3ce5__20250625__p-ocv__RT.bdf.parquet",
        "1b185bc2eb4427090b1dc94cab938d71",
    ),
    "NMC532": (
        "sintef__sintef-nmc532-R2032-gelon-2a2be3__20250607__p-ocv__RT.bdf.parquet",
        "934846a01bfccd4058aaa3d19424ee4f",
    ),
}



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

def _checked(folder: Path, name: str, md5: str) -> Path:
    path = folder / name
    # md5: Zenodo publishes each file's md5 (not a security use)
    digest = hashlib.md5(path.read_bytes()).hexdigest()  # noqa: S324
    if digest != md5:
        sys.exit(f"{path}: not the published file (md5 {digest})")
    return path


def _first_cycle(frame: pd.DataFrame, grams: float):
    """The first cycle's (charge, discharge) as (mAh/g, V) points from capacity 0."""
    frame = frame[frame["Cycle Count / 1"] == 1]
    t = frame["Test Time / s"].to_numpy(float)
    amps = frame["Current / A"].to_numpy(float)
    volts = frame["Voltage / V"].to_numpy(float)
    floor = 0.05 * np.median(np.abs(amps[amps != 0]))
    sign = np.where(amps > floor, 1, np.where(amps < -floor, -1, 0))
    edges = np.flatnonzero(np.diff(sign)) + 1
    branches = {}
    for a, b in zip(np.r_[0, edges], np.r_[edges, len(sign)]):
        if sign[a] == 0 or b - a < 20:
            continue
        if int(sign[a]) in branches:
            sys.exit("more than one run in one direction in the first cycle")
        step = np.diff(t[a:b]) * (np.abs(amps[a + 1 : b]) + np.abs(amps[a : b - 1])) / 2
        mah = np.concatenate([[0.0], np.cumsum(step)]) / 3.6
        points: list[tuple[float, float]] = []
        for q, v in zip(mah / grams, volts[a:b]):
            if not points or q > points[-1][0]:
                points.append((float(q) + 0.0, float(v)))
        branches[int(sign[a])] = _thin(points)
    return branches[1], branches[-1]


def build(folder: Path) -> dict[str, tuple[list, list]]:
    meta = pd.read_csv(_checked(folder, *METADATA))
    curves = {}
    for name, (fname, md5) in CELLS.items():
        row = meta[meta["BDF names"] == fname].iloc[0]
        grams = float(row["Mass of Active Material / mg"]) / 1000
        frame = pd.read_parquet(_checked(folder, fname, md5))
        curves[name] = _first_cycle(frame, grams)
    return curves


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-1])
        return 2
    for name, (charge, discharge) in build(Path(argv[0])).items():
        output = HERE / f"{name}.csv"
        with output.open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["Specific Capacity (mAh/g)", "Voltage (V)", "Step Name", "Step_ID"])
            for q, v in charge:
                writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_Chg", 1])
            for q, v in discharge:
                writer.writerow([f"{q:.6f}", f"{v:.6f}", "CC_DChg", 2])
        print(
            f"wrote {output.name}: charge {len(charge)} points to {charge[-1][0]:.1f} mAh/g, "
            f"discharge {len(discharge)} points to {discharge[-1][0]:.1f} mAh/g"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
