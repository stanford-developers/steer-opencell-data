# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``NCA.csv``: a measured half-cell curve (vs Li/Li+) for the NCA of
Panasonic's NCR18650B.

Source: M. Dubarry, "Panasonic NCR18650B formation, RPT and half cell data set",
Zenodo (2016), doi:10.5281/zenodo.60232 (CC0), the data of A. Devie and
M. Dubarry, "Durability and Reliability of Electric Vehicle Batteries under
Electric Utility Grid Operations. Part 1: Cell-to-Cell Variations and
Preliminary Testing", Batteries 2, 28 (2016), doi:10.3390/batteries2030028.

The half cells (Hawai'i Natural Energy Institute): 0.97 cm2 discs of the
positive electrode harvested from a fresh cell, one side's coating removed, in
Swagelok cells against lithium, cycled between 3.0 V and 4.35 V. After
conditioning (one cycle at C/45, six at C/3.5) a reference performance test
cycles them at C/40, C/20, C/10, C/5, C/2 and C/1.

How the curve is built:

* the C/40 charge and discharge of that test (``Upload/Half cell/PE/[02]
  RPT.mat``: ``ch_data[1]`` and ``dis_data[0]``, the main step of each), as
  measured: the charge from the rested 3.49 V up to 4.35 V, and the discharge
  that came just before it (after a C/5 charge), from 4.31 V down to 3.00 V.
  Only readings at the step's constant current are kept (the discharge's last
  one, at half current, is not), and capacity must rise strictly (it does).
* capacity per gram uses the file's weight for electrode 2, 17.63 mg
  (``Cell_info.Weight``). The test's rate labels say so: they read 39, 19.5, 10,
  5, 2 and 0.98, which is 200 mAh/g x 17.63 mg over each current (electrode 1's
  18.03 mg would give 40, 20, 10, 5, 2 and 1.0). Its round currents (0.09 to
  3.6 mA) fit electrode 1 a little better (C/40.07 against C/39.19) but are set
  values; if these were electrode 1's data, the capacities would be 2.2 % lower
  (196.1 and 194.9 mAh/g). The data set does not say
  whether the weight is the active material or the whole coating.

usage: python -I NCA_from_Dubarry.py <path to Panasonic_NCR18650B_formation_and_RPT_tests.zip>
"""

from __future__ import annotations

import csv
import hashlib
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import scipy.io

SOURCE_MD5 = "6b6a9caa8ab053252bf8eb478717f95b"  # Zenodo's checksum of the archive
MEMBER = "Upload/Half cell/PE/[02] RPT.mat"
OUTPUT = Path(__file__).with_name("NCA.csv")

ELECTRODE = 2  # the electrode this file's test ran on (its rate labels match it)
NOMINAL_MAH_PER_G = 200  # Cell_info.Q_nom: what the test's C-rates are based on
C_RATE = 39  # the step's rate in chinfo/disinfo: "C/40" in the paper
CHARGE_STEP, DISCHARGE_STEP = 1, 0  # their rows in ch_data and dis_data


def _load(path: Path) -> dict:
    raw = path.read_bytes()
    # md5: Zenodo publishes the archive's md5 (not a security use)
    digest = hashlib.md5(raw).hexdigest()  # noqa: S324
    if digest != SOURCE_MD5:
        sys.exit(f"{path}: not the published archive (md5 {digest})")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        data = archive.read(MEMBER)
    return scipy.io.loadmat(io.BytesIO(data), squeeze_me=True, struct_as_record=False)


def _branch(rows: np.ndarray, sign: float, grams: float) -> list[tuple[float, float]]:
    """(mAh/g, V) at the step's constant current: rows are [Ah, V, s, A]."""
    amps = np.abs(rows[:, 3])
    steady = amps >= 0.95 * np.median(amps)
    points: list[tuple[float, float]] = []
    for amp_hours, volts in zip(sign * rows[steady, 0], rows[steady, 1]):
        capacity = amp_hours * 1000 / grams + 0.0  # + 0.0: no negative zero
        if points and capacity <= points[-1][0]:
            sys.exit("capacity does not rise strictly")
        points.append((float(capacity), float(volts)))
    return points


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """The charge and discharge branches as (mAh/g, V) points from capacity 0."""
    mat = _load(path)
    weights = {int(n): float(w) for n, w in mat["Cell_info"].Weight}
    grams = weights[ELECTRODE] / 1000
    chinfo, disinfo = mat["chinfo"], mat["disinfo"]
    if chinfo[CHARGE_STEP][2] != C_RATE or disinfo[DISCHARGE_STEP][2] != C_RATE:
        sys.exit("the C/40 steps are not where expected")
    charge = mat["ch_data"][CHARGE_STEP, 0]
    discharge = mat["dis_data"][DISCHARGE_STEP, 0]
    # the rate label is the nominal capacity (Q_nom x the electrode's weight) over the
    # current, as the test software computed it: it singles out the electrode
    for rows in (charge, discharge):
        amps = np.median(np.abs(rows[:, 3]))
        label = NOMINAL_MAH_PER_G * grams / (amps * 1000)
        if abs(label / C_RATE - 1) > 0.01:
            sys.exit(f"the C/40 rate label does not match electrode {ELECTRODE}")
    charged, discharged = _branch(charge, 1.0, grams), _branch(discharge, -1.0, grams)
    # the engine takes the longer branch for the charge: keep it so
    if discharged[-1][0] >= charged[-1][0]:
        sys.exit("the discharge is not shorter than the charge")
    return charged, discharged


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[-1])
        return 2
    charge, discharge = build(Path(argv[0]))
    with OUTPUT.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            ["Specific Capacity (mAh/g)", "Voltage (V)", "Step Name", "Step_ID"]
        )
        for q, volts in charge:
            writer.writerow([f"{q:.6f}", f"{volts:.6f}", "CC_Chg", 1])
        for q, volts in discharge:
            writer.writerow([f"{q:.6f}", f"{volts:.6f}", "CC_DChg", 2])
    q_ch, q_dis = charge[-1][0], discharge[-1][0]
    mid_ch = np.interp(q_ch / 2, *zip(*charge))
    mid_dis = np.interp(q_dis / 2, *zip(*discharge))
    print(
        f"wrote {OUTPUT.name}: charge {len(charge)} points to {q_ch:.1f} mAh/g "
        f"({charge[0][1]:.3f}-{charge[-1][1]:.3f} V), discharge {len(discharge)} points to "
        f"{q_dis:.1f} mAh/g ({discharge[0][1]:.3f}-{discharge[-1][1]:.3f} V); "
        f"discharge/charge {100 * q_dis / q_ch:.1f} %, hysteresis at half capacity "
        f"{1000 * (mid_ch - mid_dis):.0f} mV"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
