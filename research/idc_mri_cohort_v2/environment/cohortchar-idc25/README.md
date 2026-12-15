# cohortchar-idc25 — cohort-characterization environment (Step 2A)

Dedicated metadata-only environment for `cohort_design_v2/` population inventory work.
No model environment (`.venvs/totalseg218-cu128`, `mrseg200-cu128`, `vibeseg-tpt110-cu128`,
`impactseg-k190-cu126`) was modified. No GPU, no image download.

- Location: `.venvs/cohortchar-idc25`
- Base interpreter: project CPython 3.12.10 (`.tools/Python31210/python.exe`)
- Created: 2026-12-11

## Install history (logs kept unchanged)

| Step | Command | Log | Result |
|---|---|---|---|
| 1 | `.tools/Python31210/python.exe -m venv .venvs/cohortchar-idc25` | `01_create_venv.log` | created |
| 2 | `pip install 'idc-index==0.13.0'` (version recommended by `imaging-data-commons` skill 1.9.0 `check_version.py`) | `02_install_idc_index.log` | installed; resolved `idc-index-data==25.0.0` (exact pin of idc-index 0.13.0) |
| — | **Release check tripped:** local 25.0.0 reported `v25`, but differed from the IDC MCP server (25.1.1): 128,143 vs 127,798 MR series, 73 vs 72 collections, and `volume_geometry_index` had 11 vs 14 columns (no `origin_patient`, `ImageOrientationPatient`, `slice_spacing_mm`). | — | not used for any deliverable |
| 3 | `pip install 'idc-index==0.13.7' matplotlib` (0.13.7 is the first idc-index release pinning `idc-index-data==25.1.1`; pins checked in the 0.13.1–0.13.7 wheels' METADATA) | `03_install_idc_index_0137_matplotlib.log` | idc-index 0.13.7, idc-index-data 25.1.1; `pip check` clean |

Verification after step 3: `check_version.py` → "idc-index 0.13.7 meets pinned minimum (0.13.0)"
(`check_version.txt`); local totals equal MCP totals (see
`cohort_design_v2/02A_population_inventory/validation/`).

Frozen package set: `pip_freeze.txt`. Index parquet files and SHA-256:
`cohort_design_v2/02A_population_inventory/provenance/extraction_provenance.json`.
Side-table parquet files are cached by idc-index in the user data directory
(`%LOCALAPPDATA%\IDC\idc_index_data\25.1.1\`), downloaded from
`storage.googleapis.com/idc-index-data-artifacts/25.1.1/release_artifacts/`.
