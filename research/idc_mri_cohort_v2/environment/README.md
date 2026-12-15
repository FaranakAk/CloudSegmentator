# Environments

| Folder | Use | Files |
|---|---|---|
| `cohortchar-idc25/` | Every step except the image conversion: idc-index 0.13.7, idc-index-data 25.1.1, duckdb, pandas, matplotlib | `pip_freeze.txt` (install with `pip install -r`), install history and release check in `README.md` |
| `conversion_requirements.txt` | Route 1, step 3: DICOM to NIfTI with the frozen checks | Four pins taken from the conversion environment of the study |
| `totalseg218-cu128/`, `mrseg200-cu128/`, `vibeseg-tpt110-cu128/`, `impactseg-k190-cu126/` | The model environments whose image readers checked the cohort (`05_cohort_selection/scripts/04_model_input_check.py`); also the pinned software for later inference | `requirements_locked.txt` with SHA-256 hashes |

**About the model locks.**
- They were made for Windows x64, CPython 3.12.10 and CUDA wheels, and installed offline from a local wheelhouse with `--require-hashes`.
- Some wheels were built locally, listed in `totalseg218-cu128/locally_built_wheels.csv`. Those hashes will not match PyPI builds.
- No model weights are included. Checkpoint identities are recorded in `cohort_design_v2/01_model_characterization/`.
