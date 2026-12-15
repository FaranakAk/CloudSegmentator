-- Step 2A: complete series-level IDC MRI source population (IDC v25, idc-index-data 25.1.1).
-- Population filter: Modality = 'MR' ONLY. No filter on analysis_result_id, SOP class,
-- geometry validity, anatomy or acquisition characteristics.
-- Side tables are LEFT JOINed on SeriesInstanceUID (each verified unique on that key
-- before the join; see scripts/01_extract_population.py). The has_*_record flags separate
-- "no record in the side table" from "record present but attribute NULL/empty".
-- All raw values, array-valued attributes and every individual geometry-check flag are kept.
SELECT
    i.*,
    (mr.SeriesInstanceUID IS NOT NULL) AS has_mr_index_record,
    mr.* EXCLUDE (SeriesInstanceUID),
    (vg.SeriesInstanceUID IS NOT NULL) AS has_volume_geometry_record,
    vg.* EXCLUDE (SeriesInstanceUID),
    (ci.SeriesInstanceUID IS NOT NULL) AS has_contrast_record,
    ci.* EXCLUDE (SeriesInstanceUID)
FROM "index" AS i
LEFT JOIN mr_index              AS mr ON mr.SeriesInstanceUID = i.SeriesInstanceUID
LEFT JOIN volume_geometry_index AS vg ON vg.SeriesInstanceUID = i.SeriesInstanceUID
LEFT JOIN contrast_index        AS ci ON ci.SeriesInstanceUID = i.SeriesInstanceUID
WHERE i.Modality = 'MR'
ORDER BY i.collection_id, i.PatientID, i.StudyInstanceUID, i.SeriesInstanceUID
