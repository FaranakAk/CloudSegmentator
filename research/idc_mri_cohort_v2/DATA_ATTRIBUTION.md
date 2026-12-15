# Data attribution and licences

This package contains **no images**. It does contain metadata derived from public data: DICOM attributes, identifiers, counts, classifications and hashes. That metadata stays under the terms of the data it came from. **The repository's Apache-2.0 licence covers the code only (see [Software licences](#software-licences)); it does not relicense any data or data-derived record.**

## 1. Which records carry which data terms

| Records | Derived from | Terms |
|---|---|---|
| Locked cohort: `05_cohort_selection/` (lock, manifests, technical and visual QC records, selection and replacement records, including the 6 rejected or superseded series) | 64 locked + 6 rejected or superseded series from 22 collections (the rejected series come from cptac_sar, tcga_kich and tcga_kirp, which are among the 22) | CC BY 3.0 or CC BY 4.0, per collection (§2) |
| Population-wide records: `02A_…`, `02B1a_…`, `02B1b_…`, `02B1c_…` (blinded package and returned answers), `03_…` (tables, frozen DICOMweb sample), `04_…` (sampling frame, tables), `01_…/evidence/idc_v25_collection_ids.tsv` | IDC v25 MRI metadata of all 72 collections in §2 | Each row keeps the terms of its own collection, including CC BY-NC 4.0 (§3) and NLM terms (§4) |
| Derived-object reference tables: `02A_…/supporting/mr_series_derived_object_references.parquet`, `derived_object_references_summary.csv` | IDC metadata of SEG, RTSTRUCT and other derived objects that reference MR series, from the collections in §2 and the IDC analysis results in §5 | Terms of each referencing collection or analysis result |
| Model training-data evidence: `01_model_characterization/` (summaries of dataset metadata, image-ID and split cross-links, findings with short quotations) | Published model papers, repositories and dataset records, cited in [sources.md](cohort_design_v2/01_model_characterization/sources.md) | §6 |

Records written for this study that contain no source data (reports, protocols, configuration, rules) carry no third-party data terms.

## 2. Source collections (IDC data release v25)

All 72 collections with MR series in IDC v25 are listed, because metadata from each of them appears in the population-wide records. In v25, each of these collections has one source DOI and one licence for its MR series. Licences are assigned per series in IDC; the licence and DOI of each locked series is also in the lock manifest (`license_short_name`, `source_DOI`).

Anyone who uses or redistributes these records must cite each source collection by its DOI and acknowledge IDC.

| Collection | MR series in IDC v25 | Locked volumes | Licence | Source DOI |
|---|---:|---:|---|---|
| acrin_6698 | 16,534 |  | CC BY 4.0 | [10.7937/tcia.kk02-6d95](https://doi.org/10.7937/tcia.kk02-6d95) |
| acrin_contralateral_breast_mr | 10,183 |  | CC BY 4.0 | [10.7937/q1ee-j082](https://doi.org/10.7937/q1ee-j082) |
| acrin_nsclc_fdg_pet | 70 |  | CC BY 3.0 | [10.7937/tcia.2019.30ilqfcl](https://doi.org/10.7937/tcia.2019.30ilqfcl) |
| advanced_mri_breast_lesions | 6,712 |  | CC BY 4.0 | [10.7937/c7x1-yn57](https://doi.org/10.7937/c7x1-yn57) |
| breast_mri_nact_pilot | 1,846 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.qhsyhjky](https://doi.org/10.7937/k9/tcia.2016.qhsyhjky) |
| cc_tumor_heterogeneity | 523 | 3 | CC BY 4.0 | [10.7937/erz5-qz59](https://doi.org/10.7937/erz5-qz59) |
| cmb_aml | 3 |  | CC BY 4.0 | [10.7937/pcte-6m66](https://doi.org/10.7937/pcte-6m66) |
| cmb_brca | 379 | 4 | CC BY 4.0 | [10.7937/dx22-8j71](https://doi.org/10.7937/dx22-8j71) |
| cmb_crc | 489 | 6 | CC BY 4.0 | [10.7937/djg7-gz87](https://doi.org/10.7937/djg7-gz87) |
| cmb_gec | 14 | 2 | CC BY 4.0 | [10.7937/e7kh-r486](https://doi.org/10.7937/e7kh-r486) |
| cmb_lca | 288 | 3 | CC BY 4.0 | [10.7937/3cx3-s132](https://doi.org/10.7937/3cx3-s132) |
| cmb_mel | 1 |  | CC BY 4.0 | [10.7937/gwsp-wh72](https://doi.org/10.7937/gwsp-wh72) |
| cmb_mml | 511 | 1 | CC BY 4.0 | [10.7937/szkb-sw39](https://doi.org/10.7937/szkb-sw39) |
| cmb_ov | 11 | 1 | CC BY 4.0 | [10.7937/4nx6-e061](https://doi.org/10.7937/4nx6-e061) |
| cmb_pca | 101 |  | CC BY 4.0 | [10.7937/25t7-6y12](https://doi.org/10.7937/25t7-6y12) |
| covid_19_ny_sbu | 48 | 1 | CC BY 4.0 | [10.7937/tcia.bbag-2923](https://doi.org/10.7937/tcia.bbag-2923) |
| cptac_ccrcc | 254 | 1 | CC BY 4.0 | [10.7937/k9/tcia.2018.oblamn27](https://doi.org/10.7937/k9/tcia.2018.oblamn27) |
| cptac_cm | 78 |  | CC BY 4.0 | [10.7937/k9/tcia.2018.odu24gze](https://doi.org/10.7937/k9/tcia.2018.odu24gze) |
| cptac_luad | 19 |  | CC BY 4.0 | [10.7937/k9/tcia.2018.pat12tbs](https://doi.org/10.7937/k9/tcia.2018.pat12tbs) |
| cptac_pda | 365 | 2 | CC BY 4.0 | [10.7937/k9/tcia.2018.sc20fo18](https://doi.org/10.7937/k9/tcia.2018.sc20fo18) |
| cptac_sar | 135 | 2 | CC BY 4.0 | [10.7937/tcia.2019.9bt23r95](https://doi.org/10.7937/tcia.2019.9bt23r95) |
| cptac_ucec | 1,056 | 4 | CC BY 4.0 | [10.7937/k9/tcia.2018.3r3juisw](https://doi.org/10.7937/k9/tcia.2018.3r3juisw) |
| duke_breast_cancer_mri | 5,034 |  | CC BY-NC 4.0 | [10.7937/tcia.e3sv-re93](https://doi.org/10.7937/tcia.e3sv-re93) |
| ea1141 | 5,627 |  | CC BY 4.0 | [10.7937/2bas-hr33](https://doi.org/10.7937/2bas-hr33) |
| eay131 | 1,100 | 2 | CC BY 4.0 | [10.7937/c5ke-yx42](https://doi.org/10.7937/c5ke-yx42) |
| gbm_dsc_mri_dro | 364 |  | CC BY 4.0 | [10.7937/tcia.2020.rmwvzwix](https://doi.org/10.7937/tcia.2020.rmwvzwix) |
| icdc_glioma | 650 |  | CC BY 4.0 | [10.7937/tcia.svqt-q016](https://doi.org/10.7937/tcia.svqt-q016) |
| ispy1 | 6,464 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.hdhpgjlk](https://doi.org/10.7937/k9/tcia.2016.hdhpgjlk) |
| ispy2 | 29,723 |  | CC BY 4.0 | [10.7937/tcia.d8z0-9t85](https://doi.org/10.7937/tcia.d8z0-9t85) |
| mouse_astrocytoma | 286 |  | CC BY 3.0 | [10.7937/k9tcia.2017.sgw7caqw](https://doi.org/10.7937/k9tcia.2017.sgw7caqw) |
| mouse_mammary | 205 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.9p42kse6](https://doi.org/10.7937/k9/tcia.2015.9p42kse6) |
| mri_dir | 48 |  | CC BY 4.0 | [10.7937/k9/tcia.2018.3f08iejt](https://doi.org/10.7937/k9/tcia.2018.3f08iejt) |
| nlm_visible_human_project | 24 |  | NLM Terms and Conditions (May 21, 2019) | [10.5281/zenodo.12690049](https://doi.org/10.5281/zenodo.12690049) |
| pdmr_292921_168_r | 142 |  | CC BY 4.0 | [10.7937/tcia.2020.pcak-8z10](https://doi.org/10.7937/tcia.2020.pcak-8z10) |
| pdmr_425362_245_t | 190 |  | CC BY 4.0 | [10.7937/tcia.2020.7yrs-7j97](https://doi.org/10.7937/tcia.2020.7yrs-7j97) |
| pdmr_521955_158_r4 | 244 |  | CC BY 4.0 | [10.7937/q37d-vh79](https://doi.org/10.7937/q37d-vh79) |
| pdmr_833975_119_r | 160 |  | CC BY 3.0 | [10.7937/tcia.0eck-c338](https://doi.org/10.7937/tcia.0eck-c338) |
| pdmr_997537_175_t | 104 |  | CC BY 4.0 | [10.7937/tcia.2020.bry9-4n29](https://doi.org/10.7937/tcia.2020.bry9-4n29) |
| pdmr_bl0293_f563 | 131 |  | CC BY 3.0 | [10.7937/tcia.2019.b6u7wmqw](https://doi.org/10.7937/tcia.2019.b6u7wmqw) |
| pdmr_texture_analysis | 1,028 |  | CC BY 4.0 | [10.7937/3kq0-yk19](https://doi.org/10.7937/3kq0-yk19) |
| prostate_3t | 64 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.qjtv5il5](https://doi.org/10.7937/k9/tcia.2015.qjtv5il5) |
| prostate_diagnosis | 368 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.foqeujvt](https://doi.org/10.7937/k9/tcia.2015.foqeujvt) |
| prostate_fused_mri_pathology | 324 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.tlpmr1am](https://doi.org/10.7937/k9/tcia.2016.tlpmr1am) |
| prostate_mri | 182 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.6046gudv](https://doi.org/10.7937/k9/tcia.2016.6046gudv) |
| prostate_mri_us_biopsy | 3,057 |  | CC BY 4.0 | [10.7937/tcia.2020.a61ioc1a](https://doi.org/10.7937/tcia.2020.a61ioc1a) |
| prostatex | 18,321 |  | CC BY 3.0 | [10.7937/k9tcia.2017.murs5cl](https://doi.org/10.7937/k9tcia.2017.murs5cl) |
| pseudo_phi_dicom_data | 10 |  | CC BY 4.0 | [10.7937/s17z-r072](https://doi.org/10.7937/s17z-r072) |
| qin_breast | 316 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.21juebh0](https://doi.org/10.7937/k9/tcia.2016.21juebh0) |
| qin_breast_02 | 235 |  | CC BY 4.0 | [10.7937/tcia.2019.4cfm06rr](https://doi.org/10.7937/tcia.2019.4cfm06rr) |
| qin_breast_dce_mri | 632 |  | CC BY 3.0 | [10.7937/k9/tcia.2014.a2n1ixox](https://doi.org/10.7937/k9/tcia.2014.a2n1ixox) |
| qin_prostate_repeatability | 150 |  | CC BY 4.0 | [10.7937/k9/tcia.2018.mr1ckgnd](https://doi.org/10.7937/k9/tcia.2018.mr1ckgnd) |
| qin_sarcoma | 2,168 |  | CC BY 4.0 | [10.7937/k9/tcia.2016.fxl9sess](https://doi.org/10.7937/k9/tcia.2016.fxl9sess) |
| remind | 670 |  | CC BY 4.0 | [10.7937/3rag-d070](https://doi.org/10.7937/3rag-d070) |
| rider_breast_mri | 40 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.h1sxnuxl](https://doi.org/10.7937/k9/tcia.2015.h1sxnuxl) |
| rider_phantom_mri | 45 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.mi4qddhu](https://doi.org/10.7937/k9/tcia.2015.mi4qddhu) |
| soft_tissue_sarcoma | 204 |  | CC BY 3.0 | [10.7937/k9/tcia.2015.7go2gsks](https://doi.org/10.7937/k9/tcia.2015.7go2gsks) |
| tcga_blca | 287 | 7 | CC BY 3.0 | [10.7937/k9/tcia.2016.8lng8xdr](https://doi.org/10.7937/k9/tcia.2016.8lng8xdr) |
| tcga_brca | 1,858 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.ab2nazrp](https://doi.org/10.7937/k9/tcia.2016.ab2nazrp) |
| tcga_cesc | 488 | 5 | CC BY 3.0 | [10.7937/k9/tcia.2016.sq4m8yp4](https://doi.org/10.7937/k9/tcia.2016.sq4m8yp4) |
| tcga_kich | 40 | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.yu3rbczn](https://doi.org/10.7937/k9/tcia.2016.yu3rbczn) |
| tcga_kirc | 914 | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.v6pbvtdr](https://doi.org/10.7937/k9/tcia.2016.v6pbvtdr) |
| tcga_kirp | 260 | 3 | CC BY 3.0 | [10.7937/k9/tcia.2016.acwogbef](https://doi.org/10.7937/k9/tcia.2016.acwogbef) |
| tcga_lihc | 910 | 2 | CC BY 3.0 | [10.7937/k9/tcia.2016.immqw8uq](https://doi.org/10.7937/k9/tcia.2016.immqw8uq) |
| tcga_ov | 23 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.ndo1mdfq](https://doi.org/10.7937/k9/tcia.2016.ndo1mdfq) |
| tcga_prad | 174 | 4 | CC BY 3.0 | [10.7937/k9/tcia.2016.yxoglm4y](https://doi.org/10.7937/k9/tcia.2016.yxoglm4y) |
| tcga_read | 27 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.f7ppnpnu](https://doi.org/10.7937/k9/tcia.2016.f7ppnpnu) |
| tcga_sarc | 20 |  | CC BY 3.0 | [10.7937/k9/tcia.2016.cx6ylsux](https://doi.org/10.7937/k9/tcia.2016.cx6ylsux) |
| tcga_ucec | 108 | 4 | CC BY 3.0 | [10.7937/k9/tcia.2016.gkj0zwac](https://doi.org/10.7937/k9/tcia.2016.gkj0zwac) |
| upenn_gbm | 3,680 |  | CC BY 4.0 | [10.7937/tcia.709x-dn49](https://doi.org/10.7937/tcia.709x-dn49) |
| varepop_apollo | 108 | 3 | CC BY 4.0 | [10.7937/ghkn-md15](https://doi.org/10.7937/ghkn-md15) |
| vestibular_schwannoma_mc_rc | 487 |  | CC BY 4.0 | [10.7937/hrzh-2n82](https://doi.org/10.7937/hrzh-2n82) |
| vestibular_schwannoma_seg | 484 |  | CC BY 4.0 | [10.7937/tcia.9ytj-5q73](https://doi.org/10.7937/tcia.9ytj-5q73) |

The 72 collections hold 127,798 MR series in this table: 41 under CC BY 4.0, 29 under CC BY 3.0, one under CC BY-NC 4.0 and one under NLM terms. The 22 locked collections are all CC BY 3.0 or CC BY 4.0.

## 3. Non-commercial data: duke_breast_cancer_mri

`duke_breast_cancer_mri` (DOI [10.7937/tcia.e3sv-re93](https://doi.org/10.7937/tcia.e3sv-re93)) is licensed under **CC BY-NC 4.0** ([licence text](https://creativecommons.org/licenses/by-nc/4.0/)). Its metadata appears only in the population-wide records; none of its series is in the cohort. Those rows may be reused **for non-commercial purposes only**, with attribution to the collection. They are not covered by Apache-2.0. Anyone who needs the records for commercial use must remove the rows with `collection_id = duke_breast_cancer_mri`.

## 4. National Library of Medicine data: nlm_visible_human_project

`nlm_visible_human_project` is distributed under the *National Library of Medicine Terms and Conditions; May 21, 2019*. IDC lists its source DOI as [10.5281/zenodo.12690049](https://doi.org/10.5281/zenodo.12690049). That Zenodo record may display a newer version DOI; the DOI is cited here as IDC v25 lists it.

Its metadata appears only in the population-wide records; none of its series is in the cohort.

- **Courtesy of the U.S. National Library of Medicine.**
- NLM does not endorse this package, its authors or its results.
- These records are a snapshot of IDC v25 metadata. They may not reflect the most current or accurate NLM data.

## 5. IDC analysis results named in the derived-object reference tables

These IDC analysis results reference MR series of the collections in §2. Only their names, counts and reference metadata appear here, no annotations.

| Analysis result | Licence | Source DOI |
|---|---|---|
| bamf_aimi_annotations | CC BY 4.0 | [10.5281/zenodo.8345959](https://doi.org/10.5281/zenodo.8345959) |
| cptac_ccrcc_tumor_annotations | CC BY 4.0 | [10.7937/skq4-qx48](https://doi.org/10.7937/skq4-qx48) |
| cptac_pda_tumor_annotations | CC BY 4.0 | [10.7937/bw9v-bx61](https://doi.org/10.7937/bw9v-bx61) |
| cptac_ucec_tumor_annotations | CC BY 4.0 | [10.7937/89m3-kq43](https://doi.org/10.7937/89m3-kq43) |
| eay131_tumor_annotations | CC BY 4.0 | [10.7937/q9rn-m510](https://doi.org/10.7937/q9rn-m510) |
| prostate_mri_us_biopsy_dicom_annotations | CC BY 4.0 | [10.5281/zenodo.10069910](https://doi.org/10.5281/zenodo.10069910) |
| prostatex_seg_hires | CC BY 3.0 | [10.7937/tcia.2019.deg7zg1u](https://doi.org/10.7937/tcia.2019.deg7zg1u) |
| prostatex_seg_zones | CC BY 3.0 | [10.7937/tcia.nbb4-4655](https://doi.org/10.7937/tcia.nbb4-4655) |

Derived objects stored inside a collection (for example its own SEG or RTSTRUCT series) carry that collection's licence in §2.

## 6. Model training-data evidence

`01_model_characterization/` holds the study's summaries of public model and dataset documentation. It cites every source in [sources.md](cohort_design_v2/01_model_characterization/sources.md) and quotes only short passages. **The raw source captures (papers, repository files, dataset metadata files) are not redistributed** (253 files; see [PACKAGE_CONTENTS.md](PACKAGE_CONTENTS.md)).

Some evidence files summarize or cross-link dataset metadata:
- `totalsegmentator_mri_*meta_summary.md`, `idc_sourced_training_union*` and `impactseg_tsmri_crosslink*` are derived from the TotalSegmentator MRI dataset `meta.csv` (Zenodo records 11367005 and 14710732, licensed CC BY-NC-SA 2.0; record 22688334, CC BY 4.0) and from the IMPACT-Seg fold split files (GitHub repository HEMONCedric/IMPACTSeg, Apache-2.0). These derived records keep the source terms: attribution to the TotalSegmentator MRI dataset, non-commercial use, and the same licence for adaptations of the CC BY-NC-SA 2.0 material.
- The model publications and repositories are cited in sources.md. Cite them when you use the findings.

## 7. Acknowledging IDC

Fedorov A, et al. National Cancer Institute Imaging Data Commons: Toward Transparency, Reproducibility, and Scalability in Imaging Artificial Intelligence. *RadioGraphics* 43(12), 2023. https://doi.org/10.1148/rg.230180

Full citations for any selection can be generated with idc-index: `IDCClient().citations_from_selection(seriesInstanceUID=[...])`, for example with the 64 locked SeriesInstanceUIDs.

## Software licences

Software licences are separate from the data terms above.

| Software | Licence |
|---|---|
| Scripts and tools in this package, and the CloudSegmentator repository | Apache-2.0 (`LICENSE` at the repository root) |
| idc-index, idc-index-data (installed from PyPI, not redistributed) | MIT |
| TotalSegmentator, MRSegmentator, VIBESegmentator / TPTBox, IMPACT-Seg / KonfAI | Their own licences, as recorded in `01_model_characterization/`. This package only pins their versions; it contains no model code or weights. Some model weights have their own terms (for example, licensed TotalSegmentator tasks) |
| Other Python packages in `environment/` | Their own licences; only version pins are included |
