-- Independent verification queries run on the hosted IDC MCP server (run_sql, read-only DuckDB),
-- IDC v25 / idc-index-data 25.1.1 / api 3.0.0b8 build 3c755f1, 2026-12-11.
-- Also run: get_idc_version(); build_cohort(terms={"Modality": ["MR"]}, page_size=1).
-- Responses: validation/mcp_verification_responses.json

-- [V1] totals, SOP classes, side-table record counts, geometry status and per-check failures
WITH p AS (SELECT i.*, (m.SeriesInstanceUID IS NOT NULL) has_mr, (v.SeriesInstanceUID IS NOT NULL) has_vg,
  (c.SeriesInstanceUID IS NOT NULL) has_ci, v.regularly_spaced_3d_volume r, v.single_orientation, v.orthogonal_orientation,
  v.unique_slice_positions, v.consistent_in_plane_row, v.consistent_in_plane_col, v.consistent_pixel_spacing,
  v.consistent_image_dimensions, v.uniform_slice_spacing, v.slice_spacing_mm
  FROM index i LEFT JOIN mr_index m USING (SeriesInstanceUID) LEFT JOIN volume_geometry_index v USING (SeriesInstanceUID)
  LEFT JOIN contrast_index c USING (SeriesInstanceUID) WHERE i.Modality='MR')
SELECT COUNT(*) series, COUNT(DISTINCT SeriesInstanceUID) series_distinct, COUNT(DISTINCT StudyInstanceUID) studies,
  COUNT(DISTINCT collection_id||'/'||PatientID) patients_collection_scoped, COUNT(DISTINCT PatientID) patient_ids_raw,
  COUNT(DISTINCT collection_id) collections, SUM(instanceCount) instances, ROUND(SUM(series_size_MB),3) size_MB,
  COUNT(*) FILTER (WHERE analysis_result_id IS NOT NULL) with_analysis_result_id,
  COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.4') sop_mr_image,
  COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.66') sop_raw,
  COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.7') sop_sc,
  COUNT(*) FILTER (WHERE has_mr) mr_index_records, COUNT(*) FILTER (WHERE has_vg) geometry_records,
  COUNT(*) FILTER (WHERE has_ci) contrast_records, COUNT(*) FILTER (WHERE r) geometry_pass,
  COUNT(*) FILTER (WHERE NOT r) geometry_fail, COUNT(*) FILTER (WHERE has_vg AND r IS NULL) geometry_indeterminate,
  COUNT(*) FILTER (WHERE NOT single_orientation) f_single_orientation,
  COUNT(*) FILTER (WHERE NOT orthogonal_orientation) f_orthogonal_orientation,
  COUNT(*) FILTER (WHERE NOT unique_slice_positions) f_unique_slice_positions,
  COUNT(*) FILTER (WHERE NOT consistent_in_plane_row) f_consistent_in_plane_row,
  COUNT(*) FILTER (WHERE NOT consistent_in_plane_col) f_consistent_in_plane_col,
  COUNT(*) FILTER (WHERE NOT consistent_pixel_spacing) f_consistent_pixel_spacing,
  COUNT(*) FILTER (WHERE NOT consistent_image_dimensions) f_consistent_image_dimensions,
  COUNT(*) FILTER (WHERE NOT uniform_slice_spacing) f_uniform_slice_spacing,
  COUNT(slice_spacing_mm) slice_spacing_available,
  COUNT(*) FILTER (WHERE BodyPartExamined IS NOT NULL AND trim(BodyPartExamined)<>'') bodypart_available,
  COUNT(*) FILTER (WHERE PatientAge IS NOT NULL AND trim(PatientAge)<>'') age_available
FROM p;

-- [V2] geometry arrays: empty-array vs NULL encoding by regularly_spaced_3d_volume
SELECT v.regularly_spaced_3d_volume r, COUNT(*) n, COUNT(v.ImageOrientationPatient) iop_nonnull,
  COUNT(*) FILTER (WHERE len(v.ImageOrientationPatient)=6) iop_len6, COUNT(*) FILTER (WHERE len(v.ImageOrientationPatient)=0) iop_len0,
  COUNT(v.origin_patient) op_nonnull, COUNT(*) FILTER (WHERE len(v.origin_patient)=3) op_len3,
  COUNT(v.slice_spacing_mm) ss, COUNT(v.obliquity_degrees) ob
FROM index i JOIN volume_geometry_index v USING (SeriesInstanceUID) WHERE i.Modality='MR' GROUP BY 1 ORDER BY 1;

-- [V3] per-collection counts (patients = distinct PatientID within collection)
SELECT collection_id, COUNT(*) n_series, COUNT(DISTINCT StudyInstanceUID) n_studies, COUNT(DISTINCT PatientID) n_patients,
  SUM(instanceCount) n_instances FROM index WHERE Modality='MR' GROUP BY 1 ORDER BY 1;

-- [V4] hierarchy quantiles, cross-collection PatientIDs, TS-MRI v2 source collections contribution
WITH sp AS (SELECT collection_id, PatientID, COUNT(*) n, COUNT(DISTINCT StudyInstanceUID) ns FROM index WHERE Modality='MR' GROUP BY 1,2),
     ss AS (SELECT StudyInstanceUID, COUNT(*) n FROM index WHERE Modality='MR' GROUP BY 1)
SELECT (SELECT median(n) FROM sp) series_per_patient_median, (SELECT quantile_cont(n,0.95) FROM sp) series_per_patient_p95,
  (SELECT max(n) FROM sp) series_per_patient_max, (SELECT median(ns) FROM sp) studies_per_patient_median,
  (SELECT quantile_cont(ns,0.95) FROM sp) studies_per_patient_p95, (SELECT max(ns) FROM sp) studies_per_patient_max,
  (SELECT median(n) FROM ss) series_per_study_median, (SELECT quantile_cont(n,0.95) FROM ss) series_per_study_p95,
  (SELECT max(n) FROM ss) series_per_study_max,
  (SELECT COUNT(*) FROM (SELECT PatientID FROM index WHERE Modality='MR' GROUP BY 1 HAVING COUNT(DISTINCT collection_id)>1)) patientids_multi_collection,
  (SELECT COUNT(*) FROM index WHERE Modality='MR' AND collection_id IN ('tcga_lihc','soft_tissue_sarcoma','cptac_ccrcc','tcga_blca','tcga_kirp','tcga_kirc','acrin_nsclc_fdg_pet','cptac_sar','cptac_pda','tcga_kich','tcga_sarc','cptac_luad','cptac_cm','covid_19_ny_sbu','cmb_lca','cmb_mml','cmb_crc','pseudo_phi_dicom_data')) ts_source_series,
  (SELECT COUNT(DISTINCT collection_id||'/'||PatientID) FROM index WHERE Modality='MR' AND collection_id IN ('tcga_lihc','soft_tissue_sarcoma','cptac_ccrcc','tcga_blca','tcga_kirp','tcga_kirc','acrin_nsclc_fdg_pet','cptac_sar','cptac_pda','tcga_kich','tcga_sarc','cptac_luad','cptac_cm','covid_19_ny_sbu','cmb_lca','cmb_mml','cmb_crc','pseudo_phi_dicom_data')) ts_source_patients;

-- [V5] SOP classes reported for MR series, and any index row whose class is an MR or Enhanced class
--      (index holds one SOP class per series; this does not test instance-level absence)
SELECT Modality, SOPClassUID, sop_class_name, COUNT(*) n FROM index
WHERE SOPClassUID LIKE '1.2.840.10008.5.1.4.1.1.4%' OR sop_class_name ILIKE '%enhanced%' OR Modality='MR'
GROUP BY ALL ORDER BY n DESC;

-- [V6] exact collection-level tumor_locations label: counts and geometry status
--      (responses: validation/mcp_tumor_location_responses.json; compared by scripts/05_tumor_location_summaries.py)
SELECT c.tumor_locations, COUNT(DISTINCT i.collection_id) n_collections, COUNT(*) n_series,
  COUNT(DISTINCT i.collection_id||'/'||i.PatientID) n_patients,
  COUNT(*) FILTER (WHERE v.regularly_spaced_3d_volume) n_pass,
  COUNT(*) FILTER (WHERE NOT v.regularly_spaced_3d_volume) n_fail,
  COUNT(*) FILTER (WHERE v.SeriesInstanceUID IS NOT NULL AND v.regularly_spaced_3d_volume IS NULL) n_indeterminate,
  COUNT(*) FILTER (WHERE v.SeriesInstanceUID IS NULL) n_no_record
FROM index i LEFT JOIN collections_index c USING (collection_id) LEFT JOIN volume_geometry_index v USING (SeriesInstanceUID)
WHERE i.Modality='MR' GROUP BY 1 ORDER BY n_series DESC, 1;
