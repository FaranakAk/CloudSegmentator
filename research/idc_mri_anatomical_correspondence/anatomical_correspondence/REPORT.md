# Action Item 4, Task 1: anatomical label correspondence across four MRI segmentation models

> **Public edition notes (added for publication; the study report is otherwise unchanged).**
> - **Correction:** the "2 models" row of the table in section 6 is wrong. The correct counts are **2 directly comparable, 7 conditionally comparable, 4 unresolved/pending, 1 not comparable** (14 rows), recomputed from `correspondence/preliminary_correspondence.csv` (check V2-ERR-01; key `task1_rows_by_n_models_and_eligibility` in `task2/refined/statistics_v2.json`). The table is kept as originally written. For current results use the v2.1 refinement in [`task2/`](task2/README.md).
> - **SNOMED CT:** the SNOMED CT code/meaning mappings this report mentions ("existing SNOMED codes" from draft contribution commits) are intentionally excluded from this public package; see [DATA_ATTRIBUTION.md](../DATA_ATTRIBUTION.md).

**Date:** 2026-12-14. **Status:** preliminary mapping for review. It is not an anatomical certification and does not finalize any SNOMED mapping.
**Models (pinned configurations intended for the IDC evaluation):**
- TotalSegmentator MRI 2.18.0 `total_mr` (tasks 850 and 851);
- MRSegmentator 2.0.0, weights v1.2 base;
- VIBESegmentator ID100 (repository d72826e with TPTBox 1.1.0);
- IMPACT-Seg `fine-3d` (HF 21c630b7, 5-fold mean ensemble).

**How to read the evidence labels.** Each statement is marked as one of three kinds:
- **[V]**, verified in source: checked against the source file or code;
- **[S]**, supported interpretation: documented or observed evidence points this way but does not settle it;
- **[U]**, unresolved assumption.

Shared native names and shared SNOMED codes count as supporting evidence only. Prior Dice values were not used as evidence of equivalence.

## 1. Bottom line

- **Inventories are complete and traceable [V].** The four models output **50 / 40 / 71 / 126** MRI anatomical labels (TS / MRS / VIBE / IMPACT).
  - Every label is keyed exactly as in earlier project records and resolves to a line in its source file.
  - All inventories agree with every earlier project inventory: the C01 crosswalk (162 labels), the A1.4 audit (162), the I5 IMPACT registry (131) and the WS3 crosswalk (12 structures).
- **Correspondence table:** 70 base rows, 101 after splitting left and right.
  - **38 rows are covered by all four models.**
  - 20 of these are *directly comparable candidates*: spleen, kidneys, gallbladder, stomach, pancreas, adrenals, esophagus, bladder, IVC, sacrum, femurs and the six gluteal muscles.
  - 14 are *conditionally comparable*:
    - known or likely definitional boundary differences: liver, aorta, portal/splenic vein, duodenum, hip bones, iliopsoas;
    - a union is needed for at least one model: bowel, heart, lungs;
    - a name difference: autochthon / deep back muscle.
  - The **4 iliac-vessel rows are unresolved** for IMPACT-Seg.
- **Main new finding about IMPACT-Seg [V/S].**
  - Its label names follow CADS, but CADS publishes no per-class definitions.
  - On MRI, IMPACT-Seg trained on TS-MRI and AMOS source labels "kept unchanged", and its paper scored it against TotalSegmentator-style labels. The authors' mapping file is not published.
  - Consequence: wherever IMPACT-Seg's names differ from the others (`common_iliac_*`, `deep_back_muscle_*`, `small_intestine`, `spinal_canal`, `vertebrae_c1…l5`), the meaning **cannot be read from the name alone**.
- **Three corrections to the cohort-design Step 3 label table** (`cohort_design_v2/03_integrated_characterization/config/label_comparison.csv`), which is superseded for analysis use:
  1. **Vertebrae.**
     - TS `vertebrae` and MRS `spine` are both **body-only** collective labels: README definition and observation for TS, observation for MRS.
     - VIBE body plus posterior elements is a whole vertebra.
     - IMPACT has 24 per-level labels whose arch inclusion is unverified.
     - "Vertebrae" therefore does **not** correspond directly across all four models.
  2. **Spinal cord.** TS `spinal_cord` behaves like canal contents (NEW-1). VIBE has a thin cord plus a separate canal "sheath", and IMPACT has only `spinal_canal`. The same name does not mean the same extent.
  3. **Iliac vessels.** The Step 3 table says IMPACT names only the common iliac vessels. However, TS, MRS and VIBE masks all follow the common **and external** iliac course (F-02), although TS documentation says "common". The proposed "common segment only" rule therefore cannot be applied to any model's output.

## 2. Verified label counts

| Model | Classes in source | MRI anatomical output labels | Excluded (documented) |
|---|---:|---:|---|
| TotalSegmentator MRI `total_mr` | 50 (850: 29, 851: 21) | **50** | background |
| MRSegmentator v1.2 base | 40 | **40** | background |
| VIBESegmentator ID100 | 73 + background | **71** (67 named structures + 4 residual tissue classes) | ID 20 `rib (ct only)` (CT only; README calls it "unused"); ID 73 `ignore` (training marker) |
| IMPACT-Seg fine-3d | 131 + background | **126** (non-contiguous IDs) | 5 defined but suppressed at inference (115, 116, 127, 128, 129: cochleae, optic chiasm, optic nerves); `mask_coarse` (11 classes, coarse networks only) |

**Checks.** 63 automated checks passed with 0 failures, plus 6/6 negative tests (`validation/`).

They cover:
- duplicate names, IDs and keys per model;
- line-level traceability;
- cross-source agreement:
  - `dataset.json` vs installed class map vs README (TS);
  - `dataset.json` vs upstream `class_codes.py` and `mappings.py` (MRS);
  - `dataset.json` vs `regions_class_order` vs README vs contributed CSV (VIBE);
  - `app.json` vs `labels.json` (HF = GitHub) vs `labels.py` vs `Prediction.yml` (IMPACT);
- reconciliation with all prior project inventories.

**Remaining source discrepancies** (`questions/source_discrepancies.csv`) are all documented, not silently resolved:
- VIBE ID 20 and ID 66 names (README vs `dataset.json`);
- TS task IDs vs combined output IDs;
- MRS hard-coded AlgorithmVersion;
- **TS v2 vs v3** (open; decision Q17).

## 3. Authoritative sources (per model; full list with SHA-256 current identity in `sources/source_files.csv`)

**TotalSegmentator MRI**
- Checkpoint `dataset.json` for Dataset850 and Dataset851 (`models/totalsegmentator/c59be95b_v250/…`).
- Installed `totalsegmentator/map_to_binary.py`, `class_map['total_mr']` L232–283, which gives the combined IDs.
- README @c59be95b (TA2 names L507–561; `vertebrae_body` definition L90).

**MRSegmentator**
- Checkpoint `dataset.json` and `version.json` (weights 1.2).
- Upstream `class_codes.py` and `evaluation/mappings.py` @96585773.

**VIBESegmentator**
- Checkpoint `dataset.json`, which is authoritative for output names.
- README label table.

**IMPACT-Seg**
- Pinned `fine-3d/app.json` terminology (126) and `Prediction.yml` `ignore_classes`.
- `labels.json` and `impactseg/labels.py` (`impactseg_ct_formalism_v3`).
- arXiv:2611.32903v1 §3.2–3.3 and its MRI comparator tables.
- CADS `labelmap.md` and arXiv:2507.22953 (fetched 2026-12-14; not archived locally).

**Existing SNOMED codes** are taken from the latest local contribution commits: TS b1f3e518, MRS c0298e4e (with the original 96585773 code alongside), VIBE 1a053b84. IMPACT-Seg has no prior SNOMED mapping.

## 4. What earlier work was reused

| Source | Reused for | Reuse status |
|---|---|---|
| Workstream A: A1.4 per-label audit, A1.5 closure (D08 hip, D09/D12a iliac, D10a MRS spine, D10b portal, D11 TS vertebrae, NEW-1 cord, TH-1), visual review F-01…F-07 | Definitional and observational evidence on hip, iliac, spine, cord/canal, inner fat, duodenum; SNOMED qualifications | Directly reusable (same checkpoints); F-findings are AI-assisted, single- or three-case, and await S3 human confirmation |
| C01 crosswalk (Deliverable 1, DRAFT; 105 evidence items) | VIBE liver/IVC/portal conventions, aorta wall, intestine definition, MRS spine gaps, iliopsoas counts | Evidence reusable; its C01 presence/coverage states do not transfer |
| I5 IMPACT registry and candidates (129 rows, all class U) | Starting list of IMPACT relations | Re-derived here with explicit evidence |
| WS3 crosswalk (12 structures, 4 models) | Native IDs for the core abdominal set | Directly reusable; cross-checked |
| AMOS S7 crosswalk | Reference-side definition limits | Separate track; cited only |
| Step 1 model characterization | Versions, label lineage, training dependencies | Directly reusable |
| MRS `evaluation/mappings.py` (authors' TS-MRI v1 → MRS map) | Author-level correspondence; vertebrae → spine | Reinterpreted: it maps TS-MRI *dataset v1* IDs, not `total_mr` outputs |
| IMPACT paper comparator tables (39 MRI labels vs MRS 2.0.0/1.2 and TS MRI 2.4.0) | Implied author mappings: iliac ↔ common iliac, autochthon ↔ deep back muscle, heart = union of chambers, lung = union of lobes | Supported interpretation; mapping file not published |

No terminology queries were repeated. The only new primary-source lookup was a targeted check of the CADS label documentation. It found **no** per-class definitions and **no** TotalSegmentator→CADS renaming table. It established that CADS keeps "Spinal canal" and "Spinal cord" as separate classes, names "Carotid artery" without a "common" qualifier, and has a separate "Rectum" class. IMPACT-Seg has no rectum label.

## 5. Important differences between the models

1. **Granularity**
   - IMPACT-Seg splits the heart (myocardium plus four chambers), the lungs (five lobes), the vertebrae (24 levels) and the ribs (24, MRI-capable). It has no whole heart, whole lung, whole brain or spinal cord.
   - VIBE splits the lungs into lobes, splits vertebrae into bodies and posterior elements, and merges small bowel and colon into one `intestine`.
   - TS and MRS use collective labels for the spine.
2. **Coverage**
   - Labels in IMPACT only: head-and-neck organs, pulmonary artery, rectus abdominis, seminal vesicle and ribs.
   - Labels in VIBE only: supra-aortic and thoracic vessels, SVC, left atrial appendage, costal cartilages and four residual tissue classes.
   - Labels in TS only: brain.
   - Labels MRS lacks: prostate, upper-limb girdle bones, discs and cord.
3. **Documented or observed boundary conventions (VIBE is the best characterized)**
   - VIBE's liver excludes intrahepatic portal branches, the intrahepatic IVC and porta-hepatis fat.
   - VIBE's IVC includes the intrahepatic segment.
   - VIBE's aorta includes the vessel wall.
   - VIBE's kidney excludes sinus fat.
   - For TS, MRS and IMPACT these conventions are undocumented.
4. **Lineage.** The models share label lineage: TS-MRI drafts came partly from MRS; MRS and VIBE were bootstrapped from TotalSegmentator CT; IMPACT kept TS-MRI labels.
   - So similar names *plausibly* carry similar definitions.
   - The same lineage means inter-model agreement, especially IMPACT vs TS, is **not independent**.
5. **Laterality.**
   - All four models encode side in the native name. MRS SNOMED codes do not encode it.
   - Patient-left/right convention across outputs was not re-verified here. Earlier C01 and WS3 validations used the same side mapping and reported no side error [S].

## 6. Preliminary overlap findings

| Structures covered by | Directly comparable candidate | Conditionally comparable | Unresolved / pending | Not comparable (part–whole) | Total rows |
|---|---:|---:|---:|---:|---:|
| 4 models | 20 | 14 | 4 | 0 | 38 |
| 3 models | 7 | 3 | 1 | 1 | 12 |
| 2 models | 2 | 7 | 2 | 3 | 14 |
| 1 model (unique) | — | — | — | — | 37 |

**Pairs.** Per model pair (`correspondence/pairwise_relationships.csv`), directly comparable candidates range from 22 (MRS–VIBE) to 31 (TS–VIBE and TS–IMPACT). Pending items concentrate in pairs involving IMPACT: 8 for VIBE–IMPACT, 5 for TS–IMPACT, 4 for MRS–IMPACT.

**How transformations are kept separate.** The tables distinguish three layers:
- *anatomical correspondence type*: DIRECT, DIRECT_SCOPE_DIFFERENCE, UNION_TRANSFORM, PARTIAL, UNRESOLVED or SINGLE_MODEL;
- *transformation* (union of n native labels);
- *comparison eligibility*.

Pair-specific relationships override the row default. For example, the liver is directly comparable among TS, MRS and IMPACT but conditional for pairs with VIBE. The iliac vessels are conditional among TS, MRS and VIBE but pending for IMPACT pairs.

**Unions proposed, not yet applied:**
- bowel: small bowel + colon vs VIBE `intestine`;
- heart: the five IMPACT parts; VIBE `heart` + `atrial_appendage_left`, proposed;
- lungs: the lobes of VIBE and IMPACT;
- whole vertebrae: VIBE body + posterior elements, or the 24 IMPACT levels; pending.

All unions are nearest-neighbour label unions on the native grid. No mask has been derived.

## 7. Remaining scientific questions (`questions/unresolved_questions_and_evidence_gaps.csv`, Q01–Q21)

All high-priority items can be settled **with existing outputs**: no inference or downloads are needed.

| Question | Priority | What to settle |
|---|---|---|
| Q01 | HIGH | Does IMPACT `common_iliac_*` on MRI stop at the bifurcation or follow the external iliac course like TS-MRI? |
| Q03 | HIGH | Do IMPACT MRI vertebrae include the posterior elements? Decides C026 vs C027. |
| Q05 | HIGH | Cord vs canal: TS `spinal_cord`, VIBE cord + channel, IMPACT `spinal_canal`. |
| Q07 | HIGH | Do TS, MRS and IMPACT liver labels include what VIBE labels as intrahepatic vessels and porta fat? Liver is the primary structure. |
| Q17 | HIGH (decision) | Is TotalSegmentator pinned v2 `total_mr` (850/851) or v3 (870–873)? Every TS row depends on it. |

Medium-priority items: Q02 (iliac course in more cases), Q04 (MRS spine), Q06 (hip extent, VIBE thickness), Q08 (aorta wall), Q09 (rectum), Q10 (heart union, appendage), Q11 (MRS iliopsoas), Q15 (duodenum boundary) and Q18 (IMPACT source→shared mapping; external question or dataset download, both need approval).

**Recommended next investigation:** one focused visual and overlap review of existing outputs, with no new inference.
- **Cases:** C01 plus 3–4 WS3 or cohort-C cases with abdominal-pelvic and thoracolumbar coverage.
- **Questions:** Q01, Q03, Q05 and Q07 at once.
- **Measurements:**
  - termination level of each iliac label;
  - posterior-element inclusion per IMPACT vertebra;
  - cord or canal cross-section relative to the bony canal;
  - fraction of VIBE vessel and fat labels inside each other model's liver.
- **Effect:** settles the two largest unresolved four-model groups (iliac vessels, spine) and qualifies the primary liver comparison.

## 8. Decisions needed before the final correspondence spreadsheet

1. **TS version (Q17).** Keep pinned 2.18.0 `total_mr` v2 (recommended for consistency with C01 and WS3), or switch to v3 and re-extract.
2. **Comparison set and union rules.** Approve the 20 direct four-model candidates as the core set. Approve or reject the proposed unions: bowel, heart (including whether VIBE's left atrial appendage is added), lungs.
3. **Iliac vessels.** Either compare TS, MRS and VIBE as the common + external course and add IMPACT only if Q01 shows the same extent, or leave the iliac vessels out. A "common segment only" rule cannot be implemented on any model's output.
4. **Spine.** Choose the analysis target: vertebral bodies (TS, MRS, VIBE) or whole vertebrae (VIBE, IMPACT, if Q03 confirms). Decide whether level-wise IMPACT results are wanted (Q21).
5. **Residual and unique classes.** Confirm that single-model and residual tissue labels are reported descriptively only.
6. **Spreadsheet granularity.** Choose one row per side (current) or paired rows, and whether pairwise relationships go on a separate sheet (recommended).

## 9. Limitations

- **Single-case or few-case evidence.** Observational findings (F-01…F-06, C01 O2) are AI-assisted visual assessments on one to three cases and are not yet human-confirmed (S3 pending).
- **IMPACT-Seg definitions.** They are name-level plus convention-level (CADS) only, and the CADS definitions are themselves unpublished.
- **External sources.** The CADS evidence was fetched from the web and is not archived in the project.
- **Not an accuracy assessment.** No inference, mask derivation, metric computation or DICOM SEG work was done. Nothing here establishes accuracy or equivalence of segmentation extents.

## 10. Files

All paths are relative to `anatomical_correspondence/`:
- `inventories/`: per-model inventories (`ts_`, `mrs_`, `vibe_`, `impact_native_labels.csv`), `unified_native_label_inventory.csv` (294 rows, including excluded classes) and `non_anatomical_and_excluded_classes.csv`;
- `sources/`: `model_version_task_table.csv` and `source_files.csv`;
- `findings/reusable_anatomical_findings.csv`: RF01–RF40, with evidence axis, source paths, reuse status and verification status;
- `correspondence/`: `preliminary_correspondence.csv`, `pairwise_relationships.csv` and `native_label_disposition.csv`;
- `questions/`: `unresolved_questions_and_evidence_gaps.csv` and `source_discrepancies.csv`;
- `curation/`: hand-curated inputs (correspondence spec, pairwise overrides, findings, questions, SNOMED qualifications, label categories);
- `scripts/`: `build_correspondence.py` (extraction, processing, validation), `selftest_validators.py` and `make_review_zip.py`;
- `validation/`: `validation_checks.csv`, `selftest_results.csv` and `summary.json`.
