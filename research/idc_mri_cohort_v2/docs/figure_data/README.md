# Figure data

Small source-derived tables for reproducibility of the five communication figures only. These are not the candidate sampling frame or evaluation manifests.

- `human_regions.csv`: human non-cadaver regional counts from the v0.3 `human_region_summary.csv` supplied in `cohort_design_v2_summary_v0.3.zip`; region rows overlap.
- `candidate_availability.csv`: patient availability and provenance from the integrated characterization report. Includes presumed recoverable regular-volume candidates; not image-confirmed eligibility.
- `selection_flow.csv`: selected series counts from Step 2A inventory, Step 4 design proposal and final cohort lock. This summarizes key stages, not every exclusion.
- `final_allocation.csv`: grouped volume counts from the final `cohort_lock_manifest.csv` by sampling row and provenance.
- `impactseg_coverage.csv`: anonymous volume codes and geometry-based estimate of native-grid coverage from `technical_qc_final_cohort.csv`. Not segmentation performance.

Run `python generate_figures.py` from the parent directory with pandas, numpy and matplotlib installed. The original scientific scripts and full frozen records remain in the local project and are to be packaged separately.
