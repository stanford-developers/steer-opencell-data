# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``NCA.csv``: a half-cell curve (vs Li/Li+) for the high-nickel NCA in
Molicel's INR21700-P45B, derived from the positive-electrode OCP that
Dickinson et al. (2026) publish.

Source: the BPX parameter set ``jesaea1c1supp3.json`` (supplementary data of
E. J. F. Dickinson, C. Zor, K. Lukow, K. O'Regan and G. White, J. Electrochem.
Soc. 173, 190507 (2026), doi:10.1149/1945-7111/aea1c1, CC BY-NC-ND 4.0;
https://iopscience.iop.org/article/10.1149/1945-7111/aea1c1/data). The paper
fits that OCP to C/30 pseudo-OCV half-cell measurements of electrodes harvested
from the cell (25 °C, resistance- and charge-corrected).

How the curve is built:

* one unit of the BPX lithiation extent x is 278.9 mAh/g, the paper's
  pure-material specific capacity (Table II: c_max F / rho, with
  c_max = 49 334 mol/m3 and rho = 4.74 g/cm3).
* charge: from 3.00 V (x = 0.99989; the half-cell tests' lower cutoff, beyond
  which the fit diverges) up to 4.30 V (x = 0.2112), the cutoff the database's
  other layered oxides use.
* discharge: the same OCP from 4.30 V back down to x = 0.937, the paper's
  positive-electrode lithiation at SOC = 0 in the full cell (Table II). This
  stands in for the first-cycle loss, giving a first-cycle efficiency of 92.5 %.
  Below that, the curve is assumed to drop in a straight line to 2.50 V over
  1 mAh/g.
* no hysteresis or polarisation: an equilibrium (low-rate) curve.

usage: python -I NCA_from_BPX.py <path to jesaea1c1supp3.json>
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

SOURCE_SHA256 = "d195f65839d065019e2f619fd3c285ae19c84e301bcbb386d30d15cc49e5ed50"
OUTPUT = Path(__file__).with_name("NCA.csv")

SPECIFIC_CAPACITY = 278.9  # mAh/g per unit of lithiation extent (Table II)
CHARGE_START_V = 3.00  # the half-cell tests' lower cutoff
CHARGE_CUTOFF_V = 4.30
X_SOC0 = 0.937  # positive lithiation extent at SOC = 0 (Table II)
KNEE_CAPACITY = 1.0  # mAh/g over which the discharge drops to DISCHARGE_END_V
DISCHARGE_END_V = 2.50
KNEE_POINTS = 10


def _ocp(path: Path) -> tuple[np.ndarray, np.ndarray]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SOURCE_SHA256:
        sys.exit(f"{path}: not the published parameter set (sha256 {digest})")
    ocp = json.loads(raw)["Parameterisation"]["Positive electrode"]["OCP [V]"]
    x = np.asarray(ocp["x"], dtype=float)
    v = np.asarray(ocp["y"], dtype=float)
    if not np.all(np.diff(x) > 0):
        sys.exit("the OCP's lithiation extents are not strictly increasing")
    return x, v


def build(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """The charge and discharge branches as (mAh/g, V) points from capacity 0."""
    x, v = _ocp(path)
    # the OCP between the two cutoffs (with a margin): it must fall as x rises
    near = (v >= CHARGE_START_V - 0.2) & (v <= CHARGE_CUTOFF_V + 0.2)
    xs, vs = x[near], v[near]
    if not (np.all(np.diff(np.flatnonzero(near)) == 1) and np.all(np.diff(vs) < 0)):
        sys.exit("the OCP does not fall steadily between 3.00 V and 4.30 V")
    x_cut = float(np.interp(-CHARGE_CUTOFF_V, -vs, xs))
    x_start = float(np.interp(-CHARGE_START_V, -vs, xs))
    inside = (xs > x_cut) & (xs < x_start)
    xw, vw = xs[inside], vs[inside]

    # charge: x from x_start down to x_cut
    charge = [(0.0, CHARGE_START_V)]
    charge += [
        ((x_start - xi) * SPECIFIC_CAPACITY, vi) for xi, vi in zip(xw[::-1], vw[::-1])
    ]
    charge.append(((x_start - x_cut) * SPECIFIC_CAPACITY, CHARGE_CUTOFF_V))

    # discharge: x from x_cut up to X_SOC0, then the assumed drop to 2.50 V
    v_soc0 = float(np.interp(X_SOC0, xs, vs))
    below = xw < X_SOC0
    discharge = [(0.0, CHARGE_CUTOFF_V)]
    discharge += [
        ((xi - x_cut) * SPECIFIC_CAPACITY, vi) for xi, vi in zip(xw[below], vw[below])
    ]
    q_soc0 = (X_SOC0 - x_cut) * SPECIFIC_CAPACITY
    discharge.append((q_soc0, v_soc0))
    for k in range(1, KNEE_POINTS + 1):
        f = k / KNEE_POINTS
        discharge.append(
            (q_soc0 + f * KNEE_CAPACITY, v_soc0 + f * (DISCHARGE_END_V - v_soc0))
        )
    return charge, discharge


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
    print(
        f"wrote {OUTPUT.name}: charge {len(charge)} points to {q_ch:.1f} mAh/g, "
        f"discharge {len(discharge)} points to {q_dis:.1f} mAh/g "
        f"(first-cycle efficiency {100 * q_dis / q_ch:.1f} %)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
