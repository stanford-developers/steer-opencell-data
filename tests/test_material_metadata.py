# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Material metadata: the rules, the packaged column and the upload's map.

Read-only sqlite3 alone, except the last tests, which load the stored NCA, the
Molicel P45B and the cited reference materials (0.1.17) with the engine and are skipped
where it is not installed. The first coulombic efficiencies (0.1.18) need engine 1.9.0 and
the expansion coefficients (0.1.19) 1.10.0: on an older engine their tests fail rather than
skip (CI installs 1.10.0).
"""

from __future__ import annotations

import ast
import importlib.resources
import importlib.util
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from steer_opencell_data import material_metadata as mm
from steer_opencell_data.cli import migrate_record as mr
from steer_opencell_data.material_metadata import (
    MetadataError,
    material_metadata_json,
    parse_material_metadata_column,
    validate_material_metadata,
)
from steer_opencell_data.teardown_metadata import validate_metadata

DATABASE = Path(str(importlib.resources.files("steer_opencell_data") / "database.db"))
REPO = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location(
    "expansion_coefficients", REPO / "default_materials" / "expansion_coefficients.py"
)
expansion = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(expansion)

FULL = {
    "description": "  A half-cell curve.  ",
    "manufacturer": "Vendor",
    "year": 2026,
    "source_type": "literature",
    "citation": "Someone (2026), J. Electrochem. Soc. 173 190507.",
    "notes": "",
    "links": [
        {"label": "Paper", "url": "https://example.org/paper", "kind": "paper"},
        {"label": "Data", "url": "https://example.org/data", "kind": "data"},
        {"label": "Elsewhere", "url": "http://example.org/x"},
    ],
}


def test_full_metadata_is_cleaned():
    cleaned = validate_material_metadata(FULL)
    assert cleaned["description"] == "A half-cell curve."
    assert "notes" not in cleaned  # "" means not given
    assert cleaned["links"][2]["kind"] == "other"  # the default kind


@pytest.mark.parametrize(
    "metadata, message",
    [
        ({"model": "P45B"}, "unknown"),  # a teardown field
        ({"performed_by": "Lab"}, "unknown"),
        ({"source_type": "in_house_teardown"}, "source_type"),  # teardowns only
        ({"links": [{"label": "x", "url": "https://a.b", "kind": "glimpse"}]}, "kind"),
        ({"links": [{"label": "x" * 121, "url": "https://a.b"}]}, "label"),
        ({"links": [{"label": "x", "url": "https://a.b/" + "x" * 2000}]}, "url"),
        ({"links": [{"label": "x", "url": "ftp://a.b"}]}, "http"),
        ({"links": [{"label": "x", "url": "https://a.b"}] * 11}, "at most"),
        ({"year": True}, "whole number"),
        ({"year": 1899}, "between"),
        ({"year": 2101}, "between"),
        ({"manufacturer": "x" * 121}, "longer"),
        ({"citation": "x" * 1001}, "longer"),
        ({"description": "x" * 2001}, "longer"),
        ({"notes": "x" * 2001}, "longer"),
        ("not a dict", "dict"),
        # unhashable values are refused, not a crash
        ({"source_type": ["literature"]}, "source_type"),
        ({"links": [{"label": "x", "url": "https://a.b", "kind": ["paper"]}]}, "kind"),
    ],
)
def test_bad_metadata_is_refused(metadata, message):
    with pytest.raises(MetadataError, match=message):
        validate_material_metadata(metadata)


def test_labels_of_up_to_120_characters_are_allowed():
    link = {"label": "x" * 120, "url": "https://a.b/" + "x" * 1988}
    assert (
        validate_material_metadata({"links": [link]})["links"][0]["label"] == "x" * 120
    )
    # the teardown rules are unchanged: 80-character labels
    with pytest.raises(MetadataError, match="label"):
        validate_metadata({"links": [link]})


def test_an_empty_string_means_not_given_for_every_field():
    # as the data API's material rules have it (empty_means_unset)
    blank = {"source_type": "", "year": "", "links": "", "description": ""}
    assert validate_material_metadata(blank) == {}
    # the teardown rules still refuse them
    with pytest.raises(MetadataError, match="source_type"):
        validate_metadata({"source_type": ""})


def test_the_rules_match_the_data_api():
    # steer-data-infrastructure lambda/functions/utils/teardowns.py, MATERIAL_METADATA:
    # change both together.
    assert mm.MATERIAL_TEXT_LIMITS == {
        "description": 2000,
        "manufacturer": 120,
        "citation": 1000,
        "notes": 2000,
    }
    assert mm.MATERIAL_SOURCE_TYPES == {
        "literature",
        "in_house_measurement",
        "vendor_datasheet",
        "partner",
        "other",
    }
    assert mm.MATERIAL_LINK_KINDS == {"paper", "datasheet", "data", "other"}
    assert (mm.MATERIAL_LINK_LABEL_MAX, mm.MATERIAL_LINK_URL_MAX) == (120, 2000)


def test_json_is_canonical_and_empty_is_null():
    text = material_metadata_json(FULL)
    assert text == json.dumps(
        validate_material_metadata(FULL), sort_keys=True, ensure_ascii=False
    )
    assert parse_material_metadata_column(text) == validate_material_metadata(FULL)
    for empty in (None, {}, {"notes": "", "links": []}):
        assert material_metadata_json(empty) is None
    assert parse_material_metadata_column(None) is None
    assert parse_material_metadata_column("{}") is None


# ---------------------------------------------------------------------------
# The packaged database
# ---------------------------------------------------------------------------


def _rows(table: str) -> dict[str, str | None]:
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        return dict(con.execute(f"SELECT name, metadata FROM {table}").fetchall())


@pytest.mark.parametrize("table", ["cathode_materials", "anode_materials"])
def test_packaged_material_metadata_is_valid(table):
    rows = _rows(table)
    for name, value in rows.items():
        if value is not None:
            assert parse_material_metadata_column(value), name


def _script_metadata(script: str) -> dict[str, dict]:
    """``MATERIAL_METADATA['<name>'] = {...}`` literals of a build script."""
    tree = ast.parse((REPO / "default_materials" / script).read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if (
            isinstance(target, ast.Subscript)
            and isinstance(target.value, ast.Name)
            and target.value.id == "MATERIAL_METADATA"
        ):
            found[ast.literal_eval(target.slice)] = ast.literal_eval(node.value)
    return found


@pytest.mark.parametrize(
    "table, script",
    [("cathode_materials", "cathode_materials.py"), ("anode_materials", "anode_materials.py")],
)
def test_stored_metadata_matches_the_build_script(table, script):
    # editing MATERIAL_METADATA or expansion_coefficients.py without rebuilding fails here
    stored = _rows(table)
    found = _script_metadata(script)
    assert set(found) <= set(stored), "metadata for a missing material"
    assert stored == {
        n: material_metadata_json(expansion.with_expansion(found.get(n), n)) for n in stored
    }


def test_nca_cites_its_source():
    metadata = parse_material_metadata_column(_rows("cathode_materials")["NCA"])
    assert metadata["source_type"] == "literature"
    assert "10.5281/zenodo.60232" in metadata["citation"]
    assert "10.3390/batteries2030028" in metadata["citation"]
    urls = {link["url"] for link in metadata["links"]}
    assert "https://doi.org/10.5281/zenodo.60232" in urls


# The cited reference materials of 0.1.17: each names its source's DOI and links to it
CITED = [
    ("cathode_materials", "LNMO", "10.1038/s41597-026-08762-3"),
    ("cathode_materials", "NMC111", "10.5281/zenodo.20086298"),
    ("cathode_materials", "NMC532", "10.5281/zenodo.20086298"),
    ("cathode_materials", "LCO", "10.1038/s41467-018-07296-6"),
    ("cathode_materials", "LMFP", "10.1149/1945-7111/ae2892"),
    ("cathode_materials", "LMO", "10.1038/s41467-019-12626-3"),
    ("anode_materials", "Graphite (Vianode)", "10.1038/s41597-026-08762-3"),
    ("anode_materials", "SiGr 500 (IntelLiGent)", "10.5281/zenodo.20086298"),
    ("anode_materials", "SiGr 940 (IntelLiGent)", "10.5281/zenodo.20086298"),
    ("anode_materials", "TNO", "10.1039/d4ta08141b"),
    ("anode_materials", "Nb₁₈W₁₆O₉₃", "10.1038/s41586-018-0347-0"),
]


@pytest.mark.parametrize("table, name, doi", CITED)
def test_cited_materials_name_their_sources(table, name, doi):
    metadata = parse_material_metadata_column(_rows(table)[name])
    assert metadata["source_type"] == "literature"
    assert doi in metadata["citation"]
    assert f"https://doi.org/{doi}" in {link["url"] for link in metadata["links"]}
    assert "Built by local_data/active_materials/" in metadata["notes"]


def test_the_anodes_without_a_source_say_only_how_they_expand():
    # the anode table gained its metadata column in 0.1.17; its older rows have no source
    # for their curves, and since 0.1.19 only that of their expansion coefficient
    cited = {name for table, name, _ in CITED if table == "anode_materials"}
    described = {
        name
        for name, value in _rows("anode_materials").items()
        if set(parse_material_metadata_column(value)) - {"justifications"}
    }
    assert described == cited | {"Lithium", "Sodium"}


# ---------------------------------------------------------------------------
# The upload: a map on the item, refused when invalid
# ---------------------------------------------------------------------------

ROW = {
    "name": "NCA",
    "date": "2026-12-18",
    "version": "0.1.49",
    "reference": "Li/Li+",
    "object": "x",
}


def test_metadata_is_uploaded_as_a_map():
    item = mr.build_dynamodb_item(
        {**ROW, "metadata": material_metadata_json(FULL)}, "cathode_materials", "k"
    )
    assert item["metadata"] == mr.to_dynamo(validate_material_metadata(FULL))
    assert isinstance(item["metadata"], dict)


@pytest.mark.parametrize("value", [None, "{}"])
def test_no_metadata_writes_no_attribute(value):
    item = mr.build_dynamodb_item({**ROW, "metadata": value}, "cathode_materials", "k")
    assert "metadata" not in item
    assert mr.row_problems({**ROW, "metadata": value}, "cathode_materials") == []


def test_teardown_metadata_is_not_checked_by_the_material_rules():
    teardown_only = json.dumps(
        {
            "model": "P45B",
            "source_type": "in_house_teardown",
            "links": [{"label": "x", "url": "https://a.b", "kind": "glimpse"}],
        }
    )
    row = {"name": "Cell A", "object": "x", "metadata": teardown_only, "slug": "cell-a"}
    assert mr.row_problems(row, "teardowns") == []


@pytest.mark.parametrize("value", [5, json.dumps(["not", "a", "dict"])])
def test_a_malformed_column_is_a_problem_not_a_crash(value):
    problems = mr.row_problems({**ROW, "metadata": value}, "cathode_materials")
    assert problems and "metadata" in problems[0]


def test_invalid_metadata_is_refused_before_anything_is_written():
    bad = json.dumps({"model": "P45B"})
    problems = mr.row_problems({**ROW, "metadata": bad}, "cathode_materials")
    assert problems and "metadata" in problems[0]
    with pytest.raises(ValueError, match="metadata"):
        mr.migrate_single_record(
            {**ROW, "metadata": bad}, "cathode_materials", writer=None
        )


def test_update_columns_sets_the_map():
    class Writer:
        def __init__(self):
            self.updates = []

        def update_attrs(
            self, table_name, name, set_attrs, remove_attrs=(), expect=None
        ):
            self.updates.append((table_name, name, set_attrs))

    writer = Writer()
    row = {**ROW, "metadata": material_metadata_json(FULL)}
    mr.migrate_single_record(
        row, "cathode_materials", writer, quiet=True, update_columns=("metadata",)
    )
    assert writer.updates == [
        (
            "cathode_materials",
            "NCA",
            {"metadata": mr.to_dynamo(validate_material_metadata(FULL))},
        )
    ]


class _RecordingWriter:
    def __init__(self):
        self.updates = []

    def update_attrs(self, table_name, name, set_attrs, remove_attrs=(), expect=None):
        self.updates.append((table_name, name, set_attrs, tuple(remove_attrs)))


@pytest.mark.parametrize("value", [None, "{}"])
def test_update_columns_clears_metadata_the_repo_no_longer_has(value):
    writer = _RecordingWriter()
    summary = mr.migrate_single_record(
        {**ROW, "metadata": value},
        "cathode_materials",
        writer,
        quiet=True,
        update_columns=("metadata",),
    )
    assert writer.updates == [("cathode_materials", "NCA", {}, ("metadata",))]
    assert summary == "metadata cleared"


def test_update_columns_checks_every_row_before_writing():
    writer = _RecordingWriter()
    batch = {
        "cathode_materials": [
            {**ROW, "name": "A", "metadata": material_metadata_json(FULL)},
            {**ROW, "name": "B", "metadata": json.dumps({"model": "x"})},
        ]
    }
    with pytest.raises(ValueError, match="nothing was uploaded.*B: metadata"):
        mr.migrate_batch(batch, writer, update_columns=("metadata",))
    assert writer.updates == []
    assert mr.update_problems(batch, ("electrolyte_system",)) == []


def test_every_packaged_material_column_is_uploaded():
    with closing(sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)) as con:
        for table in mr.MATERIAL_TABLES:
            columns = {row[1] for row in con.execute(f"PRAGMA table_info({table})")}
            if columns:
                assert columns <= mr.uploaded_columns(table), table


# ---------------------------------------------------------------------------
# With the engine: the stored NCA and the Molicel P45B built from it
# ---------------------------------------------------------------------------


def test_the_stored_nca_is_the_documented_curve():
    ocd = pytest.importorskip("steer_opencell_design")
    nca = ocd.CathodeMaterial.from_database("NCA")
    assert nca.reference == "Li/Li+"
    assert nca.density == pytest.approx(4.74)
    assert nca.voltage_cutoff == pytest.approx(4.35, abs=0.001)
    # Dubarry's C/40 discharge, with the typical 87 % first coulombic efficiency (0.1.18)
    assert nca.irreversible_specific_capacity == pytest.approx(229.06, abs=0.01)
    assert nca.reversible_specific_capacity == pytest.approx(199.28, abs=0.01)
    # under it, Dubarry's C/40 charge and discharge of the NCR18650B's NCA
    # (NCA_from_Dubarry.py)
    nca.first_coulombic_efficiency = None
    assert nca.irreversible_specific_capacity == pytest.approx(200.56, abs=0.01)
    assert nca.reversible_specific_capacity == pytest.approx(199.28, abs=0.01)


def test_the_molicel_p45b_gives_its_rated_capacity_with_nca():
    ocd = pytest.importorskip("steer_opencell_design")
    cell = ocd.CylindricalCell.from_database(
        name="Molicel P45B", table_name="teardowns"
    )
    assert cell.reversible_capacity == pytest.approx(4.50, abs=0.005)
    materials = cell._reference_electrode_assembly._layup._cathode._formulation._active_materials
    assert {m.name for m in materials} == {"NCA"}
    # without the NCA's first coulombic efficiency (0.1.18): with it, the paper's anode
    # cannot hold the first charge of a 4.5 Ah discharge (Molicel_P45B.py)
    assert all(getattr(m, "_first_coulombic_efficiency", None) is None for m in materials)


def test_the_molicel_p45b_tabs_meet_its_connectors():
    """In the side view the folded tabs reach the terminal connectors (5 um apart)."""
    ocd = pytest.importorskip("steer_opencell_design")
    cell = ocd.CylindricalCell.from_database(
        name="Molicel P45B", table_name="teardowns"
    )
    encapsulation = cell._encapsulation
    cathode_connector = encapsulation._cathode_terminal_connector._coordinates[
        :, 1
    ].min()
    anode_connector = encapsulation._anode_terminal_connector._coordinates[:, 1].max()
    tabs = {}
    for trace in cell.plot_top_down_view().data:
        if trace.name in ("Cathode Tab", "Anode Tab"):
            ys = [y for y in trace.y if y is not None]
            tabs[trace.name] = (min(ys), max(ys))
    assert 0 <= cathode_connector * 1000 - tabs["Cathode Tab"][1] < 0.01
    assert 0 <= tabs["Anode Tab"][0] - anode_connector * 1000 < 0.01


def test_nca_reports_no_more_discharge_than_charge_below_its_cutoff():
    """Records how the engine aligns a curve below its measured cutoff (README, Material
    metadata).

    It shifts the discharge branch to meet the charge branch at the cutoff voltage. For a
    curve with hysteresis and almost no first-cycle loss, like this NCA's, that gave back
    more than the charge put in until engine 1.8.1 (227.1 against 221.5 mAh/g in the
    P45B). Since then such a discharge ends where the charge began: the two are equal. If
    the engine aligns differently again, update the README's paragraph and the P45B's
    numbers with this test. The stored NCA carries a first coulombic efficiency (0.1.18),
    which the engine applies after the alignment, so the test clears it.
    """
    ocd = pytest.importorskip("steer_opencell_design")
    nca = ocd.CathodeMaterial.from_database("NCA")
    nca.first_coulombic_efficiency = None  # the measured curve
    assert nca.reversible_specific_capacity < nca.irreversible_specific_capacity
    nca.voltage_cutoff = 4.25
    assert nca.reversible_specific_capacity == pytest.approx(
        nca.irreversible_specific_capacity
    )


def test_the_molicel_p45b_discharge_ends_at_its_anode():
    """The anode's first-cycle loss ends the P45B's discharge, while its NCA still sits
    above 3.4 V: why the effect above barely moves the cell's capacity."""
    np = pytest.importorskip("numpy")
    ocd = pytest.importorskip("steer_opencell_design")
    cell = ocd.CylindricalCell.from_database(
        name="Molicel P45B", table_name="teardowns"
    )
    end = cell._capacity_loss  # the discharge's end (As, the cell's capacity axis)
    cathode = cell._cathode_capacity_curve
    discharge = cathode[cathode[:, 2] == -1]
    order = np.argsort(discharge[:, 0])
    cathode_volts = np.interp(end, discharge[order, 0], discharge[order, 1])
    assert cathode_volts > 3.4


# The stored curves of the cited materials (0.1.17): what each builder script documents.
# (engine class, name, CSV, irreversible and reversible mAh/g at the stored cut-off,
# density g/cm3, cost $/kg). Since 0.1.18 a material with a first coulombic efficiency
# (FIRST_COULOMBIC_EFFICIENCIES below) charges its reversible capacity divided by it.
CITED_CURVES = [
    ("CathodeMaterial", "LNMO", "cathode/LNMO.csv", 148.97, 136.31, 4.2, 9.40),
    ("CathodeMaterial", "NMC111", "cathode/NMC111.csv", 191.70, 176.65, 4.75, 17.60),
    ("CathodeMaterial", "NMC532", "cathode/NMC532.csv", 191.59, 177.15, 4.75, 17.60),
    ("CathodeMaterial", "LCO", "cathode/LCO.csv", 225.39, 208.13, 5.05, 35.00),
    ("CathodeMaterial", "LMFP", "cathode/LMFP.csv", 152.40, 146.38, 3.5, 6.70),
    ("CathodeMaterial", "LMO", "cathode/LMO.csv", 125.04, 122.25, 4.28, 7.00),
    ("AnodeMaterial", "Graphite (Vianode)", "anode/Graphite (Vianode).csv", 367.57, 340.01, 2.25, 6.70),
    ("AnodeMaterial", "SiGr 500 (IntelLiGent)", "anode/SiGr 500 (IntelLiGent).csv", 581.89, 504.34, 2.25, 15.00),
    ("AnodeMaterial", "SiGr 940 (IntelLiGent)", "anode/SiGr 940 (IntelLiGent).csv", 1134.06, 942.73, 2.25, 15.00),
    ("AnodeMaterial", "TNO", "anode/TNO.csv", 307.31, 274.95, 4.34, 35.00),
    ("AnodeMaterial", "Nb₁₈W₁₆O₉₃", "anode/Nb18W16O93.csv", 226.12, 217.75, 5.7, 45.00),
]

# The materials whose curves were measured after formation carry a cited first coulombic
# efficiency (0.1.18; the <MATERIAL>_FIRST_COULOMBIC_EFFICIENCY constants of the build
# scripts): (engine class, name, first coulombic efficiency %, the measured curve's
# irreversible mAh/g at the stored cut-off)
FIRST_COULOMBIC_EFFICIENCIES = [
    ("CathodeMaterial", "NCA", 87.0, 200.56),
    ("CathodeMaterial", "LCO", 92.34, 212.64),
    ("CathodeMaterial", "LMFP", 96.05, 148.27),
    ("CathodeMaterial", "LNMO", 91.5, 138.82),
    ("AnodeMaterial", "Graphite (Vianode)", 92.5, 345.09),
    ("AnodeMaterial", "Nb₁₈W₁₆O₉₃", 96.3, 219.21),
]
FIRST_COULOMBIC_EFFICIENCY = {name: fce for _, name, fce, _ in FIRST_COULOMBIC_EFFICIENCIES}


@pytest.mark.parametrize("kind, name, csv, irreversible, reversible, density, cost", CITED_CURVES)
def test_the_cited_materials_store_their_documented_curves(
    kind, name, csv, irreversible, reversible, density, cost
):
    ocd = pytest.importorskip("steer_opencell_design")
    material = getattr(ocd, kind).from_database(name)
    assert material.reference == "Li/Li+"
    assert material.density == pytest.approx(density)
    assert material.specific_cost == pytest.approx(cost)
    assert material.irreversible_specific_capacity == pytest.approx(irreversible, abs=0.01)
    assert material.reversible_specific_capacity == pytest.approx(reversible, abs=0.01)


def _read_half_cell(path: Path):
    """As the build scripts read a CSV: CC_DChg rows are the discharge."""
    pd = pytest.importorskip("pandas")
    return (
        pd.read_csv(path, names=["specific_capacity", "voltage", "direction", "id"], skiprows=1)
        .drop(columns=["id"])
        .assign(direction=lambda x: x["direction"].map(lambda y: "discharge" if y == "CC_DChg" else "charge"))
    )


@pytest.mark.parametrize("kind, name, csv, irreversible, reversible, density, cost", CITED_CURVES)
def test_the_cited_materials_are_their_csvs(kind, name, csv, irreversible, reversible, density, cost):
    # a stored row rebuilt from its committed CSV gives the same curve: a CSV re-written by
    # its builder script without rebuilding the table fails here
    np = pytest.importorskip("numpy")
    ocd = pytest.importorskip("steer_opencell_design")
    cls = getattr(ocd, kind)
    stored = cls.from_database(name)
    fresh = cls(
        name=name,
        reference="Li/Li+",
        specific_cost=cost,
        density=density,
        specific_capacity_curves=_read_half_cell(REPO / "local_data" / "active_materials" / csv),
        color=stored.color,
        extrapolation_window=stored.extrapolation_window,
    )
    fresh.voltage_cutoff = stored.voltage_cutoff
    if name in FIRST_COULOMBIC_EFFICIENCY:
        fresh.first_coulombic_efficiency = FIRST_COULOMBIC_EFFICIENCY[name]
    a, b = fresh.specific_capacity_curve, stored.specific_capacity_curve
    assert list(a["Direction"]) == list(b["Direction"])
    np.testing.assert_allclose(
        a.drop(columns="Direction").to_numpy(float), b.drop(columns="Direction").to_numpy(float)
    )


@pytest.mark.parametrize("kind, name, fce, measured", FIRST_COULOMBIC_EFFICIENCIES)
def test_curves_measured_after_formation_carry_their_first_coulombic_efficiency(
    kind, name, fce, measured
):
    ocd = pytest.importorskip("steer_opencell_design")
    material = getattr(ocd, kind).from_database(name)
    table = "cathode_materials" if kind == "CathodeMaterial" else "anode_materials"
    # stored with the material, and reproduced at its stored cut-off
    assert material._first_coulombic_efficiency == pytest.approx(fce / 100)
    assert material.first_coulombic_efficiency == pytest.approx(fce)
    reversible = material.reversible_specific_capacity
    assert material.irreversible_specific_capacity == pytest.approx(reversible / fce * 100)
    # the metadata gives the value
    metadata = parse_material_metadata_column(_rows(table)[name])
    assert f"{fce} %" in metadata["description"]
    assert f"{fce} %" in metadata["notes"]
    # under it, the measured curve: the same discharge after a shorter first charge
    material.first_coulombic_efficiency = None
    assert material.irreversible_specific_capacity == pytest.approx(measured, abs=0.01)
    assert material.reversible_specific_capacity == pytest.approx(reversible)


def _script_first_coulombic_efficiencies(script: str) -> dict[str, float]:
    """A build script's ``<MATERIAL>_FIRST_COULOMBIC_EFFICIENCY`` constants, keyed by the name
    of the material each is set on (``<material>.first_coulombic_efficiency = <constant>``)."""
    tree = ast.parse((REPO / "default_materials" / script).read_text(encoding="utf-8"))
    constants, names, set_on = {}, {}, {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target, value = node.targets[0], node.value
        if isinstance(target, ast.Name) and target.id.endswith("_FIRST_COULOMBIC_EFFICIENCY"):
            constants[target.id] = ast.literal_eval(value)
        elif isinstance(target, ast.Name) and isinstance(value, ast.Call):
            for keyword in value.keywords:  # <material> = CathodeMaterial(name=..., ...)
                if keyword.arg == "name" and isinstance(keyword.value, ast.Constant):
                    names[target.id] = keyword.value.value
        elif (
            isinstance(target, ast.Attribute)
            and target.attr == "first_coulombic_efficiency"
            and isinstance(target.value, ast.Name)
            and isinstance(value, ast.Name)
        ):
            set_on[target.value.id] = value.id
    assert sorted(set_on.values()) == sorted(constants), "each constant is set on one material"
    return {names[material]: constants[constant] for material, constant in set_on.items()}


@pytest.mark.parametrize(
    "table, kind, script",
    [
        ("cathode_materials", "CathodeMaterial", "cathode_materials.py"),
        ("anode_materials", "AnodeMaterial", "anode_materials.py"),
    ],
)
def test_stored_first_coulombic_efficiencies_match_the_build_script(table, kind, script):
    # changing a *_FIRST_COULOMBIC_EFFICIENCY constant without rebuilding the table fails here
    ocd = pytest.importorskip("steer_opencell_design")
    stored = {}
    for name in _rows(table):
        target = getattr(getattr(ocd, kind).from_database(name), "_first_coulombic_efficiency", None)
        if target is not None:
            stored[name] = target * 100
    found = _script_first_coulombic_efficiencies(script)
    assert set(found) == set(stored)
    for name, value in found.items():
        assert stored[name] == pytest.approx(value), name


def test_only_the_curves_measured_after_formation_carry_one():
    # the other materials keep their curves' own first-cycle loss: five older curves that
    # look measured after formation have no source for one (README, Material metadata)
    ocd = pytest.importorskip("steer_opencell_design")
    carrying = set()
    for table, kind in (("cathode_materials", "CathodeMaterial"), ("anode_materials", "AnodeMaterial")):
        for name in _rows(table):
            material = getattr(ocd, kind).from_database(name)
            if getattr(material, "_first_coulombic_efficiency", None) is not None:
                carrying.add(name)
    assert carrying == set(FIRST_COULOMBIC_EFFICIENCY)


def test_cells_use_tno_down_to_0_1_v_unless_a_formulation_cuts_it():
    # an anode formulation without a cut-off takes the lowest its materials allow (as
    # OpenCell builds them), so cells use TNO's whole formation cycle; its extrapolation
    # window lets a formulation's cut-off stop it at TNO's usual 1.0 V instead
    ocd = pytest.importorskip("steer_opencell_design")
    tno = ocd.AnodeMaterial.from_database("TNO")
    formulation = ocd.AnodeFormulation(active_materials={tno: 100})
    assert formulation.voltage_cutoff == pytest.approx(0.1, abs=1e-3)
    assert tno.irreversible_specific_capacity == pytest.approx(307.31, abs=0.01)
    assert tno.reversible_specific_capacity == pytest.approx(274.95, abs=0.01)
    cut = ocd.AnodeFormulation(
        active_materials={ocd.AnodeMaterial.from_database("TNO"): 100}, voltage_cutoff=1.0
    )
    material = next(iter(cut.active_materials))
    assert material.irreversible_specific_capacity == pytest.approx(225.86, abs=0.01)


# ---------------------------------------------------------------------------
# Expansion coefficients and materials made charged (0.1.19)
# ---------------------------------------------------------------------------

ACTIVE = (("cathode_materials", "CathodeMaterial"), ("anode_materials", "AnodeMaterial"))


GOOD = {"basis": "crystal", "note": " Why. ", "links": [{"label": "Paper", "url": "https://a.b"}]}


def test_a_justification_is_kept_beside_the_other_metadata():
    metadata = {"notes": "n", "justifications": {"expansion_coefficient": GOOD}}
    cleaned = validate_material_metadata(metadata)
    assert cleaned["notes"] == "n"
    entry = cleaned["justifications"]["expansion_coefficient"]
    assert (entry["basis"], entry["note"], entry["links"][0]["kind"]) == ("crystal", "Why.", "other")
    assert parse_material_metadata_column(material_metadata_json(metadata)) == cleaned
    assert "justifications" not in validate_material_metadata({"notes": "n", "justifications": {}})


@pytest.mark.parametrize(
    "justifications, message",
    [
        (["x"], "must be a dict"),
        ({"density": GOOD}, "unknown parameter"),
        ({"expansion_coefficient": {**GOOD, "basis": "guess"}}, "basis"),
        ({"expansion_coefficient": {**GOOD, "basis": ["crystal"]}}, "basis"),
        ({"expansion_coefficient": {**GOOD, "note": " "}}, "note is required"),
        ({"expansion_coefficient": {**GOOD, "note": "x" * 1001}}, "longer"),
        ({"expansion_coefficient": {**GOOD, "value": 5}}, "basis, note and links"),
        ({"expansion_coefficient": {**GOOD, "links": [{"label": "x", "url": "a.b"}]}}, "http"),
    ],
)
def test_a_bad_justification_is_refused(justifications, message):
    with pytest.raises(MetadataError, match=message):
        validate_material_metadata({"justifications": justifications})


def test_every_active_material_says_where_its_expansion_comes_from():
    names = {name for table, _ in ACTIVE for name in _rows(table)}
    assert set(expansion.EXPANSION_COEFFICIENTS) == names
    for name, entry in expansion.EXPANSION_COEFFICIENTS.items():
        assert entry["note"].endswith("."), name
        assert entry["links"] or entry["basis"] == "definition", name


@pytest.mark.parametrize("table, kind", ACTIVE)
def test_stored_expansion_coefficients_match_the_table(table, kind):
    # changing a value without rebuilding the material tables fails here
    ocd = pytest.importorskip("steer_opencell_design")
    for name in _rows(table):
        material = getattr(ocd, kind).from_database(name)
        entry = expansion.EXPANSION_COEFFICIENTS[name]
        assert material.expansion_coefficient == pytest.approx(entry["value"]), name
        assert material.made_charged == (name in {"Sulfur", "Lithium", "Sodium"}), name


def test_sulfur_is_the_li2s_half_cell_per_gram_of_sulfur():
    ocd = pytest.importorskip("steer_opencell_design")
    sulfur, li2s = (ocd.CathodeMaterial.from_database(name) for name in ("Sulfur", "Li₂S"))
    for capacity in ("irreversible_specific_capacity", "reversible_specific_capacity"):
        ratio = getattr(sulfur, capacity) / getattr(li2s, capacity)
        assert ratio == pytest.approx(45.95 / 32.06)
    # what one gains on discharge the other loses on charge, per mole of sulfur
    grown = 1 - sulfur.expansion_coefficient / 100
    assert grown * (1 + li2s.expansion_coefficient / 100) == pytest.approx(1, abs=0.01)


@pytest.mark.parametrize("name, molar_mass", [("Lithium", 6.94), ("Sodium", 22.99)])
def test_a_foil_holds_what_faraday_says_at_0_v(name, molar_mass):
    ocd = pytest.importorskip("steer_opencell_design")
    foil = ocd.AnodeMaterial.from_database(name)
    assert foil.reversible_specific_capacity == pytest.approx(26801.4 / molar_mass, rel=1e-3)
    assert foil.irreversible_specific_capacity == foil.reversible_specific_capacity
    assert foil.voltage_cutoff == 0


def test_a_sulfur_cell_with_a_lithium_foil_is_built_charged():
    ocd = pytest.importorskip("steer_opencell_design")
    cell = ocd.PouchCell.from_database(
        name="NMC811 Stacked Pouch Cell", table_name="cell_references"
    )
    layup = cell.reference_electrode_assembly.layup
    layup.cathode.formulation.active_material_1 = ocd.CathodeMaterial.from_database("Sulfur")
    layup.cathode.formulation.propagate_changes()
    foil = ocd.AnodeMaterial.from_database("Lithium")
    layup.anode = ocd.Anode(
        formulation=ocd.AnodeFormulation(active_materials={foil: 100}),
        current_collector=layup.anode.current_collector,
        mass_loading=60 * 0.0534,  # 60 um of foil
        porosity=0,
    )
    layup.propagate_changes()
    assert cell.built_state_of_charge == 100
    discharged = cell.at_state_of_charge(0).reference_electrode_assembly.layup
    assert layup.anode.coating_thickness == pytest.approx(60, abs=0.01)
    assert discharged.anode.coating_thickness < 60
    assert discharged.cathode.coating_thickness > layup.cathode.coating_thickness
