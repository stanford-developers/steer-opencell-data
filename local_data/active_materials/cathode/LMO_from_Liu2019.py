# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``LMO.csv``: a half-cell curve (vs Li/Li+) for spinel LiMn2O4, digitized from a
published figure.

Source: T. Liu, A. Dai, J. Lu, Y. Yuan, Y. Xiao, L. Yu, M. Li, J. Gim, L. Ma, J. Liu,
C. Zhan, L. Li, J. Zheng, Y. Ren, T. Wu, R. Shahbazian-Yassar, J. Wen, F. Pan,
K. Amine, "Correlation between manganese dissolution and dynamic phase stability in
spinel-based lithium-ion battery", Nature Communications 10, 4721 (2019),
doi:10.1038/s41467-019-12626-3 (CC BY 4.0). Supplementary Fig. 2a, from the
supplementary information (``41467_2019_12626_MOESM1_ESM.pdf``, page 3, a
1065 x 437 px image).

The half cell (Argonne): stoichiometric LiMn2O4 from solid-state synthesis (850 C,
20 h), mixed 80:10:10 with carbon black and PVDF (about 10 mg of powder per
electrode), in a 2032 coin cell against lithium with 1.2 M LiPF6 in EC/EMC 3:7,
3.4-4.3 V. Supplementary Fig. 2a is its charge and discharge at 0.1C, the initial
capacity test of the Methods (123 mAh/g reversible in the text). Temperature not given.

How the curve is digitized:

* axes: the panel's tick marks (capacity 0-120 mAh/g every 20; voltage 3.4-4.2 V
  every 0.2, with the frame at 3.2 and 4.4 V), fitted by least squares; the script
  checks each tick is where stated and prints the worst tick's residual.
* curves: the blue pixels (LiMn2O4; the red curves are Li1.09Mn1.91O4) inside the
  frame and above the legend.
* branches: in each pixel column the blue runs are assigned by order. Left of the
  crossing (about 55 mAh/g) the discharge is the upper curve, right of it the charge;
  a single run at the crossing goes to both, and past the discharge's end to the
  charge. Where the red curve hides the blue one, the column is skipped.
* centre lines: each branch's pixels are averaged in bins of a parameter that rises
  along it (s = q/130 +- (V - 3.2)/1.2); each branch starts at zero capacity.

Expect about +-0.5 mAh/g and +-5 mV. Reading the PDF needs PyMuPDF.

usage: python -I LMO_from_Liu2019.py <path to 41467_2019_12626_MOESM1_ESM.pdf>
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pymupdf

SOURCE_SHA256 = "c225a4105224024377993968ca9781136cecb26a336dd0e4a294ee80d2c8f292"
OUTPUT = Path(__file__).with_name("LMO.csv")
PAGE = 2  # zero-based: the page of Supplementary Figure 2
SIZE = (1065, 437)

# panel (a), in the image's pixels: tick centres with their values (the capacity ticks
# below the frame, the voltage ticks left of it), and the plot area
Q_TICKS = [(0, 112.0), (20, 171.5), (40, 231.0), (60, 291.0), (80, 351.0), (100, 410.5), (120, 470.0)]
V_TICKS = [(4.4, 52.5), (4.2, 107.5), (4.0, 162.0), (3.8, 216.5), (3.6, 271.5), (3.4, 326.0), (3.2, 381.0)]
PLOT = (99, 499, 54, 336)  # x0, x1, y0, y1: inside the frame, above the legend


def _image(path: Path) -> np.ndarray:
    document = pymupdf.open(path)
    xref = document[PAGE].get_images(full=True)[0][0]
    pixmap = pymupdf.Pixmap(document, xref)
    if pixmap.n - pixmap.alpha >= 4:
        pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
    if (pixmap.width, pixmap.height) != SIZE:
        sys.exit(f"unexpected image size {pixmap.width} x {pixmap.height}")
    pixels = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width, pixmap.n)
    return pixels[..., :3].astype(int)


def _fit(ticks):
    values, pixels = np.array(ticks).T
    slope, intercept = np.polyfit(pixels, values, 1)
    return slope, intercept, float(np.abs(values - (slope * pixels + intercept)).max())


def _centre_line(points: np.ndarray, sign: int, bins: int = 400) -> np.ndarray:
    q, v = points[:, 0], points[:, 1]
    s = q / 130 + sign * (v - 3.2) / 1.2
    edges = np.linspace(s.min(), s.max(), bins + 1)
    idx = np.clip(np.digitize(s, edges) - 1, 0, bins - 1)
    means = [(q[idx == k].mean(), v[idx == k].mean()) for k in range(bins) if (idx == k).sum() >= 2]
    kept = [means[0]]
    for point in means[1:]:
        if point[0] > kept[-1][0]:
            kept.append(point)
    line = np.array(kept)
    line[:, 0] -= line[0, 0]  # the curve begins at the 0 tick
    return line


def build(path: Path) -> tuple[np.ndarray, np.ndarray]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        sys.exit(f"{path}: not the expected file (sha256 {digest})")
    rgb = _image(path)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    dark = (red < 100) & (green < 100) & (blue < 100)
    for _, col in Q_TICKS:
        if not dark[383:389, int(col) - 1 : int(col) + 2].any():
            sys.exit(f"no capacity tick at column {col}")
    for _, row in V_TICKS[1:-1]:
        if not dark[int(row) - 1 : int(row) + 2, 90:96].any():
            sys.exit(f"no voltage tick at row {row}")
    qs, qi, q_err = _fit(Q_TICKS)
    vs, vi, v_err = _fit(V_TICKS)
    print(f"axes: worst tick {q_err:.2f} mAh/g and {1000 * v_err:.1f} mV off the fit")

    ink = (blue - red > 80) & (blue - green > 60)
    x0, x1, y0, y1 = PLOT
    runs = {}
    for x in range(x0, x1):
        ys = np.flatnonzero(ink[y0:y1, x]) + y0
        if len(ys):
            runs[x] = np.split(ys, np.flatnonzero(np.diff(ys) > 2) + 1)
    capacity = lambda x: qs * x + qi  # noqa: E731
    singles = [x for x, rs in runs.items() if len(rs) == 1 and 40 < capacity(x) < 75]
    x_cross = float(np.median(singles))
    x_end = max(x for x, rs in runs.items() if len(rs) >= 2)
    charge_px, discharge_px = [], []
    for x, rs in runs.items():
        if len(rs) >= 2:
            upper, lower = rs[0], rs[-1]  # a smaller row is a higher voltage
            if x < x_cross:
                discharge_px += [(x, y) for y in upper]
                charge_px += [(x, y) for y in lower]
            else:
                charge_px += [(x, y) for y in upper]
                discharge_px += [(x, y) for y in lower]
        elif abs(x - x_cross) <= 4:
            charge_px += [(x, y) for y in rs[0]]
            discharge_px += [(x, y) for y in rs[0]]
        elif x > x_end:
            charge_px += [(x, y) for y in rs[0]]
    to_data = lambda px: np.array([(qs * x + qi, vs * y + vi) for x, y in px])  # noqa: E731
    return _centre_line(to_data(charge_px), +1), _centre_line(to_data(discharge_px), -1)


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
        f"wrote {OUTPUT.name}: charge {len(charge)} points to {charge[-1, 0]:.1f} mAh/g "
        f"({charge[0, 1]:.3f}-{charge[-1, 1]:.3f} V), discharge {len(discharge)} points to "
        f"{discharge[-1, 0]:.1f} mAh/g ({discharge[0, 1]:.3f}-{discharge[-1, 1]:.3f} V)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
