# Data attribution and licences

This package contains **no images and no dataset**. The repository's Apache-2.0 licence covers the code only; it does not relicense any data or data-derived record.

## Data-derived records in this package

| Records | Derived from | Terms |
|---|---|---|
| `validation/expected_results.json`, `validation/browser_results.json`, `app/data/build_manifest.json`, the six screenshots, the identifiers and texts checked in `validation/*.py` and `*.mjs`, and the counts in the methods text of `app/index.html` | IDC v25 MRI metadata (DICOM attributes, identifiers, counts, classifications) and the cohort package's QC records | Each value keeps the terms of the collection it came from, as listed in [../idc_mri_cohort_v2/DATA_ATTRIBUTION.md](../idc_mri_cohort_v2/DATA_ATTRIBUTION.md) |

Series-level values (identifiers, descriptions, classifications) in these records come only from CC BY 3.0 and CC BY 4.0 collections:
- 284 series in `expected_results.json`;
- 30 series in `browser_results.json`;
- the series shown in the screenshots.

The CC BY-NC 4.0 collection `duke_breast_cancer_mri` and the NLM-licensed `nlm_visible_human_project` appear only as collection names, licence names and aggregate counts: test scenario S31 (`duke_breast_cancer_mri`, 5,034 series), the collection list in `05_MR052_QC.png` (the same name and count), and the licence table in the methods text. Population-wide counts include all 72 MR collections of IDC v25.

## The dataset built from this package

`build/build.py` writes the population dataset (`app/data/explorer_data.json.gz`) and the single-file edition, which contain metadata of all 127,798 MR series in 72 collections, with each series' licence and source DOI. They are not part of this package. Anyone who redistributes a built dataset, or hosts a built dashboard, must follow the terms of each collection: cite each source collection by its DOI and acknowledge IDC. This includes:
- `duke_breast_cancer_mri` (CC BY-NC 4.0; non-commercial use only);
- `nlm_visible_human_project` (NLM Terms and Conditions).

**Not yet reviewed:** whether a publicly hosted dashboard that includes these two collections meets their terms, or whether they should be left out of a hosted edition. This package does not claim that clearance.

## Acknowledgement

Data from NCI Imaging Data Commons (IDC), release v25. See the cohort package's attribution file for the IDC citation, the per-collection DOIs and the software licences.
