# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Writes ``LMFP.csv``: a half-cell curve (vs Li/Li+) for LiMn0.6Fe0.4PO4, digitized from
a published figure.

Source: C. McDaniel, A. Gargye, S. E. Trask, A. N. Jansen, D. P. Abraham,
"Lithium-Ion Batteries with Lithium Manganese Iron Phosphate Cathodes and Lithium
Titanate Anodes: Linking Electrode Dynamics to Cell Performance", Journal of The
Electrochemical Society 172, 120522 (2025), doi:10.1149/1945-7111/ae2892 (CC BY 4.0).
Fig. 3a, from the article's high-resolution figure file (``jesae2892f3_hr.jpg``,
5450 x 4734 px, greyscale).

The half cell (Argonne's CAMP facility): a commercial carbon-coated LiMn0.6Fe0.4PO4
(92 wt % active, 12.95 mg/cm2, the paper's Table I) in a 2032 coin cell against
lithium, 1.2 M LiPF6 in EC:EMC 3:7, at 30 C. Fig. 3a is its second cycle at C/10
between 2.5 V and 4.4 V (the text gives 152 and 146 mAh/g for the first).

How the curve is digitized:

* axes: the panel's tick marks (capacity every 25 mAh/g, voltage every 0.2 V), fitted
  by least squares; the script checks each one is where stated and prints the worst
  tick's residual (0.14 mAh/g, 2.8 mV).
* curves: the dark pixels inside the frame, without the frame, the tick marks and
  the text (the text's glyphs are separate small components; the two curves form one
  large one).
* branches: left of the crossing (about 61 mAh/g) the charge is the lower curve,
  right of it the upper. In 52-68 mAh/g the discharge's plateau is fitted with a
  quadratic where it is alone (35-52 and 68-80 mAh/g), and its line's half-width is
  the spread of those pixels about the fit. Pixels within it are the discharge; below
  it left of the crossing, and above it right of the crossing, the charge; the rest
  (the discharge line's own edges) are left out.
* centre lines: each branch's pixels are averaged in bins of a parameter that rises
  along it (s = q/150 +- (V - 2.5)/2), which handles plateaus and steps alike.
* the starts: the first 1-2 mAh/g of each branch run inside the left axis line. Each
  goes straight from its start voltage to its first traced point; the start voltages
  are read from where each curve darkens that line: the charge from 2.70 V (the
  darkened stretch ends among the 2.7 V tick's rows), the discharge from 4.25 V.
* the ends: the charge is cut at the 4.40 V cut-off (beyond it is the line's rounded
  end). Below 2.53 V the bottom frame's mask leaves only the discharge line's right
  edge, so the trace stops there and its last steep stretch is extended to 2.50 V.

Expect about +-0.5 mAh/g and +-5 mV, more where the branches cross (59-62 mAh/g).

usage: python -I LMFP_from_McDaniel2025.py <path to jesae2892f3_hr.jpg>
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

SOURCE_SHA256 = "4a073783066829413d1af3bd2fdac42e173e6fe834cead6e652f81832fba250f"
OUTPUT = Path(__file__).with_name("LMFP.csv")

# panel (a), in the file's pixels: the frame lines (first and last rows/columns) and the
# tick marks' centres with their values
FRAME = {"left": (509, 532), "right": (2447, 2463), "top": (82, 99), "bottom": (1910, 1925)}
Q_TICKS = [(25, 842.0), (50, 1165.0), (75, 1484.0), (100, 1807.0), (125, 2131.0)]
V_TICKS = [
    (4.3, 277.0), (4.1, 457.5), (3.9, 643.0), (3.7, 823.5), (3.5, 1005.5),
    (3.3, 1189.0), (3.1, 1375.0), (2.9, 1554.5), (2.7, 1738.0),
]
DARK = 110  # grey level below which a pixel is ink
TICK_REACH = 60  # how far the ticks reach into the plot (px); masked around each
MIN_COMPONENT = 20000  # px; the text's glyphs are far smaller
CHARGE_START_V, DISCHARGE_START_V = 2.70, 4.25  # read where each curve darkens the axis line
CUTOFF_V, FLOOR_V = 4.40, 2.50  # the test's limits
FRAME_CLIP_V = 2.53  # below this the bottom frame's mask clips the discharge's line


def _fit(ticks):
    values, pixels = np.array(ticks).T
    slope, intercept = np.polyfit(pixels, values, 1)
    return slope, intercept, float(np.abs(values - (slope * pixels + intercept)).max())


def _centre_line(q, v, sign, bins=900):
    s = q / 150 + sign * (v - 2.5) / 2.0
    edges = np.linspace(s.min(), s.max(), bins + 1)
    idx = np.clip(np.digitize(s, edges) - 1, 0, bins - 1)
    points = [(q[idx == k].mean(), v[idx == k].mean()) for k in range(bins) if (idx == k).sum() >= 3]
    kept = [points[0]]
    for point in points[1:]:
        if point[0] > kept[-1][0]:
            kept.append(point)
    return np.array(kept)


def build(path: Path) -> tuple[np.ndarray, np.ndarray]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        sys.exit(f"{path}: not the expected file (sha256 {digest})")
    Image.MAX_IMAGE_PIXELS = None
    dark = np.asarray(Image.open(path).convert("L")) < DARK
    x_lo, x_hi = FRAME["left"][1] + 3, FRAME["right"][0] - 3
    y_lo, y_hi = FRAME["top"][1] + 3, FRAME["bottom"][0] - 3
    # the frame and every tick must be where stated
    for side, (a, b) in FRAME.items():
        band = dark[y_lo:y_hi, a : b + 1] if side in ("left", "right") else dark[a : b + 1, x_lo:x_hi]
        if band.mean() < 0.5:
            sys.exit(f"no frame line at {side} {a}-{b}")
    for _, row in V_TICKS:
        if dark[int(row) - 3 : int(row) + 4, x_lo : x_lo + 20].mean() < 0.6:
            sys.exit(f"no voltage tick at row {row}")
    for _, col in Q_TICKS:
        if dark[y_hi - 25 : y_hi, int(col) - 3 : int(col) + 4].mean() < 0.6:
            sys.exit(f"no capacity tick at column {col}")
    qs, qi, q_err = _fit(Q_TICKS)
    vs, vi, v_err = _fit(V_TICKS)
    print(f"axes: worst tick {q_err:.2f} mAh/g and {1000 * v_err:.1f} mV off the fit")

    ink = np.zeros_like(dark)
    ink[y_lo:y_hi, x_lo:x_hi] = dark[y_lo:y_hi, x_lo:x_hi]
    for _, row in V_TICKS:
        ink[int(row) - 14 : int(row) + 15, x_lo : x_lo + TICK_REACH] = False
    for _, col in Q_TICKS:
        ink[y_hi - TICK_REACH : y_hi, int(col) - 14 : int(col) + 15] = False
    labels, count = ndimage.label(ink, structure=np.ones((3, 3)))
    sizes = ndimage.sum(ink, labels, index=np.arange(1, count + 1))
    curves = np.isin(labels, [k + 1 for k, size in enumerate(sizes) if size >= MIN_COMPONENT])
    rows, cols = np.nonzero(curves)
    q, v = qs * cols + qi, vs * rows + vi

    # Near the crossing the discharge's plateau is fitted (quadratic) where it is alone;
    # its line's half-width is the spread of those pixels about the fit.
    alone = (((q > 35) & (q < 52)) | ((q > 68) & (q < 80))) & (v > 3.95) & (v < 4.05)
    fit = np.polyfit(q[alone], v[alone], 2)
    half_width = float(np.percentile(np.abs(v[alone] - np.polyval(fit, q[alone])), 99)) + 0.001
    offset = v - np.polyval(fit, q)
    window = (q >= 52) & (q <= 68)
    crossing = _crossing(q, v)
    below, above = offset < -half_width, offset > half_width
    # in the window: on the fitted line, the discharge; off it, the charge's step below
    # the line left of the crossing and its knee above the line right of it; the rest
    # (the discharge line's own edge pixels) is left out
    in_charge = (below & (q < crossing + 0.5)) | (above & (q > crossing - 0.5))
    in_discharge = ~below & ~above
    is_charge = np.where(window, in_charge, np.where(q < 52, v < 3.80, v > 4.045))
    is_discharge = np.where(window, in_discharge, ~is_charge)
    charge = _centre_line(q[is_charge], v[is_charge], +1)
    discharge = _centre_line(q[is_discharge], v[is_discharge], -1)
    print(f"crossing at {crossing:.1f} mAh/g; discharge line half-width {1000 * half_width:.1f} mV")

    # the starts: the first ~1-2 mAh/g run inside the axis line; the curve goes straight
    # from the start voltage to the first traced point
    charge = np.vstack([[0.0, CHARGE_START_V], charge])
    discharge = np.vstack([[0.0, DISCHARGE_START_V], discharge])
    # the charge's end: cut at the cut-off (beyond it is the line's rounded end)
    end = int(np.argmax(charge[:, 1] >= CUTOFF_V))
    if end:
        q_end = np.interp(CUTOFF_V, charge[end - 1 : end + 1, 1], charge[end - 1 : end + 1, 0])
        charge = np.vstack([charge[:end], [q_end, CUTOFF_V]])
    # the discharge's end: below FRAME_CLIP_V the frame's mask leaves only the line's
    # right edge, so the trace stops there and its last steep stretch is extended to 2.50 V
    traced = discharge[discharge[:, 1] >= FRAME_CLIP_V]
    tail = traced[traced[:, 1] <= FRAME_CLIP_V + 0.15]
    slope, intercept = np.polyfit(tail[:, 1], tail[:, 0], 1)  # capacity against voltage
    discharge = np.vstack([traced, [max(slope * FLOOR_V + intercept, traced[-1, 0] + 1e-3), FLOOR_V]])
    return charge, discharge


def _crossing(q, v):
    """Where the branches meet: in 40-80 mAh/g, the column of pixels with the smallest
    spread in voltage."""
    best, where = np.inf, None
    for x in np.arange(40, 80, 0.25):
        sel = (q > x - 0.25) & (q < x + 0.25)
        if sel.sum() >= 5 and np.ptp(v[sel]) < best:
            best, where = np.ptp(v[sel]), x
    return where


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
