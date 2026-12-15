# Sources — Step 1 model characterization

All sources were accessed on **2026-12-11**. "Key" is the short identifier used in `model_characterization_matrix.csv`, `training_dataset_inventory.csv` and `model_characterization_report.md`. Commit hashes are given in full. Local raw copies are under `evidence/raw/` (untrusted downloads, never executed). The per-model evidence files in `evidence/` give line-level citations and verbatim quotes.

Where a source could not be accessed, the entry says so and names the substitute used.

## 1. Pinned software and checkpoints (this project's environments)

| Key | What | Identity | Notes |
|---|---|---|---|
| ENV-TS | TotalSegmentator environment | `totalsegmentator==2.18.0` (PyPI wheel sha256 `f1da05887361c87c85d8a6128d602489b0f2c7038c76fe57da02e734029256eb`); lock records source commit `c59be95b839252dd993e1e32ff3369168d9f4eab`; nnunetv2 2.6.2 | `environment/totalseg218-cu128/requirements_locked.txt`. Local MR checkpoints: `models/totalsegmentator/c59be95b_v250/` (release `v2.5.0-weights`, tasks 850/851) |
| ENV-MRS | MRSegmentator environment | `mrsegmentator==2.0.0` = GitHub commit `96585773261ce149e743aff5ccf65ee29522e335`; weights v1.2.0 (registry sha256 `dd26c1b511908a1f2a752b7fe8f5ca9c5603fc3e69fa52f57bf3ccdd52ceb286`); nnunetv2 2.6.2 | `environment/mrseg200-cu128/setup_result.md`; local weights `models/mrsegmentator/w120_base/` |
| ENV-VB | VIBESegmentator environment | repo commit `d72826eddb5cc4ce3cd84195aeb5fd708941a3ce`; `TPTBox==1.1.0` = tag v1.1.0 = commit `72c00d7e0b35afac619839acae8878dc9ea9457e`; nnunetv2 2.8.1; model ID 100 (`100.zip` GitHub digest sha256 `97483c90952bd988c58e8a040a59e685183a259d903c42e25f1b78224082f4fe`, matched in `environment/vibeseg-tpt110-cu128/stage_b/weights_download_manifest.csv`) | Local weights `models/vibesegmentator/d72826e_id100/` |
| ENV-IS | IMPACT-Seg environment | `konfai==1.9.0`, `konfai-apps==1.9.0`, `impact-seg-konfai==1.9.0` (wheel sha256 `c9e5aa609e35779cf9e35d5d308a0da970351d5c5d0694d2cdb9edf43d1c2cc6`); torch 2.14.0+cu126; HF `HCedric/IMPACTSeg` commit `21c630b7987c70fac1bd5dd4613f5b3bab56a3d8`, subfolder `fine-3d` | `environment/impactseg-k190-cu126/setup_result.md`, `checkpoint_manifest.csv` |

## 2. TotalSegmentator MRI

| Key | Reference | URL | Relevant sections | Version / access |
|---|---|---|---|---|
| TS-P1 | D'Antonoli TA, Berger LK, Indrakanti AK, et al. TotalSegmentator MRI: Sequence-Independent Segmentation of 59 Anatomical Structures in MR images. arXiv:2405.19492v1 | https://arxiv.org/abs/2405.19492v1 | §2.1 data (251 Basel + 47 IDC MRI, 227 CT), §3.1–3.2, Table 1, S4 | v1, 2024-05-29; PDF OK |
| TS-P2 | Same authors. TotalSegmentator MRI: Robust Sequence-independent Segmentation of Multiple Anatomic Structures in MRI. arXiv:2405.19492v2 (author-accepted version of TS-RAD, includes Supplement S1–S8) | https://arxiv.org/abs/2405.19492v2 | Methods "Datasets", "Data Annotation", "Model"; Results "Dataset Characteristics", Table 1–3; Fig 2 (flow chart), Fig 1 (examples); Failure cases; Limitations; S1 (IDC sources), S3 (draft models incl. MRSegmentator), S4 (training config) | v2, 2025-02-26; PDF OK; Figs 1, 2, 5, 6 extracted as raster images (`evidence/figures/totalsegmentator_arxiv_v2/`); **Fig 4 (training-set histograms) is vector graphics and could not be rendered** |
| TS-RAD | Radiology 2025;314(2):e241613, doi:10.1148/radiol.241613 | https://pubs.rsna.org/doi/10.1148/radiol.241613 | — | **HTTP 403**; only the Europe PMC abstract (PMID 39964271) was retrieved. TS-P2 used as substitute |
| TS-REPO | wasserth/TotalSegmentator source | https://github.com/wasserth/TotalSegmentator/tree/c59be95b839252dd993e1e32ff3369168d9f4eab | `totalsegmentator/map_tasks_config.py` (task IDs, spacings, weights), `nnunet.py` (reorientation L542/826, resampling + int32 cast L546–552, 2D/4D checks L492–496, split L568–590, step size L594–601), `python_api.py`, `dicom_io.py`, `resampling.py`, `alignment.py`, `README.md`, `CHANGELOG.md`, `resources/results_all_classes_mr.json` | Commit `c59be95b839252dd993e1e32ff3369168d9f4eab` (2026-10-22); 33 commits after tag v2.18.0 (`184fa4765456492b2ab81a981cc387465906b003`); master HEAD `88060518cc3d556fbcf1894d05f1d1e65de52277` (2026-11-17) |
| TS-V3 | TotalSegmentator v3 branch | https://github.com/wasserth/TotalSegmentator/tree/v3.0.1 | `CHANGELOG.md`, `map_tasks_config.py` (`total_mr` = tasks 870–873, "1751subj") | Tag v3.0.1 (2026-11-17); weights release `v3.0.0-weights` (2026-09-07); not on PyPI |
| TS-Z1 / TS-Z2 / TS-Z3 | TotalSegmentator MRI dataset v1.0.0 (298 MRI), v2.0.0 (616 MRI), v3.0.0 (1296 MRI) | https://zenodo.org/records/11367005 ; https://zenodo.org/records/14710732 ; https://zenodo.org/records/22688334 | Record descriptions and licences (v1/v2 CC-BY-NC-SA-2.0, v3 CC-BY-4.0) | Metadata OK |
| TS-META1 / TS-META2 / TS-META3 | `meta.csv` inside each Zenodo dataset ZIP (per-image split, institute, study type, manufacturer, scanner model, slice thickness, scanning sequence, TR, TE, field strength, **source** = `usb`/`idc`) | as above (`.../files/TotalsegmentatorMRI_dataset_v{100,200,300}.zip/content`) | All rows | Extracted by HTTP Range requests (ZIP central directory + the single member; CRC-32 verified) with `scripts/remote_zip_member.py`; archives **not** downloaded. Copies: `evidence/raw/totalsegmentator_mri_dataset_v{100,200,300}/meta.csv`. No DICOM UIDs are present in any version |
| TS-CT | Wasserthal J et al. TotalSegmentator: robust segmentation of 104 anatomical structures in CT images. arXiv:2208.05868 (Radiol AI 2023) | https://arxiv.org/abs/2208.05868 | Methods "Training dataset" (Basel PACS 2012/2016/2020) | Latest version; PDF OK |

## 3. MRSegmentator

| Key | Reference | URL | Relevant sections | Version / access |
|---|---|---|---|---|
| MRS-J | Häntze H, Xu L, et al. Segmenting Whole-Body MRI and CT for Multiorgan Anatomic Structure Delineation. Radiology: Artificial Intelligence 2025;7(6):e240777, doi:10.1148/ryai.240777 (CC BY 4.0) | https://doi.org/10.1148/ryai.240777 ; publisher PDF read from https://edoc.mdc-berlin.de/id/eprint/25588/1/25588oa.pdf | Datasets (UKBB, in-house, TS-CT, NAKO, AMOS, TS-MRI), Table 1, Annotation Strategy, Model training, Table 2–4, Discussion, Limitations | pubs.rsna.org **HTTP 403**; MDC repository copy (sha256 `5fa6220b7600bf010a0483113623aaf7c7c23d9120a096e58cfa112a13954c2c`) used; **journal supplement (Figs S1–S6) not retrieved** |
| MRS-A1 / MRS-A3 | arXiv:2405.06463 v1 (2024-05-10) and v3 (2024-11-14) | https://arxiv.org/abs/2405.06463 | v1 Table 3 (per-sequence 5-fold CV results); v3 Table 1, A1–A2 | OK |
| MRS-REPO | hhaentze/MRSegmentator source | https://github.com/hhaentze/MRSegmentator/tree/96585773261ce149e743aff5ccf65ee29522e335 | `src/mrsegmentator/simpleitk_reader_writer.py` (LPS reorientation L65–96, ndim==3 assertion L74–77), `inference.py`, `config.py` (weights registry L21–34), `main.py`, `src/dicom_helper/dicom_conversion.py`, `evaluation/*` (version comparisons, TS-MRI and AMOS notebooks), `utils/Readme.md`, `CHANGELOG.md` | Commit = HEAD (2026-09-11) |
| MRS-REL | GitHub releases v1.1.0 (2024-05-18), v1.2.0 (2024-08-22) | https://github.com/hhaentze/MRSegmentator/releases | Release notes (NoMirroring retrain; NAKO added to training) | OK |
| MRS-ISSUE | GitHub issues/PR 8, 9, 14, 15, 21, 23, 24 (author account `hhaentze`) | https://github.com/hhaentze/MRSegmentator/issues | Single-channel requirement (21), sagittal "known problem" (23), orientation/spacing bug fix (PR 24, fixed in 1.3.2) | OK |

## 4. VIBESegmentator

| Key | Reference | URL | Relevant sections | Version / access |
|---|---|---|---|---|
| VB-J | Graf R, Platzek P, Riedel EO, et al. VIBESegmentator: full body MRI segmentation for the NAKO and UK Biobank. Eur Radiol 2026;36:2548–2562 (online 2025-10-09), doi:10.1007/s00330-025-12035-9 (CC BY 4.0) | https://doi.org/10.1007/s00330-025-12035-9 | Abstract, Methods (data, ground-truth generation), Tables 1–4, Fig 4–5, Discussion | OK (Springer HTML, PDF, table pages) |
| VB-ESM | Electronic supplementary material (1 page, failure analysis) | https://static-content.springer.com/esm/art%3A10.1007%2Fs00330-025-12035-9/MediaObjects/330_2025_12035_MOESM1_ESM.pdf | Failure cases | OK |
| VB-P1…P4 | arXiv:2406.00125 v1 (2024-05-31), v2 (2024-10-14), v3 (2024-10-18), v4 (2025-09-08); v1–v3 titled "TotalVibeSegmentator" | https://arxiv.org/abs/2406.00125 | NAKO acquisition details (sites, 4 axial stacks, 1.4/3 mm) present only in P1–P3; P3 supplement (annotation pipeline) | OK |
| VB-REPO | robert-graf/VIBESegmentator | https://github.com/robert-graf/VIBESegmentator/tree/d72826eddb5cc4ce3cd84195aeb5fd708941a3ce | `README.md` (model ID table, label list), `run_VIBESegmentator.py` (default dataset_id 100, L51–56), README history commits `d762bcd67d`, `e7bd6d75bc`, `0d56ee461e` | Commit = HEAD (2026-08-28); local copies byte-identical |
| VB-REL | GitHub releases (weights assets under tag v1.0.0; tags v1.1.0, v1.2.0) | https://github.com/robert-graf/VIBESegmentator/releases | Asset creation dates and digests (100.zip 2025-06-13) | OK |
| VB-TPT | Hendrik-code/TPTBox `TPTBox/segmentation/**`, `TPTBox/core/nii_wrapper.py` | https://github.com/Hendrik-code/TPTBox/tree/72c00d7e0b35afac619839acae8878dc9ea9457e | `VibeSeg/inference_nnunet.py` (1-slice rejection L208–211, reorientation L250–259/338–340, resampling order 3 L311–350, >10000 squash L82–95, back-resampling L427–430), `VibeSeg/auto_download.py`, `nnUnet_utils/inference_api.py` | v1.1.0; main HEAD `e6555819d2595cd9cc24ceaaa1491be0114d3dde` (+92 commits) |

## 5. IMPACT-Seg

| Key | Reference | URL | Relevant sections | Version / access |
|---|---|---|---|---|
| IS-P | Hémon C, Boussot V, McCormick M, Zimmermann L, Kurz C, Landry G. IMPACT-Seg: Consistent Anatomical Segmentation and Representation Learning Across CT, CBCT, and MRI. arXiv:2611.32903 | https://arxiv.org/abs/2611.32903 (HTML: https://arxiv.org/html/2611.32903v1) | §3.2 (data, label space, harmonization), Table 1 (cohorts), §3.3 (label completion: NV-Segment-CTMR + TotalSegmentator MRI), §3.5 (networks), §3.6 (splits, fusion), §3.7 (comparisons), §4 (results, Table 2–3, 6–7), §5.1 (limitations), S1 (external TS v3 MRI selection), S2, S6–S9 | v1 only (2026-11-24); HTML OK; PDF (27.8 MB) not downloaded |
| IS-GH | HEMONCedric/IMPACTSeg | https://github.com/HEMONCedric/IMPACTSeg/tree/066e9df5b4ad6c2fc99ac4f82caade5f4fd59206 | `README.md`, `configs/train_3d.yml`, `configs/labels.json`, `splits/fold{1..5}/*`, `splits/hub_crosswalk.csv`, `tools/preprocess_training_dataset.py` | HEAD 2026-11-25 (no tags/releases) |
| IS-HFM | HF model card and repo `HCedric/IMPACTSeg` | https://huggingface.co/HCedric/IMPACTSeg | README (intended use, limitations, models, licence), `labels.json`, app folders | Pinned `21c630b7987c70fac1bd5dd4613f5b3bab56a3d8`; HEAD `aa935610be8f836e43534da1ec287dfebdd15bdc` differs only in `app.json` output naming (`evidence/impactseg_hf_fine3d_pinned_vs_head.json`) |
| IS-APP | Pinned `fine-3d/{app.json, Prediction.yml, Uncertainty.yml, Evaluation.yml, model.py, fusion.py}` | local snapshot under `models/impactseg/hf_21c630b7/` | Transforms (Canonical → Standardize → Resample 1.5×1.5×2.0 mm), patch 128³, ignore classes, MostConfident fusion | Read locally |
| IS-HFD | HF dataset card `datasets/HCedric/IMPACTSeg` | https://huggingface.co/datasets/HCedric/IMPACTSeg | Folder table (MRI/TotalSegMR 374, SynthRAD 229, BIGMAC 120, AMOSMR 58), licences, TCIA links | Commit `25a98757ba7b8aa0c34acc9e0b3e94cf71921c2e` |
| IS-KAI | fideus-labs/KonfAI | https://github.com/fideus-labs/KonfAI/tree/71f39fee8fd98e2b44c59db0a77506335584e131 | `konfai-apps/konfai_apps/app.py` (input formats), `ensemble.py`, `apps/impact_seg/` | Tag v1.9.0 |
| IS-PYPI | PyPI `konfai`, `konfai-apps`, `impact-seg-konfai` 1.9.0 | https://pypi.org/project/impact-seg-konfai/ | Requirements, runtime/VRAM table | OK |
| IS-LBL | HF `labels.json` (schema `impactseg-labels/v1`, convention `impactseg_ct_formalism_v3`) | https://huggingface.co/HCedric/IMPACTSeg/blob/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8/labels.json | 131 foreground classes, 5 not output | Pinned commit |
| IS-SPLITS | IMPACT-Seg released fold split files and `hub_crosswalk.csv` (part of IS-GH) | https://github.com/HEMONCedric/IMPACTSeg/tree/066e9df5b4ad6c2fc99ac4f82caade5f4fd59206/splits | Case IDs per fold/partition (train/validation/test) | Copies in `evidence/raw/impactseg/gh_IMPACTSeg_splits_066e9df5/` |
| IS-NV | NVIDIA-Medtech/NV-Segment-CTMR (IMPACT-Seg MRI pseudo-label teacher) | https://github.com/NVIDIA-Medtech/NV-Segment-CTMR/tree/cb921f5c58837c0f42a713855d68b32af88e1cdd | `configs/label_dict.json`, docs (training data include AMOS22MR, TotalSegmentatorMR) | OK |

## 6. Training/evaluation dataset publications

| Key | Reference | URL | Use | Access |
|---|---|---|---|---|
| DS-AMOS | Ji Y et al. AMOS: A Large-Scale Abdominal Multi-Organ Benchmark. arXiv:2206.08023v3 (NeurIPS 2022) ; data Zenodo 7262581 | https://arxiv.org/abs/2206.08023 ; https://zenodo.org/records/7262581 | Origin (Longgang District hospitals, Shenzhen, 2018–2021), scanners (MRI train/val: Siemens Prisma, GE Signa HDe) | PDF OK (Table 9 poorly extractable) |
| DS-CHAOS | CHAOS challenge data, Zenodo 3362844 | https://doi.org/10.5281/zenodo.3362844 | External test for TS-MRI | Record cited by TS-P2 only; **CHAOS dataset paper not consulted** |
| DS-SR23 | Thummerer A et al. SynthRAD2023 Grand Challenge dataset. arXiv:2303.16320 | https://arxiv.org/abs/2303.16320 | MRI sequences/scanners per centre (brain T1 GRE; pelvis T1 GRE / T2 SPACE) | PDF OK |
| DS-SR25 | SynthRAD2025 dataset. arXiv:2502.17609 | https://arxiv.org/abs/2502.17609 | MRI sequences per centre incl. 0.35 T ViewRay MRIdian bSSFP | PDF OK |
| DS-MTBD | Hinge et al. Multimodal whole-body dataset of healthy adults (MTBD / "BIGMAC"). Sci Data 2026, doi:10.1038/s41597-026-08157-4 | https://doi.org/10.1038/s41597-026-08157-4 | 3 T Siemens Vida, T1w VIBE Dixon, healthy Danish adults | OK |
| DS-UKB | Littlejohns TJ et al. The UK Biobank imaging enhancement of 100,000 participants. Nat Commun 2020 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7250878/ | 1.5 T Siemens Aera; Dixon 6 stations, 2.232×2.232×3 mm | Read via PMC (nature.com redirected to login) |
| DS-NAKO | Bamberg F et al. Whole-body MR imaging in the German National Cohort. Radiology 2015;277:206 | https://edoc.mdc-berlin.de/14809 | 5 sites, 3.0 T, uniform protocol | **Abstract only** (pubs.rsna.org 403; Augsburg mirror refused) |
| DS-CADS | Xu et al. CADS label definitions. arXiv:2507.22953 | https://arxiv.org/abs/2507.22953 | IMPACT-Seg label definitions | Cited via IS-P only (not read) |
| DS-VSD | Fischer M et al. 2023 lower-body bone database (Virtual Skeleton Database) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10624917/ | VIBESeg bone refinement (role ambiguous) | OK |

## 7. IDC

| Key | Reference | Use | Access |
|---|---|---|---|
| IDC-V25 | NCI Imaging Data Commons release **v25** (idc-index-data 25.1.1), via the `idc` MCP server (`get_idc_version`, `list_collections`) | Collection-level existence check of collections named as training/test sources (`evidence/idc_v25_collection_ids.tsv`) | Collection-level metadata only; **no series/patient population queries were run** (out of scope for Step 1) |

## 8. Derived evidence produced in this step

| File | Produced by | Content |
|---|---|---|
| `evidence/source_versions.json` | `scripts/capture_source_versions.py` | Pinned vs current HEAD/latest for all repos, PyPI packages and the HF model |
| `evidence/impactseg_hf_fine3d_pinned_vs_head.json` | `scripts/compare_hf_revisions.py` | HF `fine-3d` diff, pinned vs HEAD |
| `evidence/nnunet_plans_summary.json` (key **E-PLANS**) | `scripts/extract_nnunet_plans.py` | Normalization, spacing, patch size, channel names, label lists and training-case counts from the **locally stored** plans/dataset JSONs of the TotalSegmentator (850/851), MRSegmentator (v1.2) and VIBESegmentator (ID 100) checkpoints |
| `evidence/totalsegmentator_mri_meta_summary.md`, `..._v100_...`, `..._v300_...` | `scripts/summarize_totalseg_mri_meta.py` | Distributions of TS-MRI dataset metadata by split and source |
| `evidence/impactseg_tsmri_crosslink.csv`, `..._summary.md` | `scripts/crosslink_impactseg_tsmri.py` | IMPACT-Seg TS-MRI training cases joined to TS-MRI v2 meta.csv (IDC-sourced cases and fold partitions) |
| `evidence/idc_sourced_training_union.csv`, `..._summary.md` (r2) | `scripts/compute_idc_training_union.py` | Per IDC-sourced TS-MRI v2 image: TS split, IMPACT-Seg partitions, trained-by flags. Counts 127 / 111 / 16 / 95 / 84 / 11 and union **122**. Case-ID linkage; `idc_series_instance_uid` = UNAVAILABLE |
| `evidence/idc_training_series_uid_mapping_search.md` (r2) | Targeted manual search, 2026-12-11 | Sources checked for a direct mapping from training images to IDC SeriesInstanceUIDs. Outcome: none found. Captures are in `evidence/raw/uid_mapping_search_20261211/` (Zenodo v3 record; TotalSegmentator master tree `88060518`; IMPACT-Seg GitHub HEAD `066e9df5`; HF dataset trees), with SHA-256 manifest |
| `evidence/figures/totalsegmentator_arxiv_v2/` | `scripts/extract_pdf_images.py` | Raster figures extracted from TS-P2 |
| `evidence/{totalsegmentator_mri,mrsegmentator,vibesegmentator,impactseg}_findings.md` | Primary-source review (per model) | Line-level citations, quotes, discrepancies, unresolved items, per-file hashes. Preliminary: each begins with an r2 supersession note pointing to later integrated evidence |
