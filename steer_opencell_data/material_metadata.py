# SPDX-FileCopyrightText: 2024-2026 Stanford University
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Material metadata: where a material's data come from.

A material table may carry a ``metadata`` column (JSON text, ``NULL`` when a
material has none), filled from the ``MATERIAL_METADATA`` dict of its build
script in ``default_materials/``: ``cathode_materials`` and, since 0.1.17,
``anode_materials``.
``cli/migrate_record.py`` uploads it as the item's ``metadata`` map, and
OpenCell's Materials Database shows it for reference materials. The data API
applies the same rules to the materials users save (steer-data-infrastructure
``lambda/functions/utils/teardowns.py``, ``MATERIAL_METADATA``); keep them in
step. One leniency here: a link's ``kind`` that is missing, ``None`` or ``""``
becomes ``"other"`` (the API refuses ``None`` and ``""``), so what this module
returns always passes the API.

Fields (all optional; ``None`` or ``""`` means "not given"):

=================  ==============================================================
``description``    free text, up to 2000 characters (line breaks are kept)
``manufacturer``   up to 120 characters
``year``           an int from 1900 to 2100
``source_type``    one of :data:`MATERIAL_SOURCE_TYPES`
``citation``       up to 1000 characters
``notes``          free text, up to 2000 characters
``links``          up to 10 ``{"label", "url", "kind"}``; labels up to 120
                   characters, http(s) URLs up to 2000; ``kind`` is one of
                   :data:`MATERIAL_LINK_KINDS` (default ``"other"``)
``justifications`` why a parameter has its value: ``{parameter: {"basis",
                   "note", "links"}}`` for a parameter of
                   :data:`JUSTIFIED_PARAMETERS`; ``basis`` is one of
                   :data:`JUSTIFICATION_BASES`, ``note`` up to 1000 characters,
                   ``links`` as above. OpenCell shows it beside the value.
=================  ==============================================================

``justifications`` (0.1.19) is for reference materials only: the data API refuses it on
a material a user saves, and passes it on untouched for the ones uploaded from here.
"""

from __future__ import annotations

import json
from typing import Any

from steer_opencell_data.teardown_metadata import (
    MetadataError,
    _validate_links,
    parse_metadata_column,
    validate_metadata,
)

MATERIAL_SOURCE_TYPES = frozenset(
    {"literature", "in_house_measurement", "vendor_datasheet", "partner", "other"}
)
MATERIAL_LINK_KINDS = frozenset({"paper", "datasheet", "data", "other"})
MATERIAL_TEXT_LIMITS = {
    "description": 2000,
    "manufacturer": 120,
    "citation": 1000,
    "notes": 2000,
}
MATERIAL_LINK_LABEL_MAX = 120
MATERIAL_LINK_URL_MAX = 2000

JUSTIFIED_PARAMETERS = frozenset({"expansion_coefficient"})
# measured on coated electrodes, the crystal's, an estimate, or true by definition
JUSTIFICATION_BASES = frozenset({"electrode", "crystal", "estimate", "definition"})
JUSTIFICATION_NOTE_MAX = 1000

__all__ = [
    "JUSTIFICATION_BASES",
    "JUSTIFIED_PARAMETERS",
    "MATERIAL_LINK_KINDS",
    "MATERIAL_SOURCE_TYPES",
    "MetadataError",
    "material_metadata_json",
    "parse_material_metadata_column",
    "validate_material_metadata",
]


def validate_material_metadata(metadata: Any) -> dict[str, Any]:
    """Return the cleaned material metadata (stripped, empties dropped) or raise."""
    justifications = {}
    if isinstance(metadata, dict) and "justifications" in metadata:
        metadata = dict(metadata)
        justifications = _validate_justifications(metadata.pop("justifications") or {})
    cleaned = validate_metadata(
        metadata,
        text_limits=MATERIAL_TEXT_LIMITS,
        source_types=MATERIAL_SOURCE_TYPES,
        link_kinds=MATERIAL_LINK_KINDS,
        link_label_max=MATERIAL_LINK_LABEL_MAX,
        link_url_max=MATERIAL_LINK_URL_MAX,
        empty_means_unset=True,
    )
    if justifications:
        cleaned["justifications"] = justifications
    return cleaned


def _validate_justifications(justifications: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(justifications, dict):
        raise MetadataError("justifications must be a dict")
    unknown = set(justifications) - JUSTIFIED_PARAMETERS
    if unknown:
        raise MetadataError(f"justifications: unknown parameter(s) {sorted(map(str, unknown))}")
    cleaned = {}
    for parameter, entry in justifications.items():
        where = f"justifications: {parameter}"
        if not isinstance(entry, dict) or set(entry) - {"basis", "note", "links"}:
            raise MetadataError(f"{where} must be a dict of basis, note and links")
        if str(entry.get("basis")) not in JUSTIFICATION_BASES:
            raise MetadataError(f"{where}: basis must be one of {sorted(JUSTIFICATION_BASES)}")
        note = entry.get("note")
        if not isinstance(note, str) or not note.strip():
            raise MetadataError(f"{where}: note is required")
        if len(note.strip()) > JUSTIFICATION_NOTE_MAX:
            raise MetadataError(f"{where}: note is longer than {JUSTIFICATION_NOTE_MAX} characters")
        links = _validate_links(
            entry.get("links") or [], MATERIAL_LINK_KINDS, MATERIAL_LINK_LABEL_MAX, MATERIAL_LINK_URL_MAX
        )
        cleaned[parameter] = {"basis": entry["basis"], "note": note.strip(), "links": links}
    return cleaned


def material_metadata_json(metadata: dict[str, Any] | None) -> str | None:
    """Validated metadata as the canonical JSON stored in SQLite (``None`` if empty)."""
    cleaned = validate_material_metadata(metadata)
    if not cleaned:
        return None
    return json.dumps(cleaned, sort_keys=True, ensure_ascii=False)


def parse_material_metadata_column(value: Any) -> dict[str, Any] | None:
    """The SQLite ``metadata`` column back to validated metadata (``None`` if empty)."""
    parsed = parse_metadata_column(value)
    if parsed is None:
        return None
    return validate_material_metadata(parsed) or None
