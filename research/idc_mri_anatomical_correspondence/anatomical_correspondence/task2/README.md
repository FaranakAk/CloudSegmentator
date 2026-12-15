# Task 2 — Focused anatomical investigation and meeting deliverables

Prepared 2026-12-14 for the 2026-12-15 meeting (IDC collaborators). This folder refines the Task 1
correspondence (`../`, left unmodified) into a v2 mapping. The refinement uses existing outputs only:
no new inference was run and no imaging was downloaded.

## Deliverables (current: v2.1)
- `deliverables/IDC_MRI_anatomical_correspondence_v2.1_public.xlsx`: an 11-sheet workbook (public edition, without SNOMED CT code mappings; the study edition `IDC_MRI_anatomical_correspondence_v2.1_2026-12-14.xlsx` is not published). The Overview sheet uses live COUNTIF formulas.
- `deliverables/IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_2026-12-15.docx` (not published; the public edition without E3–E5 is in the package's `docs/`): the meeting summary, with figures F1–F3 and evidence sheets E1–E5.
- `figures/`: F1 shows native output coverage, F2 shows eligibility of the selected comparison targets, and F3 shows pair overlap (heatmap plus UpSet). Use `F2_comparison_eligibility_selected_targets.png` and `F3_model_pair_overlap_selected_targets.png`; the `*_nonredundant.png` files belong to v2.0.
- `review/AC_task2_review_v2.1.zip`: the review package, with its `.sha256` file beside it.

## Versions
- **v2.0** (first Task 2 release) is preserved unchanged:
  - The v2.0 deliverables, the two `*_nonredundant.png` figures and `review/AC_task2_review.zip` remain in place. The ZIP's SHA-256 is `dac908f46392d53cfb81884d95b3ea412218ec66585d4516ee61fdf02e9d3022`.
  - A full copy of the v2.0 tree (deliverables, refined, curation, validation, figures, evidence sheets, review, scripts) is in `versions/v2.0_2026-12-14/`. Its per-file hashes are in `versions/v2.0_snapshot_sha256.txt`.
- **v2.1** (2026-12-14) contains scientific wording corrections after review. Results, eligibility decisions and comparison sets are unchanged; this was verified against the v2.0 snapshot.
  1. **"Selected comparison targets" replaces "nonredundant targets".** The 54 targets keep one intentional overlap (VIBE `vertebra_body` in both C025 and C026) and are not statistically independent. Renamed fields:
     - column `counted_in_selected_comparison_targets`;
     - statistics keys `selected_*`.
  2. **Liver and heart volumes report net differences separately from model-exclusive volumes.** The net difference is B minus A in ml; the model-exclusive volume is mask B minus mask A, i.e. voxels in B but not in A.
     - Liver vs TS: net +101–294 ml (6–22%), model-exclusive 111–299 ml, TS-exclusive 1–36 ml.
     - VIBE heart vs TS: net +61–176 ml, VIBE-exclusive 62–183 ml, TS-exclusive 1–7 ml.
  3. **Interpretations are moderated** (T2F01–T2F05, the matching row and pair notes, Q01/Q03/Q05/Q07/Q10, evidence sheets). Observed output extent is described as consistent with an annotation definition, not as establishing it.
  4. **H07 is corrected.** The evaluation domain comes from valid input-image coverage and predefined eligibility criteria. It is never the overlap of predicted mask extents.
  5. **H13 and the workbook describe `99IDCMRAC:<corr_id>` as proposed harmonization codes** for future DICOM SEG implementation. They are not finalized semantic definitions or validated DICOM coding.
  6. **H09 adds a caveat on surface-distance metrics.** They complement overlap metrics but do not eliminate the effects of anatomical scope differences.
  7. **The Overview and summary separate the headline counts.** 287 MRI output labels (including 4 residual classes), 283 named anatomical output labels, 101 correspondence rows, 54 selected targets, 20 provisional direct four-model candidates and 14 conditional four-model targets.
  8. **Consistency fixes:**
     - T2F05 is linked to Q10, not Q09.
     - C018 states that IMPACT ends 30–69 mm below the femoral-head top.
     - C020 states 48–59% within 3 mm.
     - Evidence-sheet label lists are no longer cut mid-word.
- `evidence_sheets/`: labelled overlays, E1 liver, E2 iliac, E3 vertebrae, E4 cord/canal and E5 heart/LAA.

## Machine-readable outputs
- `refined/correspondence_v2.csv`: 101 rows. Native keys, IDs, union recipes and Task 1 columns are preserved, and v2 columns are added: `target_status`, `evidence_strength`, the v2 relationship and eligibility, and the proposed harmonization code `99IDCMRAC:<corr_id>`.
- `refined/comparison_targets_v2.csv`: the selected comparison-target view (54 targets).
- `refined/pairwise_v2.csv`, `refined/native_label_disposition_v2.csv`, `refined/harmonization_rules_v2.csv`.
- `refined/statistics_v2.json`: every count quoted in the deliverables is generated here.
- `curation/`: hand-curated inputs (row overrides, pairwise overrides, findings T2F01–T2F05, question statuses, rules H01–H13).
- `investigation/`: the case surveys, geometry log and measurement CSVs behind the findings.
- `validation/`: build checks (26/26 PASS), deliverable checks (64/64 PASS), and the current-identity SHA-256 values of the Task 1 baseline files.

## Definitions
- `anatomical_relationship` records what is anatomically related. `evidence_strength` records how well that relationship is supported: E0 means name level, E1 documented, E2 prior observation and E3 measured on outputs. `comparison_eligibility` records whether a metric may be computed. These three are kept as separate columns.
- Selected comparison targets: a target must be present in at least 2 models, and each native key feeds at most one selected target. There is one intentional overlap: VIBE `vertebra_body` (69) feeds both C025 and C026. The set is curated for analysis; its targets are not statistically independent.
- Measurements are descriptive agreement or extent figures. They do not measure accuracy, and Dice is not used as proof of equivalence. An empty prediction is not read as absent anatomy.

## Run order
The stdlib scripts run with `.tools/Python31210/python.exe -I`. The imaging scripts run with `.venvs/totalseg218-cu128/Scripts/python.exe`.

1. `scripts/survey_ws3.py`, then `scripts/survey_amos.py` (imaging)
2. `scripts/measure.py`, then `scripts/measure_discrepancy.py` (imaging)
3. `scripts/evidence_sheets.py` (imaging)
4. `scripts/build_refined.py` (stdlib)
5. `scripts/make_figures.py` (matplotlib)
6. `scripts/build_workbook.py`, then `scripts/build_summary_docx.py` (stdlib; `scripts/ooxml.py` is the writer)
7. `scripts/validate_deliverables.py`. This step uses LibreOffice headless to recalculate the formulas.
8. `scripts/make_review_zip.py`

## Geometry
Images and masks are reoriented to LPS with `DICOMOrient`, which is an exact permutation or flip. Each case must then pass an exact `same_grid` check. Nothing is resampled. All cases are listed as MATCH in `investigation/geometry_log.csv`.

Three sheared WS3 cases (s0665, s0734, s0842) have non-orthonormal affines, so they were excluded rather than resampled. Case s0751 has no IMPACT output.

## Erratum to Task 1 `REPORT.md` (not edited in place)
The two-model row in Task 1 `REPORT.md` is wrong. It stated 2 direct / 7 conditional / 2 pending / 3 not comparable. `preliminary_correspondence.csv` actually gives **2 direct / 7 conditional / 4 pending / 1 not comparable**, which check V2-ERR-01 recomputes. VIBE should be reported as **71 output labels = 67 named + 4 residual**.

## Limitations
- The investigation covers 7 cases: C01, four TS-v3 test-split GRE cases and two AMOS cases. The LAA survey adds the 60 AMOS VIBE outputs.
- VIBE output exists only for C01 and AMOS. As a result, VIBE iliac extent could not be checked.
- The model training sets share label lineage, as stated in Task 1. Agreement between models is therefore not independent evidence.
- SNOMED coding is not finalised. The `99IDCMRAC` codes are proposed harmonization identifiers, not validated DICOM coding.
- Observed extents mix label definition with segmentation error; the two cannot be separated without expert review.
