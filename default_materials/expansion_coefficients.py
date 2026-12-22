# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
How much each active material swells on charge, and where the number comes from.

``value`` is the engine's ``expansion_coefficient`` (steer-opencell-design 1.10.0): how
much bigger the material is charged than discharged, as a percentage of its as-made
volume, at the end of its longest curve. ``cathode_materials.py`` and
``anode_materials.py`` set it, and store the rest as its justification in the material's
metadata, which OpenCell's Material Database shows beside the value.

``basis`` says what kind of number it is:

- ``electrode``: the thickness change of a coated electrode, measured with a dilatometer
  or in a cell, over the share of the coating that is active material by volume
  (1 - porosity, times the active material's share of the solids).
- ``crystal``: the volume change of the crystal, times the share of the full conversion
  that the material's curve reaches. A coating can move less than this, or more.
- ``estimate``: worked out from other materials, or contested by its sources.
- ``definition``: a metal foil, which the discharge uses up.

Electrode measurements come first: the crystals of nickel-rich NMC shrink by about 5 % on
charge while their coatings hardly move. Swelling that stays after the first cycle is left
out: it is a property of the coating, not of the material.
"""

from __future__ import annotations

from typing import Any


def _paper(label: str, doi: str) -> dict[str, str]:
    return {"label": label, "url": f"https://doi.org/{doi}", "kind": "paper"}


SCHWEIDLER = _paper("Schweidler et al. (2018), graphite by XRD", "10.1021/acs.jpcc.8b01873")
MOYASSARI = _paper("Moyassari et al. (2023), electrode dilatometry", "10.1149/1945-7111/acd2fe")
SPINGLER = _paper("Spingler et al. (2021), electrode dilatometry", "10.1149/1945-7111/abf262")
SCHIELE = _paper("Schiele et al. (2018), silicon", "10.1021/acsomega.8b02541")
GARAYT = _paper("Garayt et al. (2024), sodium alloys", "10.1149/1945-7111/ad9bf0")
SULFUR_DENSITIES = _paper("Li et al. (2020), densities of S and Li2S", "10.1149/1945-7111/ab63c1")

_NFM = {
    "value": -1.2,
    "basis": "estimate",
    "note": (
        "Calculated from published diffraction data at 4.1 V (Wable et al. 2026); these "
        "curves end at 4.0 V. The literature disagrees on the sign: a related oxide, "
        "Na0.95Mn0.4Ni0.35Fe0.25O2, was about 2.0 % bigger at 4.0 V and 0.8 % smaller at 4.3 "
        "V (Wang et al. 2026). No thickness measurement was found."
    ),
    "links": [
        {
            "label": "Wable et al. (2026), diffraction data",
            "url": "https://doi.org/10.5281/zenodo.24537460",
            "kind": "data",
        },
        _paper("Wang et al. (2026), a related oxide", "10.1039/d6sc07465k"),
    ],
}
_HARD_CARBON = {
    "value": 5.0,
    "basis": "estimate",
    "note": (
        "Its layers move 5 % apart with sodium (Olsson et al. 2025). Coatings disagree "
        "(Escher et al. 2022): one grew by 6.1 % on its first charge and 3.4 % on its "
        "second, another by only 0.8 % on its first. If they are 60 % porous, 0.8 and 3.4 % "
        "of the coating are 2 and 10 % of the carbon. Another study saw no notable change of "
        "the layers (Eren et al. 2025)."
    ),
    "links": [
        _paper("Olsson et al. (2025), layer spacing", "10.1002/advs.202508635"),
        _paper("Escher et al. (2022), electrode dilatometry", "10.1002/admi.202100596"),
        _paper("Eren et al. (2025), no change of the layers", "10.1039/d4ee06029f"),
    ],
}

EXPANSION_COEFFICIENTS: dict[str, dict[str, Any]] = {
    # -- cathodes ---------------------------------------------------------- #
    "LFP": {
        "value": -6.0,
        "basis": "crystal",
        "note": (
            "The crystal shrinks by 6.5 % from LiFePO4 to FePO4 (Zhao and Ceder 2022), and "
            "this curve takes out 157 of its 170 mAh/g. No thickness measurement of a coating "
            "was found. As a check: the roll of one LFP 18650 grew by about 5 µm over a charge "
            "(CT, Spielbauer et al. 2023), and layers like the EVE C33's, wound to that size, "
            "grow by 8 µm with this value and by 18 with half of it."
        ),
        "links": [
            _paper("Zhao and Ceder (2022), LiFePO4", "10.1016/j.joule.2022.11.012"),
            _paper("Spielbauer et al. (2023), round cells by CT", "10.3390/batteries9010006"),
        ],
    },
    "LMFP": {
        "value": -7.4,
        "basis": "crystal",
        "note": (
            "The crystal of LiMn0.6Fe0.4PO4 shrinks by 8.0 % (Bezza et al. 2015) to 8.6 % "
            "(from Yamada et al. 2001) when emptied, and this curve takes out 152 of its "
            "171 mAh/g."
        ),
        "links": [
            _paper("Bezza et al. (2015), LiMnFePO4", "10.1021/jp513032r"),
            _paper("Yamada et al. (2001), LiMnFePO4", "10.1149/1.1401083"),
        ],
    },
    "NMC811": {
        "value": -2.0,
        "basis": "electrode",
        "note": (
            "The middle of three measurements at the end of charge. One coating was 0.2 % "
            "thicker at 4.3 V, after a peak of 1.3 % near 4.05 V (Spingler et al. 2021). Two "
            "others only got thinner: by 1.3 % at 4.25 V (from Renais et al. 2025) and by 2.6 "
            "% at 4.4 V (Ahaliabadeh et al. 2024). The crystal shrinks by 5.1 % (Kondrakov et "
            "al. 2017)."
        ),
        "links": [
            SPINGLER,
            _paper("Renais et al. (2025), in a pouch cell", "10.1038/s41467-025-62935-z"),
            _paper("Ahaliabadeh et al. (2024), dilatometry", "10.1002/cssc.202400272"),
            _paper("Kondrakov et al. (2017), NMC811 by XRD", "10.1021/acs.jpcc.6b12885"),
        ],
    },
    "NMC622": {
        "value": 1.9,
        "basis": "electrode",
        "note": (
            "Coatings are thicker at 4.3 V by 1.2 % (third cycle, Spingler et al. 2021) and by "
            "about 1.0 % (first cycle, Hamed et al. 2024), after peaks of 1.3 to 1.8 % on the "
            "way."
        ),
        "links": [SPINGLER, _paper("Hamed et al. (2024), dilatometry", "10.1016/j.jpowsour.2024.234549")],
    },
    "NMC532": {
        "value": 2.4,
        "basis": "estimate",
        "note": (
            "Between NMC622 and NMC111, whose coatings were measured. No thickness measurement "
            "was found; the crystal shrinks by about 2 % at 4.3 V (Weber et al. 2017)."
        ),
        "links": [SPINGLER, _paper("Weber et al. (2017), NMC532 by XRD", "10.1149/2.0441713jes")],
    },
    "NMC111": {
        "value": 2.9,
        "basis": "electrode",
        "note": (
            "A coating of 35 % porosity is 1.7 % thicker at 4.3 V (third cycle, Spingler et "
            "al. 2021)."
        ),
        "links": [SPINGLER],
    },
    "NCA": {
        "value": 1.1,
        "basis": "electrode",
        "note": (
            "A coating is 0.6 % thicker at 4.3 V (third cycle), after a peak of 1.5 % near "
            "4.05 V (Spingler et al. 2021). The crystal shrinks by 5.4 % (Li et al. 2018)."
        ),
        "links": [SPINGLER, _paper("Li et al. (2018), NCA by XRD", "10.1149/2.0491811jes")],
    },
    "LCO": {
        "value": 3.8,
        "basis": "electrode",
        "note": (
            "One coating was 2.1 to 2.7 % thicker at 4.6 V (BioLogic, a vendor note, read off "
            "its plot; a porosity of one third assumed). A commercial one was 1.8 % thicker "
            "when charged (Rieger et al. 2016), close to the 1.7 % this value gives at 4.2 V."
        ),
        "links": [
            _paper("Rieger et al. (2016), electrode dilatometry", "10.1149/2.0431608jes"),
            {
                "label": "BioLogic application note 46, to 4.6 V",
                "url": "https://www.biologic.net/documents/dilatometer-electrochemistry-battery-application-note-46/",
                "kind": "other",
            },
        ],
    },
    "LMO": {
        "value": -6.0,
        "basis": "crystal",
        "note": (
            "The crystal shrinks by 5.8 % between 3 and 4.5 V (Mahayoni et al. 2026, a "
            "preprint) to 7.3 % when fully emptied; this curve takes out 125 of its 148 mAh/g. "
            "No thickness measurement was found."
        ),
        "links": [
            {
                "label": "Mahayoni et al. (2026), LiMn2O4 by XRD (preprint)",
                "url": "https://arxiv.org/abs/2610.13189",
                "kind": "paper",
            },
            _paper("Sanglay et al. (2022), full range", "10.3390/molecules27228047"),
        ],
    },
    "LNMO": {
        "value": -3.5,
        "basis": "electrode",
        "note": (
            "Coatings of 40 and 55 % porosity are 1.5 % thinner at 4.9 V (Moyassari et al. "
            "2023). The crystal shrinks by 6.3 %."
        ),
        "links": [MOYASSARI, _paper("Drozhzhin et al. (2021), LNMO by XRD", "10.3390/nano11061368")],
    },
    "Li₂S": {
        "value": -44.0,
        "basis": "crystal",
        "note": (
            "From the densities of Li2S (1.66 g/cm3) and sulfur (2.07 g/cm3). For solid-state "
            "cells: in liquid electrolyte sulfur dissolves, so a coating collapses by 16 to 31 "
            "% on its first discharge and changes little after that (Lemarié et al. 2020)."
        ),
        "links": [
            SULFUR_DENSITIES,
            _paper("Lemarié et al. (2020), in liquid electrolyte", "10.1016/j.jpowsour.2020.228374"),
        ],
    },
    "Sulfur": {
        "value": -79.0,
        "basis": "crystal",
        "note": (
            "From the densities of sulfur (2.07 g/cm3) and Li2S (1.66 g/cm3): the discharge "
            "makes it 79 % bigger. For solid-state cells: in liquid electrolyte sulfur "
            "dissolves, so a coating collapses by 16 to 31 % on its first discharge and "
            "changes little after that (Lemarié et al. 2020)."
        ),
        "links": [
            SULFUR_DENSITIES,
            _paper("Lemarié et al. (2020), in liquid electrolyte", "10.1016/j.jpowsour.2020.228374"),
        ],
    },
    "NFM111 (Vendor A)": _NFM,
    "NFM111 (Vendor B)": _NFM,
    "NFM111 (Vendor C)": _NFM,
    "NaNiMn P2-O3 Composite": {
        "value": -1.1,
        "basis": "estimate",
        "note": (
            "Calculated for a similar P2/O3 oxide, Na0.90Mn0.60Ni0.30Cu0.10O2, at 4.2 V "
            "(Saxena et al. 2024). Above that a P2 oxide can shrink by far more (about 23 %, "
            "Pamidi et al. 2024), which this leaves out."
        ),
        "links": [
            _paper("Saxena et al. (2024), P2/O3 by XRD", "10.1016/j.cej.2024.149921"),
            _paper("Pamidi et al. (2024), above 4.2 V", "10.1021/acsami.3c15348"),
        ],
    },
    "NFPP": {
        "value": -4.0,
        "basis": "crystal",
        "note": (
            "The crystal shrinks by just under 4 % (Kim et al. 2013) to 4.2 % (Wang et al. "
            "2026). No thickness measurement was found."
        ),
        "links": [
            _paper("Kim et al. (2013), Na4Fe3(PO4)2P2O7", "10.1021/cm4013816"),
            _paper("Wang et al. (2026), Na4Fe3(PO4)2P2O7", "10.1007/s40820-026-02073-3"),
        ],
    },
    "NVP": {
        "value": -7.9,
        "basis": "crystal",
        "note": (
            "The crystal shrinks by 8.8 % when two sodium leave it, and this curve takes out "
            "106 of the 118 mAh/g. No thickness measurement was found."
        ),
        "links": [_paper("Shen et al. (2023), Na3V2(PO4)3", "10.1002/advs.202301490")],
    },
    "NVPF": {
        "value": -2.1,
        "basis": "crystal",
        "note": (
            "The crystal shrinks by 2.5 % when two sodium leave it, and this curve takes out "
            "108 of the 128 mAh/g. No thickness measurement was found."
        ),
        "links": [_paper("Yan et al. (2019), Na3V2(PO4)2F3", "10.1038/s41467-019-08359-y")],
    },
    "Prussian White": {
        "value": 15.0,
        "basis": "electrode",
        "note": (
            "Coatings grow by 4.3 µm for each mAh/cm² (EL-CELL, a vendor note on four coatings "
            "of a manganese-containing Prussian white), which is 15 % of this material. The "
            "dry crystal grows by 16 to 18 % (Sada et al. 2025); with water in it, far less."
        ),
        "links": [
            {
                "label": "EL-CELL application note, Prussian white electrodes",
                "url": "https://www.el-cell.com/dilation_of_prussian_white_sodium-ion_battery_electrodes/",
                "kind": "other",
            },
            _paper("Sada et al. (2025), crystal", "10.1039/d5ta02248g"),
        ],
    },
    # -- anodes ------------------------------------------------------------ #
    "Synthetic Graphite": {
        "value": 13.0,
        "basis": "electrode",
        "note": (
            "13.2 % from C6 to LiC6 (Schweidler et al. 2018), of which this curve reaches 96 %. "
            "Coatings of 30 to 65 % porosity grow by the same amount per mAh once formed "
            "(Moyassari et al. 2023); the extra growth of the first charge stays, and is not "
            "included."
        ),
        "links": [SCHWEIDLER, MOYASSARI],
    },
    "Graphite (Vianode)": {
        "value": 12.0,
        "basis": "electrode",
        "note": (
            "13.2 % from C6 to LiC6 (Schweidler et al. 2018), of which this curve reaches 91 %. "
            "Formed coatings grow by the same amount per mAh (Moyassari et al. 2023)."
        ),
        "links": [SCHWEIDLER, MOYASSARI],
    },
    "Si (Vendor A)": {
        "value": 270.0,
        "basis": "crystal",
        "note": (
            "280 % from Si to Li15Si4 (Schiele et al. 2018), of which this curve reaches 95 %. "
            "A coating with much silicon and little pressure on it opens new pores as well."
        ),
        "links": [SCHIELE],
    },
    "SiGr (Vendor A)": {
        "value": 24.0,
        "basis": "estimate",
        "note": (
            "A mixture of graphite (13.2 %) and the 4 % of silicon (280 %) that its capacity "
            "implies. Once formed, coatings with 3 % of silicon grow by what this rule gives "
            "for each mAh, and with 7 % by 1.3 times as much (Moyassari et al. 2023)."
        ),
        "links": [MOYASSARI, SCHIELE],
    },
    "SiGr 500 (IntelLiGent)": {
        "value": 24.0,
        "basis": "estimate",
        "note": (
            "A mixture of graphite (13.2 %) and the 4 % of silicon (280 %) that its "
            "theoretical capacity implies. Once formed, coatings with 3 % of silicon grow by "
            "what this rule gives for each mAh, and with 7 % by 1.3 times as much (Moyassari "
            "et al. 2023)."
        ),
        "links": [MOYASSARI, SCHIELE],
    },
    "SiGr 940 (IntelLiGent)": {
        "value": 63.0,
        "basis": "estimate",
        "note": (
            "A mixture of graphite (13.2 %) and the 24 % of silicon (280 %) that its "
            "theoretical capacity implies, of which this curve reaches 82 %. Once formed, and "
            "with almost no pressure on it, a coating with 15 % of silicon grew twice as much "
            "for each mAh as this rule gives (Moyassari et al. 2023)."
        ),
        "links": [MOYASSARI, SCHIELE],
    },
    "TNO": {
        "value": 8.0,
        "basis": "crystal",
        "note": (
            "The crystal grows by 7.2 % with 3.6 lithium (Griffith et al. 2021), and this curve "
            "puts in 4.0. Another study measured 4.7 % at 1.0 V. No thickness measurement was "
            "found."
        ),
        "links": [
            _paper("Griffith et al. (2021), TiNb2O7", "10.1021/acs.chemmater.0c02955"),
            _paper("Xu et al. (2023), TiNb2O7", "10.1007/s12274-023-6201-1"),
        ],
    },
    "Nb₁₈W₁₆O₉₃": {
        "value": 5.5,
        "basis": "crystal",
        "note": (
            "The crystal grows by 2.8 % up to 149 mAh/g and by about 4.8 % near 200 (read off "
            "the source's plot). In line with that, 5.5 % at the 218 mAh/g this curve gives "
            "back. No thickness measurement was found."
        ),
        "links": [_paper("Griffith et al. (2018), Nb18W16O93", "10.1038/s41586-018-0347-0")],
    },
    "Hard Carbon (Vendor A)": _HARD_CARBON,
    "Hard Carbon (Vendor B)": _HARD_CARBON,
    "Hard Carbon (Vendor D)": _HARD_CARBON,
    "Hard Carbon (Vendor E)": _HARD_CARBON,
    "Lead": {
        "value": 375.0,
        "basis": "crystal",
        "note": (
            "387 % from Pb to Na15Pb4 (Garayt et al. 2024), of which this curve reaches 97 %. "
            "No thickness measurement was found."
        ),
        "links": [GARAYT],
    },
    "Tin": {
        "value": 400.0,
        "basis": "crystal",
        "note": (
            "424 % from Sn to Na15Sn4 (Garayt et al. 2024), of which this curve reaches 94 %. A "
            "coating with 58 % of tin and much carbon grew by only 14 % (Palaniselvam et al. "
            "2019)."
        ),
        "links": [GARAYT, _paper("Palaniselvam et al. (2019), tin and carbon", "10.1002/adfm.201900790")],
    },
    "Lithium": {
        "value": 100.0,
        "basis": "definition",
        "note": "A foil is all metal when charged, and none of it is left once discharged.",
        "links": [],
    },
    "Sodium": {
        "value": 100.0,
        "basis": "definition",
        "note": "A foil is all metal when charged, and none of it is left once discharged.",
        "links": [],
    },
}


def with_expansion(metadata: dict[str, Any] | None, name: str) -> dict[str, Any]:
    """A material's metadata with the reason for its expansion coefficient added."""
    entry = {key: EXPANSION_COEFFICIENTS[name][key] for key in ("basis", "note", "links")}
    return {**(metadata or {}), "justifications": {"expansion_coefficient": entry}}
