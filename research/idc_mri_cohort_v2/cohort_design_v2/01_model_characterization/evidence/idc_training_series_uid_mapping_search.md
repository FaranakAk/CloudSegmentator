# Targeted search for a direct mapping from training images to IDC SeriesInstanceUIDs

**Date:** 2026-12-11 · **Scope:** brief, targeted check of official supplementary material, dataset metadata and repositories only, as set by the post-review training-overlap policy. Out of scope: contacting authors, downloading images, geometry or content matching, and IDC population queries.

**Question:** Does any official source map a TotalSegmentator-MRI dataset image, or an IMPACT-Seg training case, to an IDC `SeriesInstanceUID` (or to Patient/Study UIDs that would identify it)?

**Outcome: no direct mapping exists in any source checked.** Exact identification of the IDC training series is **unavailable**. No series can be listed as a confirmed training series. Collection-level provenance (the 18 IDC image collections named in TS-P2 Supplement S1) is kept as descriptive information. It is not an eligibility criterion.

## Sources checked

| # | Source | What was checked | Result |
|---|---|---|---|
| 1 | TS-MRI dataset `meta.csv` v1.0.0, v2.0.0, v3.0.0 (Zenodo 11367005, 14710732, 22688334); sha256 `83ce32fe…dd0` / `9652246d…02824` / `5b20aebe…ad11` (full hashes in `idc_sourced_training_union_summary.md` and below) | Column headers | Columns: `image_id, split, age, gender, institute, study_type, manufacturer, scanner_model, slice_thickness, scanning_sequence, repetition_time, echo_time, magnetic_field_strength, source` (order differs by version). **No UID, collection, patient or study identifier.** `source` is only `idc` / `usb`. |
| 2 | ZIP central directories of the same three archives (`raw/totalsegmentator_mri_dataset_v*/zip_listing.tsv`) | Every non-segmentation member | Only `sNNNN/mri.nii.gz` per case, plus one `meta.csv`. No other metadata, mapping or DICOM file. |
| 3 | Zenodo record descriptions, v1–v3 (`raw/totalsegmentator/zenodo_api_*.json`, `raw/uid_mapping_search_20261211/zenodo_api_record_22688334.json`) | Description text and file list | The only IDC statement is "contains some images from IDC … (see column "source" in meta.csv)". v3 has one file, `TotalsegmentatorMRI_dataset_v300.zip`. |
| 4 | TS-MRI paper arXiv v2 (TS-P2) Methods and Supplement S1; arXiv v1 Supplement S4 | Text | S1 lists 18 IDC image collections (plus annotation/analysis collections) by name and DOI. There are no per-collection counts and no UIDs. |
| 5 | TotalSegmentator GitHub: tree at pinned `c59be95` and at master HEAD `88060518cc3d…` (`raw/uid_mapping_search_20261211/gh_totalsegmentator_tree_master.json`) | Paths matching idc / uid / series / meta / dataset / mapping / source | Only `resources/convert_dataset_to_nnunet.py` and `totalsegmentator/resources/totalsegmentator_snomed_mapping.csv` (a label-to-SNOMED mapping). No image-provenance file. |
| 6 | IMPACT-Seg GitHub `HEMONCedric/IMPACTSeg`, HEAD = `066e9df5b4ad6c2fc99ac4f82caade5f4fd59206` (same as previously inspected) | Split files and `hub_crosswalk.csv` | TS-MRI cases appear only as `TotalSegV2_<src>__sNNNN[__variant]`. The crosswalk columns are `case_id, local_modality, hub_case_path, matched_by`. No UIDs. |
| 7 | IMPACT-Seg HF dataset `HCedric/IMPACTSeg` (top level, `MRI/`, `MRI/TotalSegMR/`, one case folder) | File listing | The top level holds `README.md`, `labels.json` and `.gitattributes`. Case folders contain only `image.nii.gz`, `mask_coarse.nii.gz` and `mask_fine.nii.gz`. The dataset card was already read (`raw/impactseg/hf_dataset_README_25a98757.md`) and gives no UIDs. |
| 8 | IMPACT-Seg paper HTML (arXiv 2611.32903v1) | IDC / UID mentions | External TS v3 MRI set: "137 whole-body examinations from public collections of the NCI Imaging Data Commons". No collection list or UIDs. |
| 9 | Saved raw sources across all four models (`raw/**`, excluding PDFs) | Strings `SeriesInstanceUID`, `StudyInstanceUID`, TCIA UID root `1.3.6.1.4.1.14519` | Hits occur only in DICOM I/O code (MRSegmentator `dicom_conversion.py`, TotalSegmentator `dicom_io.py`) and a TPTBox diff. No data mapping. |

Not checked, because each is out of scope under the policy: author or collaborator contact, image download or content and geometry matching, and IDC-side searches (for example whether an IDC analysis result redistributes TS-MRI annotations with UIDs). The last of these would be an IDC query beyond the collection-level check already made.

## Consequences
- **Confirmed IDC training series to exclude later:** none identifiable.
- **What is known:**
  - Case-level, without UIDs: 127 IDC-sourced TS-MRI v2 images (111 TS-train, 16 internal test). Of these, 95 are IMPACT-Seg training cases (84 TS-train, 11 TS-test), giving a union of **122 images used in training by at least one of the two models** (`idc_sourced_training_union.csv`). The linkage is by case ID only.
  - Collection-level: the 18 named source collections, all present in IDC v25.
- An IDC evaluation therefore cannot exclude these series exactly. Residual, unidentified training overlap for TotalSegmentator MRI and IMPACT-Seg must be reported as a limitation. Under the policy, whole collections are **not** excluded.

## Evidence captured by this search (`raw/uid_mapping_search_20261211/`, full SHA-256 in `_manifest_sha256.txt`)

| File | SHA-256 |
|---|---|
| `zenodo_api_record_22688334.json` | `1f5222f5b006af101da9265e116595079138d9ea4b443a79d2a08f6ba195f1ba` |
| `gh_totalsegmentator_repo.json` | `096b5acaff7525454d9ae6519678c3dfacf45d4e9d879f5bc34187f3e27207f0` |
| `gh_totalsegmentator_tree_master.json` | `2be4466fb27297a057214ddfbe43f51b322b2673eab408d963c31a2eb78f7945` |
| `gh_impactseg_commits_head.json` | `d2fa43ad786e4268b144b330bfa53afbcb47a9974151f7bea0ba260dd9d88295` |
| `hf_dataset_tree_main_toplevel.json` | `c2d6b96deae8eb216fb3f6d998160e45817e95d3b8bb71fa576ee931b399fd45` |
| `hf_dataset_tree_main.json` (first page of a recursive listing, 1,000 entries) | `9976362d6d3f6a25483a2be88dc18f5d7cfa579181f5173a852788b1641c2ad8` |
| `hf_dataset_tree_MRI.json` | `4e411bad8e9a430721ebed17bb754155a424353be0d57d42e3bdcdd9cf037da1` |
| `hf_dataset_tree_MRI_totalseg.json` | `4324fc4d5d5d70f900168afb48f2d768db4636468cdaa14427c978ff70f7f610` |
| `hf_dataset_tree_MRI_totalseg_onecase.json` | `599f2862eee75082518cbc72cac4e446c02bc95ef63e75c96376e7357848a690` |

`meta.csv` SHA-256 (current identity): v1 `83ce32fe2d2bcdb9511ad2324f5994a8f67a28e51983ae7d67c49233e6f441f6`, v2 `9652246d99057f6e0302edb7212544bb01d0040a7efa6040fcce31de07902824`, v3 `5b20aebe6b3c5d1154f0279bb41a484133be6169081b88cacb7ccf222203ad11`.
