# Evaluation handoff — locked IDC MRI cohort

**Status:** Proposed next-stage plan; no segmentation inference has been run on this cohort. This document does not authorize modification of the locked dataset.

## 1. Immutable evaluation inputs

- Lock: `idc-mri-cohort-C-lock-1`, SHA-256 `66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd`.
- Active cases: only the 64 rows of `05_cohort_selection/lock/cohort_lock_manifest.csv` (44 patient identifiers, 20 pairs, 22 collections). The six rejected/superseded volumes are not evaluation data.
- Validate lock and file hashes before inference; use each model's pinned environment, weights and documented preprocessing from Step 1. Record software/weight identity, hardware, timings, output shape, status and logs. A reader pass is not an inference pass.
- Do not change the cohort because a model fails, produces an empty mask or disagrees with others. Preserve failures as outcomes. Corrections to a pipeline need prospective rules, versioning and consistent applicability, not selective post-result rescue.

## 2. Pre-inference decisions and implementation

| Priority | Required action | Why |
|---|---|---|
| 1 | Finalize common label correspondence for exact pinned model tasks/checkpoints using the Action Item 4 evidence and native output definitions. | Anatomically unequal labels can generate artificial disagreement. |
| 2 | Derive and test valid spatial support in native NIfTI space for each model's actual preprocessing and output mapping; use shared support for primary comparisons. | Estimated IMPACT-Seg grid coverage is below 99% in 24 volumes, worst MR069 at 84.09%. |
| 3 | Freeze organ visibility, partial coverage, empty mask, missing label and failed inference handling. | Absence from the image is different from segmentation failure or lack of a model label. |
| 4 | Define available uncertainty outputs and their interpretation by model. | Only IMPACT-Seg's default characterized pipeline exposes a fold-disagreement map; different ensemble configurations are not equivalent uncertainty estimates. |
| 5 | Specify metrics, denominators, aggregation and subgroup comparisons before inspecting results. | Prevent post hoc metric selection and pseudoreplication. |

### Label correspondence

Begin with exact harmonized structures supported by the pinned output dictionaries and documented definitions. Candidate abdominal structures include liver, spleen and left/right kidneys; candidate pelvic structures include bladder, sacrum and hip bones, subject to explicit definition/coverage checks. Other structures should enter only after the same scope check. VIBESegmentator's compartment borders, aortic wall and combined bowel label and IMPACT-Seg's common-iliac-vessel scope require special care. Approximate correspondence is not exact anatomical equivalence. If a defensible merged label is later proposed, prespecify the rule and present separately from exact-label analysis. Dedicated uterus, cervix, ovary and rectum labels are absent in the pinned models. Do not force all organs into all cases.

### Spatial-domain validation

The final input check estimates loss of 1–16% of voxels in 24 oblique volumes due to IMPACT-Seg's internal grid. Verify the actual support using the exact pinned preprocessing and inverse transforms rather than the estimate alone. For example, propagate a binary validity image through the documented spatial transforms using appropriate discrete-mask interpolation, compare known coordinates/corners and verify alignment with outputs. Do not infer support from nonzero segmentation labels: genuine background is not missing spatial support. Confirm whether other models also lose valid input extent. Freeze a common support mask for each volume based on verified domains, and retain the native-space support of each model for separate coverage reporting. Report the fraction of voxels excluded and whether relevant structures intersect excluded areas. If valid support cannot be established, stop the affected comparison rather than silently treating outside-grid voxels as background. For pairwise-only analyses, label the domain explicitly; do not mix all-four and pairwise denominators without disclosure.

### Other input observations

- MR040, MR053 and MR061 trigger VIBESegmentator's documented maximum-value rescaling (>10,000); preserve and log the pinned behavior.
- DICOM rescale information is recorded but not applied in MR002, MR020, MR037 and MR050, per the frozen reconstruction protocol. Verify appropriateness for MRI and document any proposed sensitivity analysis separately before changing inputs.
- MR040 is a T2 acquisition with TE 48 ms; retain its recorded status.
- Nine of 12 sagittal pelvic volumes are narrower than 180 mm; MR042 is 92 mm. Retain restricted coverage; apply per-structure visibility conventions.
- PAIR02, PAIR10 and PAIR14 have large anatomical displacement of uncertain cause. Compute inter-model agreement within each image and compare the resulting statistics within patient; do not directly calculate cross-sequence spatial overlap without a separate registered analysis.

## 3. Recommended first implementation step (not yet executed)

Create an evaluation protocol and a small, prespecified technical pilot on locked cases covering axial and non-axial inputs, an oblique case with estimated coverage loss, and a thick-slice case. Use the pilot only for pipeline validation, not selecting favorable evaluation cases. Freeze output mapping, validity masks, label correspondence and failure policy before the full 256 model–volume combinations. Any pilot outputs subsequently included in the evaluation must be regenerated or verified against the frozen final pipeline.

## 4. Proposed analysis framework

- Primary outcome: agreement between model masks on exact anatomically equivalent structures within the same valid imaged domain. With four models, up to six model pairs per eligible structure and volume. Do not call pairwise Dice or consensus agreement accuracy.
- Candidate metrics: Dice, surface-based distances with physical units and documented tolerances, volume differences; prespecify surface metric and empty-mask conventions. Report denominators and missingness per structure and pair. Treat one-empty versus both-empty, label unsupported, out-of-FOV and inference failure separately; two empty masks are not evidence of anatomical accuracy.
- Aggregate at the patient level or use patient-clustered analyses/resampling. Twenty patients contribute two volumes; do not count 64 volumes as 64 independent patients. Report region and acquisition subgroup results descriptively; strata of six are small. The paired T1/T2 analysis uses within-patient differences in per-image agreement, not direct unregistered mask overlap.
- Report collection-provenance comparisons as descriptive, not causal evidence of training leakage. The `ts_source_collection` and `other_collection` groups are defined by documented or inferred collection correspondence only: neither confirms series-level training exposure nor training independence. Collection, anatomy, acquisition and provenance are confounded. Field strength, vendor, resolution, contrast state and Dixon should be recorded as explanatory descriptors, not necessarily independent effects.
- Characterize uncertainty only where supported by actual outputs. A fold-disagreement map, ensemble variability, confidence and inter-model disagreement are different constructs. Document calibration limitations; reference-free agreement does not validate uncertainty as an error predictor.
- Record processing time, failure type, memory usage and coverage loss; retain all failed runs in the denominator of technical feasibility. Assess consistency rather than ranking accuracy.

## 5. Required reproducibility outputs

Evaluation run manifest with lock and input hashes; environment and weight checksums; configuration; run logs and failure records; native-space output metadata and support masks; label mapping/version; per-volume/per-structure/per-pair metrics; patient-aware summaries and figures. No new cohort draw or population characterization.

**Evidence:** final cohort report, lock manifest, `technical_qc_final_cohort.csv`, `technical_qc_final_pairs.csv`, final visual QC records and Step 1 characterization. Suggested analysis details are recommendations for the next workstream, not methods already executed or approved.
