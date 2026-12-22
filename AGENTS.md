# STEER Agents.md

## Dev environment tips
- Use the `STEER` conda env for all Python work in `steer-opencell-data`
  (`conda activate STEER`).
- `steer_opencell_data/database.db` is stored with Git LFS — run
  `git lfs install` before cloning and verify the file is ~hundreds of MB,
  not a small pointer file.
- The database build scripts (`default_materials/`, `cell_references/`,
  `cell_teardowns/`, `production_processes/`) are Jupyter-style `# %%` scripts
  that drop and recreate tables in `database.db`. Do not run them casually.
- The build scripts require `steer-opencell-design` and `steer-materials`
  (see the `build` extra in `pyproject.toml`). The cathode and anode material
  scripts need engine 1.10.0 or later (expansion coefficients, 0.1.19), and are run from
  `default_materials/`, where they import `expansion_coefficients.py`.
- `production_processes/processes.py` builds the manufacturing `processes` and
  `machines` tables, and `production_processes/factories.py` the reference
  `factories` from those machines (run it after `processes.py`). Both also need
  `steer-opencell-production` 1.2.x. That engine is private, so it is not in the `build` extra (pip would look a
  listed name up on PyPI, where anyone could publish one): install its release
  wheel first. Each script refuses another engine series (`ENGINE_SERIES`);
  change both together with the app's engine pin. Every row records the engine
  version in `version`.
- Manufacturing names are the keys of the data API (`GET
  /manufacturing/{table}/{name}`): unique in their table, and never with a `/`
  (API Gateway cannot route an encoded slash). The script and the upload both
  refuse them. A process's `name` is its `process_id`, and `position` is
  1..N in chain order.
- `MANUFACTURING_METADATA_COLUMNS` in `steer_opencell_data/cli/migrate_record.py`
  must equal the one in steer-data-infrastructure `lambda/functions/config.py`:
  change both, and the SQLite columns with them. Processes are metadata-only
  items (no S3 object, no `s3_key`); machines and factories go to S3, then to
  DynamoDB.
  Upload them with `--table all --section manufacturing`.
  `sync_database_to_aws.sh` does not upload them, and it re-uploads every
  material and cell.
- Teardown metadata (`METADATA` / `SLUG` in each `cell_teardowns/` script) is
  validated by `steer_opencell_data/teardown_metadata.py`, which mirrors
  steer-data-infrastructure `lambda/functions/utils/teardowns.py` and the
  OpenCell app's editor — change the rules in all three. After a metadata-only
  edit run `python -m steer_opencell_data.cli.sync_metadata` rather than the
  script, and commit `database.db` once per change (each LFS commit stores the
  whole ~250 MB file).
- Material metadata (the optional `metadata` column of a material table:
  `cathode_materials` and, since 0.1.17, `anode_materials`, each filled from
  `MATERIAL_METADATA` in its build script) is validated by `steer_opencell_data/material_metadata.py`, which
  mirrors the data API's material rules in steer-data-infrastructure
  (`lambda/functions/utils/teardowns.py`) and the OpenCell app's material editor;
  change the rules in all three. After editing `MATERIAL_METADATA`, rebuild the
  table (the test suite compares the stored column with the script).
- Tests: `pip install -e ".[cli]" pytest && python -m pytest tests`.
  `tests/test_manufacturing_tables.py` checks the packaged `database.db`
  read-only; its tests that load the machines and the factories with the engine
  are skipped where the engine is not installed (as in CI).

## Code formatting
- Use `black .` to format Python code.
- Use `isort .` to sort Python imports.

## Code conventions

**The class rules live in `steer-core/CODE_CONVENTIONS.md`. Read that file before you write a class.**

`steer-opencell-design` is the reference implementation. The short form:

1. Write a plain class. Do not use `@dataclass`.
2. Inherit `ValidationMixin` and `DunderMixin` from `steer_core.Mixins`. Add `DataMixin`, `DateTimeMixin`,
   and `SerializerMixin` when the class needs them.
3. Take every unit conversion and every physical constant from `steer_core.Constants`.
4. Make every public attribute a property. Declare every getter, then every setter.
5. Validate in the setter, with a `ValidationMixin` method and a capitalised label.
6. Name every internal field with a leading underscore. Compute a derived value in
   `_calculate_*_properties()` and give it no setter and no validation.
7. Store SI units internally. Convert in the getter and the setter.
