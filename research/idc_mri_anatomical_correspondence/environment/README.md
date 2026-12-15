# Environments

Two interpreters were used. The package installs nothing.

| Use | Interpreter | Packages |
|---|---|---|
| Table, workbook, Word summary builds; validation; `tools/verify_package.py` | CPython 3.12.10 (Windows x64), run with `-I -B` | Standard library only (the workbook and Word writer is `task2/scripts/ooxml.py`) |
| Figures (`make_figures.py`), mask measurements (`survey_*.py`, `measure*.py`), evidence sheets (`evidence_sheets.py`) | CPython 3.12.10, the study's `totalseg218-cu128` environment | numpy 1.26.4, scipy 1.17.1, matplotlib 3.11.2, SimpleITK 2.5.7. Full pin list: [../../idc_mri_cohort_v2/environment/totalseg218-cu128/requirements_locked.txt](../../idc_mri_cohort_v2/environment/totalseg218-cu128/requirements_locked.txt) (Action Item 3 package) |
| Formula recalculation check in `validate_deliverables.py` | LibreOffice 7.5.5.2, headless | Path hard-coded as `C:\Program Files\LibreOffice\program\soffice.exe` |

The pinned model environments that produced the segmentation outputs (TotalSegmentator 2.18.0, MRSegmentator 2.0.0, VIBESegmentator/TPTBox 1.1.0, IMPACT-Seg/konfai 1.9.0) are listed in [../../idc_mri_cohort_v2/environment/](../../idc_mri_cohort_v2/environment/). No model was run for this package.
