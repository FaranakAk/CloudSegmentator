# Temporary MRI DICOM SEG terminology (PROVISIONAL, internal research validation only)

One table per registered MRI model ID, used as the model's `snomedMappingPath` (or bundled by its nb2). The tables use
the CSV layout nb3 already reads (`Structure` + the 15 code columns), with extra columns `MappingStatus`, `ModelID`,
`NativeKey`, `NativeLabelID`, `CodingClass`, `DirectCorrID` and `MappingSource`.

| Model ID | Table | Labels | 99IDCMRAC | 99IDCMRN |
|---|---|---|---|---|
| `total_mr` | `snomed_mapping_total_mr.IDCMR_TEMP.PROVISIONAL.csv` | 50 | 27 | 23 |
| `base_w1.2` | `snomed_mapping_base_w1.2.IDCMR_TEMP.PROVISIONAL.csv` | 40 | 21 | 19 |
| `id100_gs10` | `snomed_mapping_id100_gs10.IDCMR_TEMP.PROVISIONAL.csv` | 71 | 28 | 43 |
| `impact_seg` | `snomed_mapping_impact_seg.IDCMR_TEMP.PROVISIONAL.csv` | 126 | 29 | 97 |

## Schemes
- **Category, every row:** `SCT / 91723000 / Anatomical Structure`.
- **`99IDCMRAC / <correspondence ID> / <canonical target>`:** a shared harmonization identifier, used only when the
  label's direct native correspondence is a directly comparable candidate (IDC MRI anatomical correspondence workbook
  **v2.1**, 2026-12-14). The same code in two models means "proposed to be the same target", not validated equivalence.
- **`99IDCMRN / <PREFIX>-<native label ID> / <model> native label: <native name>`:** model-specific, for every other
  label (conditionally comparable, unique, union component only, non-comparable, unresolved, residual). Prefixes:
  `TSMR`, `MRS12`, `VIBE100`, `IMPSEG`.
- **Coding details:** there are no modifier or anatomic-region codes; laterality is part of the code. Derived unions
  (for example intestine = small bowel + colon) are downstream analysis products and are never coded on a native label.

Neither scheme is final or validated DICOM coding; they are private (`99` prefix) placeholders until SNOMED review.
Every row is `MappingStatus=PROVISIONAL`, so nb3 marks the run provisional and refuses `dicomSegBucketUri` /
`dicomStoreImportUri` delivery.

## How nb3 uses them
- **A table that uses these schemes is used alone.** It is never merged with the bundled table, so no label can fall
  back to another table's row.
- **It is checked before any series** against every `label_map.json` in the archive. The check requires one `ModelID`
  equal to the archive's model, and exactly one row per label of the complete label map, with matching name and ID.
  It also requires unique names, IDs and codes, valid SH/LO values, and no modifiers. Any failure stops the run.
- **SEG fields:** SegmentLabel = CodeMeaning; SegmentDescription = the native label name.
- **Checkpoints:** a checkpointed MRI series is reused only when it was converted with the same effective mapping.

## Model use
- **Choosing the table:** set `Segmentator.snomedMappingPath` to the table of your model ID (TotalSegmentator MRI:
  `inputs.totalseg_mr.internal_validation.json`). Alternatively, bundle the same table as nb2's `snomed_mapping.csv`.
- **Do not edit a row in place.** `Structure` and `NativeLabelID` must equal your nb2's `label_map.json` exactly.
- **Changes:** regenerate from the research crosswalk and commit as a new table.

The full native-label crosswalk (all correspondence IDs, relationships, eligibility, open questions) and the prior
SNOMED audit stay in the research repository and are not part of this directory.
