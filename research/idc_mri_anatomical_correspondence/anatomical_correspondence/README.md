# anatomical_correspondence/: Action Item 4 (four-model label correspondence)

This folder holds Task 1: evidence recovery, native label inventories and a preliminary cross-model correspondence for:
- TotalSegmentator MRI;
- MRSegmentator;
- VIBESegmentator;
- IMPACT-Seg.

Start with [REPORT.md](REPORT.md).

## Reproduce

Run from the project root, using only the standard library:

```text
.tools/Python31210/python.exe -I anatomical_correspondence/scripts/build_correspondence.py   # inventories, correspondence, validation
.tools/Python31210/python.exe -I anatomical_correspondence/scripts/selftest_validators.py    # negative tests of the validators
.tools/Python31210/python.exe -I anatomical_correspondence/scripts/make_review_zip.py        # review/AC_task1_review.zip
```

## How the files relate

- **Inventories** are extracted by script from the version-matched primary sources: checkpoint `dataset.json`, installed code, IMPACT-Seg `app.json`, `labels.json` and `labels.py`.
  - Hand-curated content is limited to `curation/label_categories.csv` (category and body region) and `curation/snomed_qualifications.csv`.
- **Scientific judgments** live in the hand-curated tables in `curation/`: correspondence spec, pairwise overrides, findings and open questions. The build script:
  - expands left and right;
  - resolves every native label against the inventories;
  - derives pairwise relationships;
  - fails if any anatomical output label is left uncovered, any reference is unknown, or the vocabulary is invalid.
- **Keys** reuse the project's existing native-key scheme, so rows join to earlier records:
  - `TS218/Dataset850|851/<task id>`;
  - `MRSEG200/base-v1.2/<id>`;
  - `VIBE/ID100-Dataset100/<id>`;
  - `IMPACT/fine-3d-21c630b7/<id>`.
- **Source paths beginning `../`** point to the sibling A2 contribution working copies next to the project folder (not part of this package).

## Vocabularies

| Field | Values |
|---|---|
| `correspondence_type` | `DIRECT`, `DIRECT_SCOPE_DIFFERENCE`, `UNION_TRANSFORM`, `PARTIAL` (part–whole/overlap), `UNRESOLVED`, `NON_EQUIVALENT`, `SINGLE_MODEL` |
| `comparison_eligibility` | `DIRECTLY_COMPARABLE_CANDIDATE`, `CONDITIONALLY_COMPARABLE`, `PENDING_INVESTIGATION`, `NOT_COMPARABLE`, `NOT_APPLICABLE_SINGLE_MODEL` |
| `summary_category` | `SHARED_DIRECTLY_COMPARABLE_CANDIDATE`, `SHARED_CONDITIONALLY_COMPARABLE`, `SHARED_UNRESOLVED`, `NON_EQUIVALENT_OR_PART_WHOLE`, `UNIQUE_TO_ONE_MODEL` |
| `reuse_status` (findings) | `DIRECTLY_REUSABLE`, `REQUIRES_REINTERPRETATION`, `UNRESOLVED`, `SUPERSEDED` |
| `verification_status` (findings) | `verified_in_source`, `supported_interpretation`, `unresolved_assumption` |

## Scope

Everything here is a preliminary mapping:
- no anatomical certification;
- no SNOMED finalization or licensing;
- no inference, masks or DICOM SEG.

Earlier artifacts were read only and not modified.
