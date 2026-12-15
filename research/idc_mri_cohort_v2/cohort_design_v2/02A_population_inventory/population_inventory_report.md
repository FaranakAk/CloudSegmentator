# Step 2A: IDC MRI population inventory and metadata availability

**Data release:** NCI Imaging Data Commons **v25**, `idc-index-data` **25.1.1**
**Software:** `idc-index` 0.13.7, IDC MCP server api 3.0.0b8, build 3c755f1
**Date:** 2026-12-11; revised 2026-12-14 after scientific review (§9)
**Scope:** this is a descriptive inventory only. No eligibility criteria, exclusions, case selection, sampling strata, custom anatomy or sequence classification, custom geometry validation, image download or inference.

---

## 0. Summary

1. **Population.**
   - `Modality = 'MR'` gives **127,798 series** in **16,858 studies** across **72 collections**, holding **15,232,506 instances** and **4.83 TB** (decimal; 4.39 TiB).
   - Patients:
     - **8,264** when identity is collection-scoped, i.e. `(collection_id, PatientID)`.
     - **8,175** when counted by distinct raw PatientID. IDC's own `build_cohort` reports this figure.
     - The difference comes from **89 PatientIDs that occur in two collections each**. These are two counting conventions, not bounds on the number of unique individuals (§2.4).
   - No series was lost or duplicated in the four-table join. All 74 comparison checks against the independent MCP queries match (§1.5).
2. **The population is highly concentrated.**
   - The 8 largest collections hold **77%** of series, and the top 3 hold 51% (fig02).
   - Collections labelled Breast hold 67.0% of series (85,583) and those labelled Prostate 17.8% (22,741) (§2.7). ISPY2 alone is 23.3%.
   - Non-human data make up 2.8% of series (3,597): mouse 2,490, canine 650, and phantoms 457.
3. **Object types.**
   - **MR Image Storage: 126,106 series (98.7%).**
   - **Raw Data Storage: 999 (0.8%).** These are single-instance objects, all from 7 mouse PDMR collections.
   - **Secondary Capture: 693 (0.5%).**
   - **No series is reported as Enhanced (multi-frame) MR** in the series-level index. Absence at instance level was not verified.
   - **No MR series carries an `analysis_result_id`**, so none is associated with an IDC analysis result. This does not establish that the images are DICOM ORIGINAL. Separately, 12,178 MR series are referenced by DICOM SEG objects and 1,056 by RTSTRUCT objects; some belong to analysis results such as BAMF AIMI.
4. **The 18 TotalSegmentator-MRI v2 source collections** contain **4,902 series (3.8%)** and **326 patients**: 4,390 series in 15 collections with a documented mapping, and 512 in three with an inferred mapping. Collection membership is descriptive only: it does not establish that any series was used in training.
5. **Metadata availability ranges from complete to sparse.**
   - Identifiers, SOP class, instance counts, in-plane spacing, matrix, ScanningSequence, SequenceVariant, echo time, repetition time and field strength are present in **97–100%** of series.
   - `BodyPartExamined` is present in 66.8%, `PatientAge` in 53.4%, `SequenceName` in 51.4%, `ReceiveCoilName` in 54.2% and `InversionTime` in 32.7%. A contrast record exists for 38.0% of series, and a non-empty `ContrastBolusAgent` for 31.9%.
   - Several fully populated fields contain **unit or encoding inconsistencies**:
     - `MagneticFieldStrength` = 15000 in 9,430 series (hypothesis: gauss);
     - `ImagingFrequency` above 10⁶ in 8,061 of those series (unit unverified);
     - `InversionTime` = 0 in 15,963 series;
     - `PatientAge` = "000Y" in 1,192 series.
   - Contrast records include explicit **negative** values ("NONE", "No"), so **a record does not mean contrast enhancement, and its absence does not mean no contrast**.
6. **Geometry** (IDC `volume_geometry_index`, used as provided; status shares are of all 127,798 series):
   - **76.1% pass every check** (`regularly_spaced_3d_volume` TRUE).
   - **21.3% fail ≥1 check.**
   - **0.6% are indeterminate** (NULL): 742 of the 743 are single-instance series.
   - **2.0% have no geometry record**: Raw Data, most Secondary Capture, and 888 MR Image Storage series, mostly MIP or subtraction reconstructions according to their SeriesDescription.
   - The commonest failure pattern is **duplicate slice positions plus non-uniform spacing (59.5% of failures)**. One hypothesis is several volumes stored in one series (C10); this was not verified. It is not by itself a sign of an unusable series.
   - **Orientation, origin and slice spacing exist only for passing series**, so they are unavailable for **23.9%** of the population (30,556 series). For failing series these columns hold empty arrays (documented as NULL). `obliquity_degrees` is filled for every record.
   - Failure rate is 24.7% in Breast-labelled collections and 14.4% in the remainder, but the gap comes from the Prostate-labelled collections (§4.4).
7. **Main questions for Step 2B:**
   - SOP-class and derived-image typing;
   - structure of multi-volume series;
   - acquisition plane, using orientation values where they exist and instance-level metadata where they do not;
   - harmonizing units and vocabularies;
   - anatomy and sequence interpretation from partly free-text metadata;
   - contrast-state interpretation;
   - subject identity across collections.

   Details are in §8.

---

## 1. Methodology

### 1.1 Infrastructure

| Component | Version / identity | Use |
|---|---|---|
| `imaging-data-commons` skill | 1.9.0 (targets idc-index ≥ 0.13.0) | Access-path routing and reference guides (index tables, MCP, DICOMweb, BigQuery) |
| Environment | `.venvs/cohortchar-idc25` (CPython 3.12.10), new and dedicated | Records in `environment/cohortchar-idc25/` (README, logs, `pip_freeze.txt`). Model environments were not touched |
| `idc-index` / `idc-index-data` | **0.13.7 / 25.1.1**; duckdb 1.5.6, pyarrow 26.0.1, pandas 3.1.2 | Full-population extraction and analysis |
| IDC MCP server | v25 / 25.1.1 / api 3.0.0b8 / build 3c755f1 | Schema definitions; independent verification of totals |

**Release check (version mismatch, now resolved).**
- The skill's recommended `idc-index==0.13.0` pins `idc-index-data==25.0.0`. That index reports "v25" but **is not identical to the served 25.1.1 release**:
  - it has 128,143 MR series in 73 collections, against 127,798 in 72;
  - its `volume_geometry_index` lacks `origin_patient`, `ImageOrientationPatient` and `slice_spacing_mm`.
- I therefore installed `idc-index` 0.13.7, the first release pinning 25.1.1 (checked from the wheel metadata of 0.13.1 to 0.13.7).
- No deliverable uses 25.0.0. Within one IDC major release, the patch level of `idc-index-data` can change both the population and the schema. Future steps should pin `25.1.1`, not just "v25".

### 1.2 Population extraction (`scripts/01_extract_population.py`, `queries/01_mri_population.sql`)

**Filter.** The population filter is `index.Modality = 'MR'` and nothing else.
- No filter is applied to `analysis_result_id`, SOP class, geometry, anatomy or acquisition parameters.

**Joins.** `index` is LEFT JOINed to `mr_index`, `volume_geometry_index` and `contrast_index` on `SeriesInstanceUID`.
- **Pre-join checks** (`validation/join_validation.csv`, 25 checks, all pass):
  - each side table is unique and non-null on the key, so every join is at most 1:1;
  - every side-table row exists in `index`;
  - no column names collide across the joined tables.
- **Post-join checks:**
  - 127,798 rows, the same as the MR series in `index`;
  - 0 lost, 0 duplicated, 0 non-MR rows;
  - the flags `has_*_record` equal the side-table row counts;
  - the count agrees between `client.sql_query()` and the raw `idc_index.parquet`.
- **Access path.** I used the same in-memory tables `idc-index` exposes to `sql_query()`, registered in DuckDB and returned as Arrow, so that list types are kept.
  - `idc-index` modifies two columns after loading: it re-derives `crdc_series_uuid` and casts `series_size_MB` to float.

**Kept as raw values:**
- all 31 `index` columns, 21 `mr_index` columns, 13 `volume_geometry_index` columns and 3 `contrast_index` columns;
- the array-valued attributes `ScanningSequence`, `SequenceVariant`, `EchoTime`, `DiffusionBValue`, `ContrastBolus*`, `ImageOrientationPatient` and `origin_patient`;
- all 8 individual geometry checks plus the combined flag.

**Added columns (5):**
- three `has_*_record` flags, which separate "no record" from "value missing";
- `c1_ts_mri_v2_source_collection` and `c1_mapping_basis`, from `reference/ts_mri_v2_source_collections.csv`, which takes the 18 collections from Step 1 (`totalsegmentator_mri_findings.md` §8.2). Fifteen mappings are DOCUMENTED. Three are INFERENCE: soft_tissue_sarcoma, tcga_kirp and covid_19_ny_sbu.

**Output and provenance:**
- `idc_mri_population.parquet`: 127,798 × 73, zstd.
  - SHA-256 `329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b`.
  - A full re-run of the pipeline reproduced it byte for byte.
- Source-file SHA-256 hashes, the query hash and package versions are in `provenance/extraction_provenance.json`.
- Column-to-source mapping: `provenance/population_data_dictionary.csv`. Schemas of all tables used: `provenance/table_schemas.csv`.

### 1.3 Characterization (`scripts/02_characterize_population.py`)

**Availability definition.** For every attribute I separate:
- (a) **no record in the side table** (`n_no_index_record`);
- (b) **record present, value NULL**;
- (c) **record present, value empty**: an empty or whitespace string, NaN, an empty array, or an array containing only nulls or empty strings;
- (d) **value available**.

Distinct-value counts and the top 10 raw values are reported. For numeric attributes I add minimum, 1st percentile, median, 99th percentile, maximum, the number of zeros and the number of negatives.

**Size units.** IDC computes `series_size_MB` as the sum of instance sizes in bytes / 1,000,000 (`idc_index.sql` in `idc-index-data` 25.1.1). All sizes here are therefore decimal: 1 GB = 1,000 MB and 1 TB = 1,000,000 MB.

**Patient identity.** The patient key is `(collection_id, PatientID)`, because `index` defines PatientID only within a collection.

**Derived objects.** Associations with derived objects come from `seg_index.segmented_SeriesInstanceUID` and `rtstruct_index.referenced_SeriesInstanceUID`.

### 1.4 Figures (`scripts/03_make_figures.py`)

Nine figures, each as 300-dpi PNG and SVG, all drawn from the CSV tables, which act as their table view. The categorical palette was checked with the dataviz validator (colour-vision-deficiency separation PASS). Each figure carries its caveats on the image.

### 1.5 Independent verification (`scripts/04_compare_with_mcp.py`)

The MCP queries in `queries/mcp_verification_queries.sql` were run on the hosted server, and their responses are in `validation/mcp_verification_responses.json`. They are compared with the local outputs in `validation/mcp_vs_local_comparison.csv`: **74 of 74 comparison checks match**. They cover:
- release version (2 checks);
- `build_cohort` counts, which use a different code path from SQL (5);
- 29 totals: population size, SOP classes, record counts, geometry status, each check's failures, and several availability counts;
- geometry array encodings (24);
- hierarchy quantiles (9);
- cross-collection PatientIDs and the training-source contribution (3);
- the set of collection IDs, and one grouped check of 288 collection-level values (72 collections × 4 counts) (2).

The tumour-location tables (§2.7, §4.4) are checked separately by `scripts/05_tumor_location_summaries.py`: 16 of 16 checks pass (`validation/tumor_location_checks.csv`), including the three counts from the independent review and an MCP query of 29 labels × 7 counts.

Internal consistency checks are in `validation/geometry_and_identity_consistency_checks.csv`, all passing:
- the combined geometry flag agrees with the individual checks;
- geometry values are present only for passing series;
- PatientID case or whitespace normalization changes no counts;
- no StudyInstanceUID spans more than one patient or collection.

---

## 2. The MRI source population

### 2.1 Totals (`population_hierarchy_summary.csv`)

| Scope | Series | Studies | Patients (collection-scoped) | Distinct PatientID | Collections | Instances | TB |
|---|---|---|---|---|---|---|---|
| All MR | 127,798 | 16,858 | 8,264 | 8,175 | 72 | 15,232,506 | 4.83 |
| Species = Human | 124,201 | 15,539 | 7,807 | 7,749 | 59 | 15,060,988 | 4.78 |
| 18 TS-MRI v2 source collections | 4,902 | 500 | 326 | – | 18 | – | – |

- Species comes from `collections_index.species`. It is a collection-level label: for example, `pseudo_phi_dicom_data` is labelled Human.
- The phantom collections are `gbm_dsc_mri_dro`, `mri_dir` and `rider_phantom_mri`.

### 2.2 Hierarchy (fig03)

| Distribution | n | Median | IQR | p90 | p95 | p99 | Max |
|---|---|---|---|---|---|---|---|
| Series per patient | 8,264 | 8 | 5–17 | 48 | 54 | 68 | 244 |
| Studies per patient | 8,264 | 1 | 1–3 | 4 | 5 | 6 | 24 |
| Series per study | 16,858 | 5 | 2–11 | 15 | 17 | 53 | 116 |
| Instances per series | 127,798 | 63 | 24–136 | 198 | 560 | 992 | 3,720 |

- Longitudinal designs (ISPY1/2, ACRIN-6698, UPENN-GBM, vestibular schwannoma MC-RC) give many studies per patient.
- Collections such as QIN-SARCOMA (median 60 series per study) and PROSTATEx (53) have many series per study.
- The patient–series structure is very uneven across collections. Any per-series quantity will be weighted by a few patient-dense collections.

### 2.3 Collections (`collection_summary.csv`, fig01, fig02)

- The 8 largest collections hold 77.2% of series: `ispy2` 23.3%, `prostatex` 14.3%, `acrin_6698` 12.9%, `acrin_contralateral_breast_mr` 8.0%, `advanced_mri_breast_lesions` 5.3%, `ispy1` 5.1%, `ea1141` 4.4% and `duke_breast_cancer_mri` 3.9%.
- Seven of those eight are labelled Breast (all except `prostatex`).
- Storage is even more concentrated than series (fig02).
- Patient counts are less concentrated than series counts.
- The median collection has 273 series, and 18 collections have fewer than 100.

### 2.4 PatientID namespace and identity (`supporting/patientid_*`)

**What the data show:**
- No PatientID collides after case or whitespace normalization.
- No StudyInstanceUID spans more than one patient or collection.
- **89 PatientIDs occur in exactly two collections**, in four collection pairs:

| Collection pair | Shared IDs | Evidence in index metadata |
|---|---|---|
| vestibular_schwannoma_mc_rc / vestibular_schwannoma_seg | 58 (`VS-SEG-*`) | PatientSex consistent for 58/58. StudyDates differ (1 of 58 shares one), which fits independent date shifting. `PatientAge` is "000Y" in MC-RC |
| pdmr_521955_158_r4, pdmr_833975_119_r, pdmr_997537_175_t / pdmr_texture_analysis | 31 (mouse IDs) | All share at least one StudyDate. Hypothesis: the same animals re-released in a derived collection |

**Interpretation:**
- Two counting conventions are kept: **8,264** `(collection_id, PatientID)` keys and **8,175** distinct PatientIDs. **Neither counts unique biological subjects, and together they do not bound that number.**
- The shared IDs may be the same subjects appearing in a derived or follow-up collection. This is a hypothesis and was not verified.
- **Unresolved:** subjects may also be duplicated across collections *under different PatientIDs*. For example, all 16,534 `acrin_6698` series have StudyDescriptions referring to "ISPY2" (ACRIN 6698 was conducted within I-SPY 2). The index cannot establish or rule out such overlap. No matching was attempted.
- **Patient counts here are therefore counts of `(collection_id, PatientID)` keys, not verified individuals.**

### 2.5 SOP classes and analysis-result association (`sop_class_summary.csv`, fig04, `supporting/derived_object_references_summary.csv`)

| SOP class | Series | % | Patients | Notes |
|---|---|---|---|---|
| MR Image Storage | 126,106 | 98.68 | 8,264 | All have an `mr_index` record. 125,218 have geometry records |
| Raw Data Storage | 999 | 0.78 | 298 | Single-instance objects in 7 mouse PDMR collections. No `mr_index` or geometry records. `PhotometricInterpretation` is NULL |
| Secondary Capture Image Storage | 693 | 0.54 | 662 | Most have no geometry or MR records (one mixed-SOP series has both). Descriptions include CAD, processed and "DERIVED MOCO" images. 643 have contrast records |

- **No Enhanced MR Image Storage (multi-frame) series is reported in the v25 series-level index**, for any modality.
  - The index holds one SOP class per series (ANY_VALUE), and at least one series here mixes SOP classes. Absence at instance level is therefore not established.
  - Supporting evidence: IDC's `idc_index.sql` raises an error for SOP classes it does not map, and Enhanced MR is not among the mapped classes. This suggests, but does not verify, that none was present.
- **`analysis_result_id` is NULL for all 127,798 series**: no MR series is associated with an IDC analysis result.
  - IDC's own comment calls such series "original data", meaning data deposited with a collection rather than in an analysis result.
  - **This does not establish that DICOM ImageType is ORIGINAL.** Derived images (MIP, subtraction, processed) can sit in these series, and SeriesDescriptions suggest that some do. ImageType is not indexed.
- MR series are nonetheless **targets of derived annotations**:
  - **12,178 MR series are referenced by SEG.** Sources include ISPY1/2 and ACRIN-6698 semi-automatic SEGs, BAMF AIMI automatic SEGs (UPENN-GBM, PROSTATE-MRI-US-Biopsy, Duke, PROSTATEx, TCGA-LIHC), and PROSTATEx zone and high-resolution SEGs.
  - **1,056 MR series are referenced by RTSTRUCT.** These include Vestibular-Schwannoma-SEG, the CPTAC tumour annotations and Soft-tissue-Sarcoma.
  - These are mostly lesion or organ annotations of unknown definition. They are recorded only for later consideration, not interpreted.

### 2.6 Training-source collections (`supporting/ts_mri_v2_source_collections_contribution.csv`)

- All 18 collections contain MR series.
- **Together they hold 4,902 series (3.84%), 500 studies and 326 patients:**

| Mapping from citation to IDC collection | Collections | Series | Studies | Patients |
|---|---|---|---|---|
| Documented | 15 | 4,390 | 374 | 254 |
| Inferred (`soft_tissue_sarcoma` 204 series, `tcga_kirp` 260, `covid_19_ny_sbu` 48) | 3 | 512 | 126 | 72 |
| Total | 18 | 4,902 | 500 | 326 |

- The largest are `tcga_kirc` (914 series), `tcga_lihc` (910), `cmb_mml` (511) and `cmb_crc` (489). The smallest is `pseudo_phi_dicom_data` (10).
- They are mostly abdominal and pelvic oncology collections: TCGA/CPTAC kidney, liver, bladder, pancreas and sarcoma, plus the CMB collections.
- None is among the 16 largest collections by series count.
- Step 1 found a **documented training case-ID union of 122** IDC-sourced dataset images, used in training by TotalSegmentator MRI v2 (111) or IMPACT-Seg (95), with 84 in both.
  - These are dataset case IDs, not SeriesInstanceUIDs. **The figure is not an upper bound on overlap** between the training data and IDC.
  - Collection membership shows only where documented training images came from (C1 is descriptive).

### 2.7 Collection-level tumour location (`supporting/tumor_location_summary.csv`)

Series and patients are grouped by the exact `collections_index.tumor_locations` string. There are 29 labels, and every collection has one. The 12 largest are shown; the CSV has all 29 and the collections behind each.

| `tumor_locations` (exact label) | Collections | Series | % | Patients (collection-scoped) | % |
|---|---|---|---|---|---|
| Breast | 14 | 85,583 | 66.97 | 4,653 | 56.30 |
| Prostate | 9 | 22,741 | 17.79 | 1,430 | 17.30 |
| Brain | 5 | 5,685 | 4.45 | 1,149 | 13.90 |
| breast, calf, chest, elbow, knee, leg, shoulder, thigh | 1 | 2,168 | 1.70 | 15 | 0.18 |
| Kidney | 4 | 1,468 | 1.15 | 96 | 1.16 |
| Uterus | 2 | 1,164 | 0.91 | 44 | 0.53 |
| Various | 3 | 1,111 | 0.87 | 111 | 1.34 |
| Arm, Bladder, Buttock, Colon, Liver, Myometrium, Pancreas, Rectum, Shoulder, Scapula | 1 | 1,028 | 0.80 | 175 | 2.12 |
| Cervix | 2 | 1,011 | 0.79 | 77 | 0.93 |
| Abdomen | 5 | 941 | 0.74 | 112 | 1.36 |
| Head | 2 | 936 | 0.73 | 105 | 1.27 |
| Liver | 1 | 910 | 0.71 | 40 | 0.48 |
| 17 other labels | 23 | 3,052 | 2.39 | 257 | 3.11 |
| **All** | **72** | **127,798** | **100** | **8,264** | **100** |

**Interpretation:**
- Breast- and Prostate-labelled collections together hold 84.8% of series and 73.6% of patients. Unweighted summaries of this population mainly describe those two groups.
- The imbalance depends on the unit. Brain-labelled collections hold 4.4% of series but 13.9% of patients, because they have fewer series per patient.
- Labels for abdominal and pelvic organs other than the prostate each hold about 1% of series or less.
- **These are collection labels, not verified series-level anatomy.** They describe tumour site, not the field of view. They mix organs, regions and multi-site strings, and include "Various" and "Not Applicable".
- Labels are used exactly as stored. `qin_sarcoma`, whose label lists "breast" among eight sites, is therefore not counted under Breast.
- The labels include non-human collections.

---

## 3. Metadata availability (`metadata_availability.csv`, fig05, fig06, `supporting/metadata_availability_by_*`, `supporting/value_distributions.csv`)

**Reading the columns.**
- "No record" is a property of the index. It applies to `mr_index`, which covers MR Image Storage only, so 1,691 Raw and SC series have no record.
- It also applies to `volume_geometry_index` (2,579 series without a record) and `contrast_index` (79,266).
- "Available" means present and non-empty. **It does not mean correct.**

### 3.1 By candidate characteristic (Step 1, C1–C18) and hierarchy (H)

| C | Attribute(s) [table] | % available | Distinct values | Key raw-value observations and interpretation limits |
|---|---|---|---|---|
| H | collection_id, PatientID, StudyInstanceUID, SeriesInstanceUID [index] | 100 | 72 / 8,175 / 16,858 / 127,798 | PatientID is collection-scoped (§2.4) |
| H | StudyDate 99.998; SeriesDate 96.9; SeriesNumber 99.995 [index] | | | Dates are de-identified and shifted per collection, with placeholder-like dates such as 1959-12-31 (7,949 series) and 1990-01-01 (5,044). **Not usable for chronology across collections** |
| C1 | collection_id + reference list | 100 | 18 of 72 flagged | Descriptive only |
| C2 | BodyPartExamined [index] | **66.8** | 41 | BREAST 47,988 and PROSTATE 20,717 dominate. ABDOMEN 3,337, PELVIS 3,231, and organ-level terms (KIDNEY, LIVER, CERVIX…). 42,417 series are NULL. Mixed granularity (organ vs region). PHANTOM, UNKNOWN and OTHER appear |
| C2 | StudyDescription 99.5; SeriesDescription 98.7 [index] | | 1,088 / 8,738 | Free text in several languages (e.g. Dutch "MR prostaat kanker detectie") and in vendor or protocol vocabularies |
| C2/C16 | origin_patient [vg] | 76.1 | – | Only for regularly spaced volumes. Together with spacing and dimensions this could give spatial extent, but not for the 23.9% of series that fail, are indeterminate or have no record |
| C3 | ImageOrientationPatient [vg] | **76.1** | 4,613 | Only for passing series: 27,977 records hold empty arrays, and 2,579 series have no record. Many near-identical values differ only by floating-point noise (e.g. 2.05e−10 terms) |
| C3/C11 | obliquity_degrees [vg] | 98.0 | 1,891 | 0° for 75% of records. Of passing series, 23.3% are oblique by more than 1°. Filled for failing series too, where its meaning is uncertain if orientation is not single |
| C4 | MRAcquisitionType [mr] | 97.0 | 2 | 3D 81,834; 2D 42,188 |
| C4 | SliceThickness [mr] | 98.5 | 437 | Median 3 mm. Maximum 819.2 mm, which is implausible. Representative value from one instance (ANY_VALUE) |
| C4/C18 | slice_spacing_mm [vg] | 76.1 | 13,328 | Regularly spaced volumes only. Median 2.5 mm, range 0.2–140 mm. **SpacingBetweenSlices is not indexed** |
| C5/C18 | PixelSpacing row/col, Rows, Columns [mr] | 98.7 | 1,793 / 297 | Median 0.78 mm, range 0.06–7.8 mm. Matrix 48–1,680 |
| C6 | ScanningSequence; SequenceVariant [mr] | 98.6 | 22 / 38 | GR 72,353; SE 22,329; **RM ("research mode") 16,816 alone, 17,585 including combinations**, which carries no physics information; EP, EP\SE and IR variants. 40/41 series have empty arrays |
| C6/C7 | SequenceName [mr] | **51.4** | 570 | Vendor-specific (e.g. `*fl3d1`, `*tfl3d1_16`, `efgre3d`, `*ep_b0_800`, `fl3_we3`). The main structured hint for Dixon, water excitation or diffusion, but missing for about half the series |
| C6 | EchoTime (array) [mr] | 97.9 | 4,063 | 865 series contain several distinct TEs |
| C6 | RepetitionTime, FlipAngle, EchoTrainLength, PixelBandwidth [mr] | 97.9 / 97.7 / 97.6 / 94.9 | | **EchoTrainLength = 0 in 12,078 series. RepetitionTime = −1 once.** TR ranges up to 131,928 (units uncertain) |
| C6 | InversionTime [mr] | 32.7 | 158 | **0 in 15,963 series.** The index says this field is populated only for IR sequences, but zero values occur widely: presence ≠ IR, and absence ≠ non-IR |
| C6/C10 | DiffusionBValue (array) [mr] | 5.8 | 48 | Empty array for 118,681 series. 1,477 series contain several distinct b-values. **Private vendor b-value tags are not indexed**, so absence does not mean non-DWI |
| C10 | NumberOfTemporalPositions [mr] | 27.3 | 35 | Values greater than 1 in 28,471 series, which suggests but does not verify multiple time points. Absence does not mean static |
| C6 | ImagedNucleus [mr] | 97.0 | 4 | "1H" 114,515; "H1" 9,410; "H" 19; **"SPECT" 2** (encoding error) |
| C7 | ImageType, ScanOptions | **not indexed** | – | Dixon component, fat saturation, DERIVED, LOCALIZER: see §5 |
| C8 | ContrastBolusAgent / Ingredient / Route [contrast] | **31.9 / 1.8 / 18.1** | 723 / 2 / 2 | Records exist for 48,532 series (38.0%). Values are free text ("dotarem", "Yes GAD", "20CC OMNISCAN", "APPLIED", "with contrast"). **About 830 explicit negatives** ("NONE", "No", "No Gd(DTPA)"). 643 of 693 SC series have records. **Missing contrast metadata is not evidence of non-contrast imaging** |
| C9 | SOPClassUID [index] | 100 | 3 | §2.5 |
| C11 | 8 geometry checks + combined flag [vg] | 98.0 records | | §4 |
| C12 | MagneticFieldStrength [mr] | 97.8 | 14 | 1.5 T: 59,631; 3.0 T: 49,816; **15000: 9,430** (hypothesis: gauss, i.e. 1.5 T; acrin_contralateral_breast_mr 4,908, ispy1 2,212, breast_mri_nact_pilot 1,846, tcga_kirc 216, …); variants 1.494, 1.493806…; **0 in 97**. Above 0 and below 1 T: 120 series |
| C12 | ImagingFrequency [mr] | 97.4 | 23,943 | Nominally MHz. **Values above 10⁶ in 8,061 series** (e.g. 638,573,000), all with field strength 15000. Read as Hz they would be about 639 MHz, which does not fit 1.5 T; they would fit if stored in tenths of a hertz (hypothesis). Another 1,350 series with field strength 15000 have values ≤ 1,000, and 19 have none, so the encoding is not uniform |
| C13 | Manufacturer; ManufacturerModelName [index] | 99.5 / 99.8 | 31 / 83 | GE 58,509, Siemens 54,740, Philips 10,550. **Spelling variants** (Philips / Philips Medical Systems / Philips Healthcare; Siemens / Siemens HealthCare GmbH) and "Unknown manufacturer" (670). **SoftwareVersions is not indexed** |
| C14 | PhotometricInterpretation; PixelRepresentation; TransferSyntaxUID [index] | 99.2 / 99.2 / 100 | 4 / 3 / 7 | MONOCHROME2 126,130; PALETTE COLOR 623 and RGB 24 (SC); 7 series mix signed and unsigned representations. **BitsStored, RescaleSlope and RescaleIntercept are not indexed** |
| C15 | PatientAge [index] | **53.4** | 74 | Human collections only, plus the phantom value. **"000Y" in 1,192 series across 12 collections**, apparently a placeholder (vestibular_schwannoma_mc_rc 471, cmb_*), so real age information is overstated. Non-standard case "042y" in 11 series. 3 series ≥ 90 Y. No non-placeholder age under 18 Y |
| C15 | PatientSex [index] | 96.3 | 4 | F 86,584; M 30,750; O 5,704; **"6657" in 8** |
| C15 | Species, cancer type, tumour location [collections_index] | 100 (collection level) | | Collection-level descriptors, not per patient. Clinical tables exist but were not assessed |
| C16 | ReceiveCoilName [mr] | 54.2 | 205 | Mostly breast coils. Vendor naming |
| C16 | Series per study; SeriesDescription | 100 / 98.7 | | Multi-station or stitched status is not a structured field |
| C17 | Artefacts | not in DICOM | – | Needs image-based QC |
| C18 | instanceCount, Rows/Columns, PixelSpacing, slice spacing, series_size_MB | 98.7–100 | | Voxel counts can be computed for regular volumes. Slice count equals instanceCount except for mixed-SOP series |

### 3.2 Availability by collection and SOP class

- Availability is largely a collection-level property (fig06, `supporting/metadata_availability_by_collection.csv`). For example:
  - `PatientAge` is missing entirely from 23 collections, including `ispy2` and `acrin_6698`;
  - `SequenceName` is complete in some collections and absent in others;
  - `ContrastBolusAgent` ranges from 0% to 100%.
- The Raw Data collections (PDMR mouse) explain most of the `mr_index` "no record" cases. `remind` and `rider_breast_mri` lack several `mr_index` attributes.
- Population-level completeness percentages are therefore dominated by the large breast collections. They should not be read as the typical completeness of a collection.

---

## 4. Geometry index assessment (`geometry_summary.csv`, fig07–fig09, `supporting/geometry_*`)

### 4.1 Assessment status (all 127,798 series)

| Status | Series | % of population |
|---|---|---|
| Record: all checks pass | 97,242 | 76.09 |
| Record: ≥ 1 check FALSE | 27,234 | 21.31 |
| Record: indeterminate (`uniform_slice_spacing` and combined flag NULL) | 743 | 0.58 |
| No record: Raw Data Storage | 999 | 0.78 |
| No record: Secondary Capture | 692 | 0.54 |
| No record: MR Image Storage | 888 | 0.69 |

**Indeterminate series:**
- 742 of the 743 are single-instance series. The remaining one is the mixed-SOP SC series.
- The other seven checks are not NULL for these series.

**MR Image Storage without a record (888 series):**
- 490 are single-instance, 20 have 2–3 instances and 378 have more than 3.
- They are concentrated in `ea1141` (445), `tcga_brca` (164), `acrin_contralateral_breast_mr` (154) and `ispy1` (39).
- Their SeriesDescriptions are mostly MIP, subtraction or "PJN" reconstructions (`supporting/mr_image_storage_without_geometry_record.csv`).
- **Documented exclusion:** IDC's `volume_geometry_index.sql` leaves out any series with an instance whose ImageType contains LOCALIZER or a MIP value. The 888 series are consistent with that rule. ImageType is not indexed, so this was not confirmed per series.
- Absence means the series was not assessed, not that it failed.

### 4.2 Individual checks (% of 125,219 records)

**Definitions** (from `volume_geometry_index.sql`, shipped with `idc-index-data` 25.1.1):
- slice spacing is uniform within 1% of the expected spacing;
- in-plane position is consistent within 0.1 mm;
- the orientation tolerance is 0.01;
- `single_orientation` and `consistent_pixel_spacing` require **exactly identical stored values**, so very small numeric differences also count as failures.

| Check | FALSE | % |
|---|---|---|
| uniform_slice_spacing | 25,420 | 20.30 (743 NULL) |
| unique_slice_positions | 20,371 | 16.27 |
| single_orientation | 9,167 | 7.32 |
| consistent_in_plane_row | 4,926 | 3.93 |
| consistent_in_plane_col | 4,718 | 3.77 |
| consistent_pixel_spacing | 846 | 0.68 |
| consistent_image_dimensions | 198 | 0.16 |
| orthogonal_orientation | 0 | 0 |

**Failure combinations** (`supporting/geometry_failure_combinations.csv`, 44 distinct):
- **unique_slice_positions + uniform_slice_spacing: 16,210 (59.5% of failures, 49 collections).**
- single_orientation + both in-plane checks + uniform_slice_spacing: 2,299.
- single_orientation + unique_slice_positions + uniform_slice_spacing: 2,210.
- single_orientation alone: 1,561.
- uniform_slice_spacing alone: 863.

**Number of failed checks per failing series:** 1 check, 2,487 series; 2 checks, 17,089; 3–7 checks, 7,658.

### 4.3 Interpretation (descriptive; no custom validation performed)

- **Duplicate slice positions with non-uniform spacing.** Hypothesis: these series store **several volumes** (dynamic, multi-echo, multi-b-value or repeated acquisitions). This was not verified at instance level.
  - 51.4% of series failing `unique_slice_positions` carry an indexed multi-volume indicator (NumberOfTemporalPositions > 1, more than one TE, or more than one b-value). Among the 16,210 series failing only this pair of checks, 63.9% do.
  - So do **20.7% of passing series**.
  - The indexed indicators can therefore neither confirm nor exclude multi-volume structure.
- **Failing `single_orientation`** (median 32 instances per series, against 60 for passing series) has several possible explanations, none verified: several stacks in one series, localizers not labelled as such in ImageType (those labelled are excluded from the table), or tiny numeric differences in stored orientation.
- **IDC states** that series failing checks "may still be usable with additional processing such as resampling." **A failed check is not evidence that a series is unusable.**
- **Orientation-related values:**
  - Orientation, origin and slice spacing are available for **exactly the 97,242 passing series** and absent for every other series: 30,556, or **23.9% of the population** (27,234 failing, 743 indeterminate, 2,579 without a record).
  - IDC documents these as NULL; they are stored as **empty arrays**. This was confirmed on MCP and accounted for in all availability counts.
  - `obliquity_degrees` is present for all 125,219 records.
  - Among passing series, 73.2% are at 0° and **23.3% are oblique by more than 1°**, mostly 5–15° (fig09).
- **No acquisition-plane classification was made.**

### 4.4 Geometry in Breast-labelled and remaining collections (`supporting/geometry_breast_vs_other.csv`)

Groups use the exact collection-level label `Breast` (§2.7).

| Collections | Series | Pass | Fail | Indeterminate | No record | Fail, % of all series | Fail, % of geometry records |
|---|---|---|---|---|---|---|---|
| Breast (14) | 85,583 | 62,324 | 21,134 | 661 | 1,464 | **24.69** | 25.12 |
| All remaining (58) | 42,215 | 34,918 | 6,100 | 82 | 1,115 | **14.45** | 14.84 |
| All (72) | 127,798 | 97,242 | 27,234 | 743 | 2,579 | 21.31 | 21.75 |
| *Context: remaining without Prostate (49)* | 19,474 | 13,211 | 5,067 | 81 | 1,115 | 26.02 | 27.60 |

**Interpretation:**
- Breast-labelled collections account for 77.6% of all failures, partly because they hold 67.0% of series. Their failure rate is also 10.2 percentage points higher than in the remaining collections.
- **The gap is not specific to breast imaging.** The remaining rate is low because Prostate-labelled collections fail rarely (1,033 of 22,741, 4.5%). Without them it is 26.0%, slightly above the Breast rate.
- Rates vary widely between Breast-labelled collections: 0–0.04% in three (including `duke_breast_cancer_mri`), 20.5% in `ispy2`, 38.4% in `acrin_6698` and 100% in `qin_breast`. This points to acquisition and storage conventions of each collection, which were not investigated.
- Duplicate slice positions occur in 79.1% of Breast failures (16,726) and 59.8% of the remaining failures (3,645). Multi-volume storage, such as dynamic contrast series, is a possible explanation but was not verified.
- The comparison is descriptive. Series are clustered within patients and collections, so no significance test was made, and a failed check does not make a series unusable.

---

## 5. Attributes not available in the current indices

| Needed for | Attribute(s) | Possible later source (not executed) |
|---|---|---|
| C7, C9 | ImageType (ORIGINAL/DERIVED, Dixon W/F/IP/OP, LOCALIZER, MIP/SUB), ScanOptions (FS, PFP…) | DICOMweb QIDO/WADO metadata for a **targeted per-series sample** (one instance per series) through the public proxy, which has a daily quota; or BigQuery `dicom_all` (requires a GCP billing project) |
| C4 | SpacingBetweenSlices; per-instance ImagePositionPatient for failing series | DICOMweb instance metadata (all instances of sampled series); BigQuery `dicom_all` |
| C3 (failing series) | ImageOrientationPatient per instance | As above |
| C10 | EchoNumbers, StackID, InStackPositionNumber, TemporalPositionIdentifier, AcquisitionNumber, vendor private b-value tags | DICOMweb instance metadata; BigQuery (private tags) |
| C13 | SoftwareVersions, DeviceSerialNumber | DICOMweb series sample; BigQuery |
| C14 | BitsStored, BitsAllocated, RescaleSlope/Intercept, LargestPixelValue | DICOMweb; BigQuery |
| C15 | Per-patient clinical variables | `clinical_index` and per-collection clinical tables (available through idc-index or MCP; not assessed) |
| C17 | Artefacts | Image-based QC only |

No bulk DICOMweb or BigQuery retrieval was started.

---

## 6. Deliverables

| Path (relative to `02A_population_inventory/`) | Content |
|---|---|
| `idc_mri_population.parquet` | Complete, unfiltered inventory: 127,798 × 73 |
| `collection_summary.csv` | 72 collections: counts, shares, species, SOP mix, record and geometry coverage, licences, hierarchy medians, training-source flag |
| `population_hierarchy_summary.csv` | Totals and distributions (series/patient, studies/patient, series/study, instances/series, series/collection) for 6 scopes |
| `sop_class_summary.csv` | SOP classes with record, geometry and derived-reference coverage |
| `metadata_availability.csv` | 53 attributes: source, type, no-record / NULL / empty / available counts, distinct values, top values, numeric summaries, notes |
| `geometry_summary.csv` | Status, per-check TRUE/FALSE/NULL, failure counts, value availability, obliquity bins, status by instance count |
| `supporting/tumor_location_summary.csv` | Series and patients by exact collection-level `tumor_locations` label (§2.7) |
| `supporting/geometry_breast_vs_other.csv` | Geometry status, per-check failures and failure rates, Breast versus remaining collections (§4.4) |
| `supporting/` (other files) | Availability by collection and SOP class; value and numeric distributions; geometry failure combinations and geometry by collection; MR series without geometry records; PatientID cross-collection and namespace tables; training-source contribution; derived-object references (summary + per-series parquet) |
| `figures/fig01–fig09` (.png, .svg) | Collections, concentration, hierarchy, SOP classes, metadata availability (overall and by collection), geometry status and failures, geometry by collection, obliquity |
| `queries/`, `scripts/` | `01_mri_population.sql`, `mcp_verification_queries.sql`; scripts 01–05 + `_common.py` |
| `provenance/` | Extraction provenance (versions, source SHA-256, settings), table schemas, data dictionary |
| `validation/` | Join validation (25/25), consistency checks (all pass), MCP responses, MCP-vs-local comparison (74/74), tumour-location checks (16/16) |
| `reference/ts_mri_v2_source_collections.csv` | The 18 collections, with DOCUMENTED / INFERENCE basis |

**Reproduce** (from the repository root):

```
.venvs/cohortchar-idc25/Scripts/python.exe -I cohort_design_v2/02A_population_inventory/scripts/01_extract_population.py
```

Then run 02, 03, 04 and 05 the same way.

---

## 7. Limitations

- **Index-level metadata only.** Most `mr_index` attributes are ANY_VALUE over one instance per series, so within-series heterogeneity is invisible except through the array columns and geometry checks.
- **Completeness is not correctness.** Fields that are 100% populated still contain suspected unit inconsistencies, placeholders and encoding errors (§3.1).
- **Identity:**
  - patient counts are `(collection_id, PatientID)` keys, not verified individuals;
  - cross-collection identity is unverified (§2.4);
  - IDC's own patient total (8,175) merges same-ID patients across collections.
- **Geometry:**
  - tolerances and exclusions were read from the packaged SQL, not from the table schema, and were not re-tested on images;
  - the exclusion of the 888 MR Image Storage series could not be confirmed per series;
  - the schema description (NULL) differs from the storage (empty arrays).
- **Species, phantom status and tumour location** are collection-level labels only.
- **SOP class and Modality** are one value per series, so mixed series are not visible in the index.
- **The release patch matters.** Results are specific to `idc-index-data` 25.1.1. Version 25.0.0, also labelled v25, differs in population and schema.
- The MCP verification responses were **transcribed from tool output** into JSON; the comparison was then computed by script.

---

## 8. Recommendations for Step 2B: interpretation and classification problems

Each recommendation below is grounded in a finding above. They are listed in order of expected impact on later cohort design.

1. **Series object typing (C9).**
   - **Why:** the population contains 999 Raw Data objects, 693 Secondary Capture objects, and 888 MR Image Storage series without geometry records whose descriptions are mostly MIP, subtraction or "PJN".
   - **Task:** determine how to identify derived, non-anatomical and processed images.
   - **Data:** ImageType is not indexed. Its availability and its agreement with SeriesDescription should be measured on a **small stratified DICOMweb metadata sample** before any rule is designed.
2. **Multi-volume series structure (C10, C11).**
   - **Why:** 16,210 series fail with duplicate positions plus non-uniform spacing. Multi-volume storage is a hypothesis: the indexed indicators are present in 63.9% of those series, but also in 20.7% of passing series.
   - **Task:** characterize what these series contain (dynamic phases, echoes, b-values, repeated stacks, multiple stations).
   - **Data:** per-instance metadata for a sample.
3. **Acquisition plane (C3).**
   - **Why:** orientation exists only for the 76.1% of series that pass every check. 23.3% of passing series are oblique by more than 1°.
   - **Task:** define plane categories and obliquity tolerances from `ImageOrientationPatient` and `obliquity_degrees`, and decide how to handle the 23.9% of series without orientation values (instance-level metadata).
4. **Harmonizing units and vocabularies (C12, C13, C6).**
   - **Why:** the following need explicit, logged rules before any stratification:
     - field strength 15000 (9,430 series, suspected gauss), Tesla variants and zeros;
     - ImagingFrequency above 10⁶ (8,061 series, unit unverified);
     - ImagedNucleus spellings;
     - Manufacturer spelling variants;
     - zero values in InversionTime and EchoTrainLength.
5. **Anatomical region and field of view (C2, C16).**
   - **Why:** `BodyPartExamined` is missing for 33% of series and mixes organ- and region-level terms. Descriptions are multilingual free text. Spatial extent can be computed for regular volumes only.
   - **Task:** assess agreement between BodyPartExamined, collection-level tumour location, description text and spatial extent before choosing an anatomy source.
6. **Sequence family and Dixon component (C6, C7).**
   - **Why:** ScanningSequence and SequenceVariant are nearly complete but partly non-informative ("RM", 17,585 series). SequenceName is present for only 51%, and ImageType is absent.
   - **Task:** test how far structured fields alone identify sequence families (e.g. via TE/TR/TI/flip-angle ranges by vendor) and where description text or ImageType is needed.
7. **Contrast state (C8).**
   - **Why:** contrast records cover 38% of series, consist of free text, and include explicit negatives. Absence is uninformative.
   - **Task:** define a three-state representation (documented positive / documented negative / unknown) and assess SeriesDescription cues such as phase timing.
8. **Subject identity across collections.**
   - **Task:** decide how to handle the 89 shared PatientIDs, and whether to investigate possible same-subject overlap under different IDs (the ACRIN-6698/ISPY2 study descriptions). This bears on any patient-level counting or independence assumption.
9. **Scope descriptors already available.** These need no classification work, only a scope decision at a later step:
   - species and phantom status (3,597 non-human series);
   - age placeholders ("000Y", 1,192 series);
   - the dominance of Breast-labelled collections (7 of the top 8; 67.0% of series);
   - the 12,178 MR series that already have SEG references (a possible future source of reference annotations, of unknown definition and quality).

**Unresolved scientific questions:**
- Are the 888 MR Image Storage series without a geometry record all excluded by IDC's LOCALIZER/MIP rule?
- Do series with duplicate slice positions actually contain several volumes?
- What units do the field strength 15000 and ImagingFrequency above 10⁶ values use?
- Is the ACRIN-6698 / ISPY2 subject overlap real, and are there others?
- Is SliceThickness reliable as a single representative value for multi-stack series?
- Which TR/TE/TI values are stored in non-standard units, outside the collections with field strength 15000?

---

## 9. Revision log (2026-12-14, after scientific review)

The population parquet is unchanged (same SHA-256). Scripts 02–04 were rerun and script 05 was added.

**Corrections requested in review:**
- removed the suggested bounds on unique subjects;
- corrected the meaning of a NULL `analysis_result_id`;
- corrected `size_GB` in three CSVs, which had been divided by 1,024 instead of 1,000 (values rise by 2.4%; TB totals were already right);
- corrected orientation unavailability from 21.9% to 23.9%;
- clarified the indeterminate series and the Enhanced MR evidence;
- separated documented from inferred training-source mappings, and reworded the 122 figure;
- corrected the description of the MCP comparison;
- marked unit and multi-volume explanations as hypotheses;
- added the two tables in §2.7 and §4.4.

**Further errors found and corrected:**
- seven, not six, of the eight largest collections are breast collections;
- 120 series lie between 0 and 1 T; the earlier figure of 199 also counted 79 series at exactly 1.0 T;
- `ImagingFrequency` values above 10⁶ are not plausible as Hz;
- IDC's geometry tolerances and its LOCALIZER/MIP exclusion are documented in the packaged SQL; the report had said they were not;
- the multi-volume indicator rate for the main failure pattern is 63.9%, not "about half", which applied to all series with duplicate positions;
- `PatientAge` is absent from 23 collections, not mainly prostate and mouse collections.

Tied rows in several supporting tables are now sorted deterministically. This changed row order, but no counts.
