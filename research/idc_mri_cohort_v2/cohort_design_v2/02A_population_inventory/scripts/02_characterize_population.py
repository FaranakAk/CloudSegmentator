"""Step 2A-2: characterize the IDC v25 MRI source population (descriptive only).

Reads idc_mri_population.parquet (from 01_extract_population.py) plus collections_index,
seg_index and rtstruct_index (idc-index-data 25.1.1). No filtering, classification or
exclusion is performed; every table describes the complete population.

Outputs (top level)
  collection_summary.csv, population_hierarchy_summary.csv, sop_class_summary.csv,
  metadata_availability.csv, geometry_summary.csv
Outputs (supporting/)
  metadata_availability_by_collection.csv, metadata_availability_by_sop_class.csv,
  value_distributions.csv, numeric_distributions.csv,
  geometry_failure_combinations.csv, geometry_by_collection.csv,
  mr_image_storage_without_geometry_record.csv,
  patientid_cross_collection.csv, patientid_namespace_by_collection.csv,
  ts_mri_v2_source_collections_contribution.csv,
  derived_object_references_summary.csv, mr_series_derived_object_references.parquet
Outputs (validation/)
  geometry_and_identity_consistency_checks.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (GEOMETRY_CHECKS, POPULATION_PARQUET, STEP_DIR, SUPPORTING, VALIDATION,
                     get_client)

QUANTILES = [("p05", .05), ("p25", .25), ("median", .50), ("p75", .75), ("p90", .90),
             ("p95", .95), ("p99", .99)]


def write(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
    print(f"wrote {path.relative_to(STEP_DIR)} ({len(df)} rows)")


def dist_row(values: pd.Series, **labels) -> dict:
    v = pd.to_numeric(values, errors="coerce").dropna().astype(float)
    row = dict(labels)
    row.update({"n_units": int(v.size), "mean": round(v.mean(), 3) if v.size else None,
                "sd": round(v.std(ddof=1), 3) if v.size > 1 else None,
                "min": v.min() if v.size else None})
    for name, q in QUANTILES:
        row[name] = float(np.quantile(v, q)) if v.size else None
    row["max"] = v.max() if v.size else None
    return row


# ---------------------------------------------------------------------------------------
# attribute catalogue for metadata availability: (attribute, source table, kind, C-tags, note)
# kind: str | num | list | bool ; record flag decides "no record" for side tables
ATTRS = [
    # hierarchy / identity
    ("collection_id", "index", "str", "H; C1", "Collection membership; C1 training provenance is collection-level and descriptive only."),
    ("PatientID", "index", "str", "H", "Unique only within a collection (index definition); 89 PatientIDs recur across two collections."),
    ("StudyInstanceUID", "index", "str", "H", ""),
    ("SeriesInstanceUID", "index", "str", "H", ""),
    ("StudyDate", "index", "str", "H", "De-identified (shifted) dates; not comparable across collections."),
    ("SeriesDate", "index", "str", "H", "De-identified dates."),
    ("SeriesNumber", "index", "str", "H; C16", ""),
    ("instanceCount", "index", "num", "H; C9; C18", "Instances per series (for single-frame MR = slices, except mixed-SOP series)."),
    ("series_size_MB", "index", "num", "C18", "MB = 10^6 bytes (idc_index.sql: SUM(instance_size)/1000000). Stored size, not decompressed voxel count."),
    ("SOPClassUID", "index", "str", "C9", "ANY_VALUE per series in index; series can mix SOP classes (at least one here does), so other classes may be present at instance level."),
    ("analysis_result_id", "index", "str", "H", "NULL = the series is not associated with an IDC analysis result. It does not establish that DICOM ImageType is ORIGINAL, nor that the images are unprocessed."),
    ("source_DOI", "index", "str", "H; C1", ""),
    ("license_short_name", "index", "str", "-", ""),
    ("series_init_idc_version", "index", "num", "-", ""),
    # C2 anatomy / FOV
    ("BodyPartExamined", "index", "str", "C2", "Free-text/defined-term DICOM attribute; known to be unreliable; completeness is not correctness."),
    ("StudyDescription", "index", "str", "C2; C6; C8", "Free text; institution- and vendor-specific."),
    ("SeriesDescription", "index", "str", "C2; C6; C7; C8; C9; C16", "Free text; institution- and vendor-specific; not a controlled vocabulary."),
    # C3 / C11 geometry
    ("ImageOrientationPatient", "volume_geometry_index", "list", "C3", "Empty array unless regularly_spaced_3d_volume (documented as NULL; stored as empty array)."),
    ("origin_patient", "volume_geometry_index", "list", "C2; C16", "Empty array unless regularly_spaced_3d_volume."),
    ("obliquity_degrees", "volume_geometry_index", "num", "C3; C11", "Angle between slice normal and nearest cardinal axis; populated for every geometry record including failing ones; meaning is uncertain when single_orientation is FALSE."),
    ("slice_spacing_mm", "volume_geometry_index", "num", "C4; C18", "Spacing between slice planes from positions; NULL unless regularly_spaced_3d_volume; NOT SliceThickness."),
    ("regularly_spaced_3d_volume", "volume_geometry_index", "bool", "C11", "NULL = indeterminate (742 of 743 such series are single-instance)."),
    # C4 / C5 / C18
    ("MRAcquisitionType", "mr_index", "str", "C4", "ANY_VALUE over instances."),
    ("SliceThickness", "mr_index", "num", "C4", "Nominal slab thickness; ANY_VALUE; SpacingBetweenSlices is not indexed."),
    ("PixelSpacing_row_mm", "mr_index", "num", "C5; C18", "ANY_VALUE; consistency across instances is checked by consistent_pixel_spacing."),
    ("PixelSpacing_col_mm", "mr_index", "num", "C5; C18", "ANY_VALUE."),
    ("Rows", "mr_index", "num", "C5; C18", "ANY_VALUE."),
    ("Columns", "mr_index", "num", "C5; C18", "ANY_VALUE."),
    # C6 sequence
    ("ScanningSequence", "mr_index", "list", "C6", "Multi-valued DICOM attribute; ANY_VALUE over instances."),
    ("SequenceVariant", "mr_index", "list", "C6", "Multi-valued; ANY_VALUE."),
    ("SequenceName", "mr_index", "str", "C6; C7", "Vendor-specific string."),
    ("EchoTime", "mr_index", "list", "C6; C10", "Distinct per-instance values (array length >1 = multiple echo times in series)."),
    ("RepetitionTime", "mr_index", "num", "C6", "ANY_VALUE; units nominally ms."),
    ("InversionTime", "mr_index", "num", "C6", "Populated only for IR sequences per index definition; absence is not evidence of non-IR."),
    ("FlipAngle", "mr_index", "num", "C6", "ANY_VALUE."),
    ("EchoTrainLength", "mr_index", "num", "C6", "ANY_VALUE."),
    ("PixelBandwidth", "mr_index", "num", "C6", "ANY_VALUE."),
    ("DiffusionBValue", "mr_index", "list", "C6; C10", "Distinct per-instance values; empty array for series without DiffusionBValue; vendor private b-value tags not indexed."),
    ("NumberOfTemporalPositions", "mr_index", "num", "C10", "Populated for dynamic series per definition; values >1 do not verify a multi-volume series, and absence is not evidence of a static one."),
    ("ImagedNucleus", "mr_index", "str", "C6", ""),
    # C8 contrast
    ("ContrastBolusAgent", "contrast_index", "list", "C8", "contrast_index holds only series with >=1 non-null contrast attribute; absence of a record is NOT evidence of non-contrast imaging."),
    ("ContrastBolusIngredient", "contrast_index", "list", "C8", "As above."),
    ("ContrastBolusRoute", "contrast_index", "list", "C8", "As above."),
    # C12 / C13 / C14 / C15 / C16
    ("MagneticFieldStrength", "mr_index", "num", "C12", "Nominal Tesla; ANY_VALUE. 9,430 values of 15000 are hypothesized, not verified, to be gauss."),
    ("ImagingFrequency", "mr_index", "num", "C12", "Nominal MHz. Values >1e6 occur in some series with field 15000; their unit is unverified."),
    ("Manufacturer", "index", "str", "C13", "Spelling variants of the same vendor are not harmonized."),
    ("ManufacturerModelName", "index", "str", "C13", "Not harmonized."),
    ("PhotometricInterpretation", "index", "str", "C14", "Comma-separated if mixed within series."),
    ("PixelRepresentation", "index", "str", "C14", "Signed/unsigned; BitsStored and RescaleSlope/Intercept are not indexed."),
    ("TransferSyntaxUID", "index", "str", "C14", "Encoding only."),
    ("PatientAge", "index", "str", "C15", "DICOM AS string (e.g. 045Y); may be removed or capped by de-identification."),
    ("PatientSex", "index", "str", "C15", ""),
    ("ReceiveCoilName", "mr_index", "str", "C16", "Vendor-specific coil naming."),
]
RECORD_FLAG = {"index": None, "mr_index": "has_mr_index_record",
               "volume_geometry_index": "has_volume_geometry_record",
               "contrast_index": "has_contrast_record"}


def avail_expr(col: str, kind: str, table: str) -> tuple[str, str, str]:
    """SQL boolean expressions: (null_in_record, empty_in_record, available)."""
    c = f'"{col}"'
    rec = RECORD_FLAG[table]
    rec_ok = f"{rec}" if rec else "TRUE"
    if kind == "str":
        empty = f"({c} IS NOT NULL AND trim(CAST({c} AS VARCHAR)) = '')"
    elif kind == "num":
        empty = f"({c} IS NOT NULL AND isnan(CAST({c} AS DOUBLE)))"
    elif kind == "list":
        empty = (f"({c} IS NOT NULL AND len(list_filter({c}, e -> e IS NOT NULL AND "
                 f"trim(CAST(e AS VARCHAR)) <> '')) = 0)")
    elif kind == "bool":
        empty = "FALSE"
    else:
        raise ValueError(kind)
    null = f"({rec_ok} AND {c} IS NULL)"
    empty = f"({rec_ok} AND {empty})"
    avail = f"({rec_ok} AND {c} IS NOT NULL AND NOT {empty})"
    return null, empty, avail


def value_text(col: str, kind: str) -> str:
    c = f'"{col}"'
    if kind == "list":
        return f"array_to_string(list_transform({c}, e -> CAST(e AS VARCHAR)), '\\\\')"
    return f"CAST({c} AS VARCHAR)"


def main() -> None:
    client = get_client()
    for t in ["seg_index", "rtstruct_index"]:
        client.fetch_index(t)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW pop0 AS SELECT * FROM read_parquet('{POPULATION_PARQUET.as_posix()}')")
    for t in ["collections_index", "seg_index", "rtstruct_index", "index"]:
        con.register(t, getattr(client, t))
    q = lambda s: con.execute(s).df()
    con.execute("""CREATE TABLE coll AS SELECT collection_id, collection_name, species, cancer_types,
                   tumor_locations FROM collections_index""")
    con.execute("""CREATE TABLE pop AS SELECT p.*, coll.species, coll.collection_name,
                   coll.cancer_types, coll.tumor_locations,
                   p.collection_id || '/' || p.PatientID AS patient_key
                   FROM pop0 p LEFT JOIN coll USING (collection_id)""")
    n_pop = con.execute("SELECT COUNT(*) FROM pop").fetchone()[0]
    assert n_pop == 127798, n_pop

    # ---- derived-object references (SEG / RTSTRUCT pointing at MR series) ----------------
    refs = q("""
        WITH s AS (SELECT s.segmented_SeriesInstanceUID uid, 'SEG' obj, d.analysis_result_id ar,
                          d.collection_id dcoll, s.AlgorithmType algtype
                   FROM seg_index s JOIN "index" d USING (SeriesInstanceUID)),
             r AS (SELECT r.referenced_SeriesInstanceUID uid, 'RTSTRUCT' obj, d.analysis_result_id ar,
                          d.collection_id dcoll, NULL algtype
                   FROM rtstruct_index r JOIN "index" d USING (SeriesInstanceUID)),
             u AS (SELECT * FROM s UNION ALL SELECT * FROM r)
        SELECT u.* FROM u JOIN pop p ON p.SeriesInstanceUID = u.uid""")
    con.register("refs", refs)
    per_series_refs = q("""SELECT uid AS SeriesInstanceUID,
            COUNT(*) FILTER (WHERE obj='SEG') n_seg_referencing,
            COUNT(*) FILTER (WHERE obj='RTSTRUCT') n_rtstruct_referencing,
            list_sort(list(DISTINCT coalesce(ar, '(no analysis_result_id; collection: ' || dcoll || ')'))) AS referencing_sources,
            list_sort(list(DISTINCT algtype) FILTER (WHERE algtype IS NOT NULL)) AS seg_algorithm_types
        FROM refs GROUP BY 1 ORDER BY 1""")
    per_series_refs.to_parquet(SUPPORTING / "mr_series_derived_object_references.parquet", index=False)
    print(f"wrote supporting/mr_series_derived_object_references.parquet ({len(per_series_refs)} rows)")
    con.register("psr", per_series_refs)
    ref_summary = q("""SELECT obj AS derived_object, coalesce(ar, '(no analysis_result_id)') AS analysis_result_id,
            dcoll AS derived_object_collection_id, coalesce(algtype, '') AS seg_algorithm_type,
            COUNT(*) n_derived_series, COUNT(DISTINCT uid) n_mr_series_referenced
        FROM refs GROUP BY ALL ORDER BY n_derived_series DESC, 1, 2, 3, 4""")
    write(ref_summary, SUPPORTING / "derived_object_references_summary.csv")
    con.execute("""CREATE TABLE pop2 AS SELECT p.*, coalesce(psr.n_seg_referencing,0) n_seg_ref,
                   coalesce(psr.n_rtstruct_referencing,0) n_rt_ref FROM pop p LEFT JOIN psr USING (SeriesInstanceUID)""")

    # ---- hierarchy ------------------------------------------------------------------------
    scopes = {
        "all_MR_series": "TRUE",
        "species_Human": "species = 'Human'",
        "species_non_Human": "species IS DISTINCT FROM 'Human'",
        "ts_mri_v2_source_collections": "c1_ts_mri_v2_source_collection",
        "other_collections": "NOT c1_ts_mri_v2_source_collection",
        "sop_MR_Image_Storage": "sop_class_name = 'MR Image Storage'",
    }
    hrows = []
    for scope, cond in scopes.items():
        t = q(f"""SELECT COUNT(*) series, COUNT(DISTINCT StudyInstanceUID) studies,
                  COUNT(DISTINCT patient_key) patients_collection_scoped,
                  COUNT(DISTINCT PatientID) patient_ids_raw, COUNT(DISTINCT collection_id) collections,
                  SUM(instanceCount) instances, SUM(series_size_MB) size_MB FROM pop2 WHERE {cond}""").iloc[0]
        for k, v in t.items():
            hrows.append({"section": "total", "scope": scope, "metric": k,
                          "value": round(float(v), 3) if k == "size_MB" else int(v)})
        hrows.append({"section": "total", "scope": scope, "metric": "size_TB",
                      "value": round(float(t["size_MB"]) / 1e6, 4)})
        hrows.append({"section": "total", "scope": scope, "metric": "pct_of_all_MR_series",
                      "value": round(100 * int(t["series"]) / n_pop, 3)})
        sp = q(f"SELECT patient_key, COUNT(*) n FROM pop2 WHERE {cond} GROUP BY 1")["n"]
        stp = q(f"SELECT patient_key, COUNT(DISTINCT StudyInstanceUID) n FROM pop2 WHERE {cond} GROUP BY 1")["n"]
        sst = q(f"SELECT StudyInstanceUID, COUNT(*) n FROM pop2 WHERE {cond} GROUP BY 1")["n"]
        ips = q(f"SELECT instanceCount n FROM pop2 WHERE {cond}")["n"]
        cps = q(f"SELECT collection_id, COUNT(*) n FROM pop2 WHERE {cond} GROUP BY 1")["n"]
        for metric, vals, unit in [("series_per_patient", sp, "patient (collection_id, PatientID)"),
                                   ("studies_per_patient", stp, "patient (collection_id, PatientID)"),
                                   ("series_per_study", sst, "study"),
                                   ("instances_per_series", ips, "series"),
                                   ("series_per_collection", cps, "collection")]:
            hrows.append(dist_row(vals, section="distribution", scope=scope, metric=metric, unit=unit))
    hier = pd.DataFrame(hrows)
    cols = ["section", "scope", "metric", "unit", "value", "n_units", "mean", "sd", "min"] + \
        [n for n, _ in QUANTILES] + ["max"]
    write(hier.reindex(columns=cols), STEP_DIR / "population_hierarchy_summary.csv")

    # ---- PatientID namespace / collisions -------------------------------------------------------
    cross = q("""
        WITH x AS (SELECT PatientID FROM pop2 GROUP BY 1 HAVING COUNT(DISTINCT collection_id) > 1)
        SELECT p.PatientID, p.collection_id, p.species,
               COUNT(DISTINCT p.StudyInstanceUID) n_studies, COUNT(*) n_series,
               string_agg(DISTINCT coalesce(p.PatientSex,'<NULL>'), ';' ORDER BY coalesce(p.PatientSex,'<NULL>')) sexes,
               string_agg(DISTINCT coalesce(p.PatientAge,'<NULL>'), ';' ORDER BY coalesce(p.PatientAge,'<NULL>')) ages,
               string_agg(DISTINCT coalesce(p.StudyDate,'<NULL>'), ';' ORDER BY coalesce(p.StudyDate,'<NULL>')) study_dates
        FROM pop2 p JOIN x USING (PatientID) GROUP BY ALL ORDER BY 1, 2""")
    # evidence of same-subject: study dates / sex / age shared between the two collections
    ev = []
    for pid, g in cross.groupby("PatientID"):
        dates = [set(s.split(";")) for s in g["study_dates"]]
        sexes = [set(s.split(";")) for s in g["sexes"]]
        ages = [set(s.split(";")) for s in g["ages"]]
        ev.append({"PatientID": pid,
                   "collections": ";".join(g["collection_id"]),
                   "shares_any_StudyDate": bool(set.intersection(*dates) - {"<NULL>"}),
                   "PatientSex_consistent": len(set.union(*sexes) - {"<NULL>", ""}) <= 1,
                   "shares_any_PatientAge": bool(set.intersection(*ages) - {"<NULL>", ""})})
    ev = pd.DataFrame(ev)
    cross = cross.merge(ev, on="PatientID")
    write(cross, SUPPORTING / "patientid_cross_collection.csv")

    ns = q("""
        WITH pids AS (SELECT collection_id, PatientID, COUNT(DISTINCT collection_id) OVER (PARTITION BY PatientID) ncoll
                      FROM (SELECT DISTINCT collection_id, PatientID FROM pop2))
        SELECT collection_id, COUNT(*) n_patient_ids,
               COUNT(*) FILTER (WHERE ncoll > 1) n_ids_shared_with_other_collection,
               MIN(length(PatientID)) id_len_min, MAX(length(PatientID)) id_len_max,
               COUNT(*) FILTER (WHERE PatientID <> trim(PatientID)) n_ids_with_whitespace,
               COUNT(*) FILTER (WHERE regexp_full_match(PatientID, '[0-9]+')) n_ids_numeric_only,
               list(PatientID ORDER BY PatientID)[1:3] examples
        FROM pids GROUP BY 1 ORDER BY 1""")
    # longest common prefix per collection
    lcp = {}
    for cid, g in q("SELECT DISTINCT collection_id, PatientID FROM pop2").groupby("collection_id"):
        ids = sorted(g["PatientID"])
        a, b = ids[0], ids[-1]
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        lcp[cid] = a[:k]
    ns["longest_common_prefix"] = ns["collection_id"].map(lcp)
    ns["examples"] = ns["examples"].map(lambda l: ";".join(l))
    # case-insensitive / whitespace-normalised collisions across the whole MR population
    norm = q("""SELECT COUNT(DISTINCT PatientID) raw, COUNT(DISTINCT upper(trim(PatientID))) normalised,
                COUNT(DISTINCT collection_id||'/'||PatientID) coll_scoped,
                COUNT(DISTINCT collection_id||'/'||upper(trim(PatientID))) coll_scoped_normalised FROM pop2""")
    write(ns, SUPPORTING / "patientid_namespace_by_collection.csv")
    print("PatientID normalisation check:", norm.to_dict("records"))

    # ---- SOP class summary -------------------------------------------------------------------
    sop = q(f"""SELECT SOPClassUID, sop_class_name, COUNT(*) n_series,
            ROUND(100.0*COUNT(*)/{n_pop}, 3) pct_series, COUNT(DISTINCT StudyInstanceUID) n_studies,
            COUNT(DISTINCT patient_key) n_patients, COUNT(DISTINCT collection_id) n_collections,
            SUM(instanceCount) n_instances, ROUND(SUM(series_size_MB)/1000, 3) size_GB,
            COUNT(*) FILTER (WHERE analysis_result_id IS NOT NULL) n_series_with_analysis_result_id,
            COUNT(*) FILTER (WHERE has_mr_index_record) n_mr_index_record,
            COUNT(*) FILTER (WHERE has_volume_geometry_record) n_volume_geometry_record,
            COUNT(*) FILTER (WHERE regularly_spaced_3d_volume) n_geometry_all_checks_pass,
            COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume) n_geometry_failed,
            COUNT(*) FILTER (WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL) n_geometry_indeterminate,
            COUNT(*) FILTER (WHERE has_contrast_record) n_contrast_record,
            COUNT(*) FILTER (WHERE instanceCount = 1) n_single_instance,
            COUNT(*) FILTER (WHERE n_seg_ref > 0) n_series_referenced_by_SEG,
            COUNT(*) FILTER (WHERE n_rt_ref > 0) n_series_referenced_by_RTSTRUCT,
            string_agg(DISTINCT PhotometricInterpretation, ';' ORDER BY PhotometricInterpretation) photometric_values,
            list(DISTINCT collection_id ORDER BY collection_id) collections
        FROM pop2 GROUP BY 1, 2 ORDER BY n_series DESC""")
    sop["collections"] = sop["collections"].map(lambda l: ";".join(l))
    write(sop, STEP_DIR / "sop_class_summary.csv")

    # ---- collection summary ----------------------------------------------------------------------
    cs = q(f"""SELECT collection_id, any_value(collection_name) collection_name, any_value(species) species,
            any_value(cancer_types) cancer_types, any_value(tumor_locations) tumor_locations,
            bool_or(c1_ts_mri_v2_source_collection) ts_mri_v2_source_collection,
            any_value(c1_mapping_basis) ts_mapping_basis,
            COUNT(*) n_series, COUNT(DISTINCT StudyInstanceUID) n_studies,
            COUNT(DISTINCT PatientID) n_patients, SUM(instanceCount) n_instances,
            ROUND(SUM(series_size_MB)/1000, 3) size_GB,
            COUNT(*) FILTER (WHERE sop_class_name='MR Image Storage') n_mr_image_storage,
            COUNT(*) FILTER (WHERE sop_class_name='Raw Data Storage') n_raw_data_storage,
            COUNT(*) FILTER (WHERE sop_class_name='Secondary Capture Image Storage') n_secondary_capture,
            COUNT(*) FILTER (WHERE has_mr_index_record) n_mr_index_record,
            COUNT(*) FILTER (WHERE has_volume_geometry_record) n_geometry_record,
            COUNT(*) FILTER (WHERE regularly_spaced_3d_volume) n_geometry_pass,
            COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume) n_geometry_fail,
            COUNT(*) FILTER (WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL) n_geometry_indeterminate,
            COUNT(*) FILTER (WHERE has_contrast_record) n_contrast_record,
            COUNT(*) FILTER (WHERE n_seg_ref > 0) n_series_referenced_by_SEG,
            COUNT(*) FILTER (WHERE n_rt_ref > 0) n_series_referenced_by_RTSTRUCT,
            string_agg(DISTINCT license_short_name, ';' ORDER BY license_short_name) licenses,
            MIN(series_init_idc_version) first_idc_version_min, MAX(series_init_idc_version) first_idc_version_max
        FROM pop2 GROUP BY 1""")
    sp_med = q("""SELECT collection_id, median(n) median_series_per_patient, max(n) max_series_per_patient FROM
                  (SELECT collection_id, PatientID, COUNT(*) n FROM pop2 GROUP BY 1,2) GROUP BY 1""")
    ss_med = q("""SELECT collection_id, median(n) median_series_per_study, max(n) max_series_per_study FROM
                  (SELECT collection_id, StudyInstanceUID, COUNT(*) n FROM pop2 GROUP BY 1,2) GROUP BY 1""")
    shared = ns[["collection_id", "n_ids_shared_with_other_collection"]]
    cs = cs.merge(sp_med, on="collection_id").merge(ss_med, on="collection_id").merge(shared, on="collection_id")
    cs = cs.sort_values(["n_series", "collection_id"], ascending=[False, True]).reset_index(drop=True)
    cs.insert(0, "rank_by_series", np.arange(1, len(cs) + 1))
    tot_series, tot_pat, tot_size = cs.n_series.sum(), cs.n_patients.sum(), cs.size_GB.sum()
    cs.insert(cs.columns.get_loc("n_series") + 1, "pct_series", (100 * cs.n_series / tot_series).round(3))
    cs.insert(cs.columns.get_loc("pct_series") + 1, "cum_pct_series", (100 * cs.n_series.cumsum() / tot_series).round(3))
    cs.insert(cs.columns.get_loc("n_patients") + 1, "pct_patients", (100 * cs.n_patients / tot_pat).round(3))
    cs.insert(cs.columns.get_loc("size_GB") + 1, "pct_size", (100 * cs.size_GB / tot_size).round(3))
    for c in ["n_mr_index_record", "n_geometry_record", "n_geometry_pass", "n_contrast_record"]:
        cs["pct_" + c[2:]] = (100 * cs[c] / cs.n_series).round(2)
    write(cs, STEP_DIR / "collection_summary.csv")

    # ---- training-source collections contribution -----------------------------------------------
    ts = cs[cs.ts_mri_v2_source_collection][["collection_id", "collection_name", "ts_mapping_basis", "species",
                                             "n_series", "pct_series", "n_studies", "n_patients", "pct_patients",
                                             "n_instances", "size_GB", "n_mr_image_storage",
                                             "n_geometry_pass", "rank_by_series"]].copy()
    tot = {"collection_id": "TOTAL (18 collections)", "n_series": ts.n_series.sum(),
           "pct_series": round(100 * ts.n_series.sum() / n_pop, 3), "n_studies": ts.n_studies.sum(),
           "n_patients": ts.n_patients.sum(), "pct_patients": round(100 * ts.n_patients.sum() / tot_pat, 3),
           "n_instances": ts.n_instances.sum(), "size_GB": round(ts.size_GB.sum(), 3),
           "n_mr_image_storage": ts.n_mr_image_storage.sum(), "n_geometry_pass": ts.n_geometry_pass.sum()}
    # subtotals by the basis of the citation -> IDC collection mapping
    subs = []
    for basis in ["DOCUMENTED", "INFERENCE"]:
        b = ts[ts.ts_mapping_basis.str.startswith(basis)]
        subs.append({"collection_id": f"SUBTOTAL {basis} mapping ({len(b)} collections)", "ts_mapping_basis": basis,
                     "n_series": b.n_series.sum(), "pct_series": round(100 * b.n_series.sum() / n_pop, 3),
                     "n_studies": b.n_studies.sum(), "n_patients": b.n_patients.sum(),
                     "pct_patients": round(100 * b.n_patients.sum() / tot_pat, 3), "n_instances": b.n_instances.sum(),
                     "size_GB": round(b.size_GB.sum(), 3), "n_mr_image_storage": b.n_mr_image_storage.sum(),
                     "n_geometry_pass": b.n_geometry_pass.sum()})
    ts = pd.concat([ts, pd.DataFrame(subs + [tot])], ignore_index=True)
    write(ts, SUPPORTING / "ts_mri_v2_source_collections_contribution.csv")

    # ---- metadata availability -----------------------------------------------------------------
    arows, by_coll, by_sop, vdist = [], [], [], []
    for col, table, kind, ctags, note in ATTRS:
        null, empty, avail = avail_expr(col, kind, table)
        rec = RECORD_FLAG[table]
        no_rec = f"NOT {rec}" if rec else "FALSE"
        vt = value_text(col, kind)
        r = q(f"""SELECT COUNT(*) n, COUNT(*) FILTER (WHERE {no_rec}) no_rec,
                  COUNT(*) FILTER (WHERE {null}) n_null, COUNT(*) FILTER (WHERE {empty}) n_empty,
                  COUNT(*) FILTER (WHERE {avail}) n_av,
                  COUNT(DISTINCT CASE WHEN {avail} THEN {vt} END) n_distinct
                  FROM pop2""").iloc[0]
        dtype = con.execute(f'SELECT typeof("{col}") FROM pop2 LIMIT 1').fetchone()[0]
        top = q(f"""SELECT {vt} v, COUNT(*) n FROM pop2 WHERE {avail} GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""")
        row = {"attribute": col, "characteristics": ctags, "source_table": table, "duckdb_type": dtype,
               "n_population": int(r.n), "n_no_index_record": int(r.no_rec),
               "n_record_value_null": int(r.n_null), "n_record_value_empty": int(r.n_empty),
               "n_available": int(r.n_av), "pct_available": round(100 * r.n_av / r.n, 3),
               "pct_available_among_records": round(100 * r.n_av / (r.n - r.no_rec), 3) if r.n - r.no_rec else None,
               "n_distinct_values": int(r.n_distinct),
               "top_values": " | ".join(f"{v} ({n})" for v, n in zip(top.v, top.n)),
               "interpretation_note": note}
        if kind == "num":
            s = q(f"""SELECT MIN(CAST("{col}" AS DOUBLE)) mn, quantile_cont(CAST("{col}" AS DOUBLE), 0.01) p01,
                      median(CAST("{col}" AS DOUBLE)) med, quantile_cont(CAST("{col}" AS DOUBLE), 0.99) p99,
                      MAX(CAST("{col}" AS DOUBLE)) mx,
                      COUNT(*) FILTER (WHERE CAST("{col}" AS DOUBLE) = 0) n0,
                      COUNT(*) FILTER (WHERE CAST("{col}" AS DOUBLE) < 0) nneg
                      FROM pop2 WHERE {avail}""").iloc[0]
            row.update({"num_min": s.mn, "num_p01": s.p01, "num_median": s.med, "num_p99": s.p99,
                        "num_max": s.mx, "num_n_zero": int(s.n0), "num_n_negative": int(s.nneg)})
        if kind == "list":
            s = q(f"""SELECT COUNT(*) FILTER (WHERE len("{col}") > 1) n_multi FROM pop2 WHERE {avail}""").iloc[0]
            row["list_n_multivalued"] = int(s.n_multi)
        arows.append(row)
        for grp, out in [("collection_id", by_coll), ("sop_class_name", by_sop)]:
            g = q(f"""SELECT {grp} grp, COUNT(*) n, COUNT(*) FILTER (WHERE {no_rec}) n_no_index_record,
                      COUNT(*) FILTER (WHERE {null}) n_record_value_null,
                      COUNT(*) FILTER (WHERE {empty}) n_record_value_empty,
                      COUNT(*) FILTER (WHERE {avail}) n_available FROM pop2 GROUP BY 1 ORDER BY 1""")
            g.insert(0, "attribute", col)
            g["pct_available"] = (100 * g.n_available / g.n).round(2)
            out.append(g.rename(columns={"grp": grp}))
    av = pd.DataFrame(arows)
    write(av, STEP_DIR / "metadata_availability.csv")
    write(pd.concat(by_coll), SUPPORTING / "metadata_availability_by_collection.csv")
    write(pd.concat(by_sop), SUPPORTING / "metadata_availability_by_sop_class.csv")

    # ---- raw value distributions (categorical, top 50) -------------------------------------------
    cat_attrs = [("BodyPartExamined", "str"), ("Manufacturer", "str"), ("ManufacturerModelName", "str"),
                 ("MRAcquisitionType", "str"), ("ScanningSequence", "list"), ("SequenceVariant", "list"),
                 ("SequenceName", "str"), ("MagneticFieldStrength", "num"), ("ImagedNucleus", "str"),
                 ("ContrastBolusAgent", "list"), ("ContrastBolusIngredient", "list"), ("ContrastBolusRoute", "list"),
                 ("PatientSex", "str"), ("PatientAge", "str"), ("PhotometricInterpretation", "str"),
                 ("PixelRepresentation", "str"), ("transfer_syntax_name", "str"), ("license_short_name", "str"),
                 ("NumberOfTemporalPositions", "num"), ("ReceiveCoilName", "str"), ("SeriesDescription", "str"),
                 ("StudyDescription", "str"), ("species", "str")]
    for col, kind in cat_attrs:
        vt = value_text(col, kind)
        d = q(f"""SELECT coalesce({vt}, '<NULL>') AS value, COUNT(*) n_series,
                  COUNT(DISTINCT collection_id) n_collections FROM pop2 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 50""")
        d.insert(0, "attribute", col)
        d["pct_series"] = (100 * d.n_series / n_pop).round(3)
        d["rank"] = np.arange(1, len(d) + 1)
        vdist.append(d)
    # array-length distributions (multi-value structure)
    for col in ["EchoTime", "DiffusionBValue", "ScanningSequence", "SequenceVariant", "ContrastBolusAgent"]:
        d = q(f"""SELECT CASE WHEN "{col}" IS NULL THEN '<NULL>' ELSE 'len=' || len("{col}") END AS value,
                  COUNT(*) n_series, COUNT(DISTINCT collection_id) n_collections FROM pop2 GROUP BY 1 ORDER BY 2 DESC, 1""")
        d.insert(0, "attribute", col + " [array length]")
        d["pct_series"] = (100 * d.n_series / n_pop).round(3)
        d["rank"] = np.arange(1, len(d) + 1)
        vdist.append(d)
    write(pd.concat(vdist), SUPPORTING / "value_distributions.csv")

    # numeric binned distributions (descriptive bins only)
    bins = {"SliceThickness": [0, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 1e9],
            "slice_spacing_mm": [0, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 1e9],
            "PixelSpacing_row_mm": [0, 0.5, 0.75, 1, 1.25, 1.5, 2, 3, 1e9],
            "Rows": [0, 128, 192, 256, 320, 384, 448, 512, 768, 1024, 1e9],
            "instanceCount": [0, 1, 3, 10, 20, 40, 80, 160, 320, 640, 1e9],
            "MagneticFieldStrength": [0, 0.5, 1.0, 1.4, 1.6, 2.9, 3.1, 7.1, 1e9],
            "obliquity_degrees": [-1e-9, 0, 1, 5, 15, 30, 45, 90]}
    nd = []
    for col, b in bins.items():
        v = q(f'SELECT CAST("{col}" AS DOUBLE) v FROM pop2')["v"]
        lab = pd.cut(v, bins=b, right=True, include_lowest=False)
        cnt = lab.value_counts(sort=False, dropna=False)
        for k, n in cnt.items():
            nd.append({"attribute": col, "bin": "<missing>" if pd.isna(k) else str(k).replace("1000000000.0", "inf"),
                       "n_series": int(n), "pct_series": round(100 * n / n_pop, 3)})
    write(pd.DataFrame(nd), SUPPORTING / "numeric_distributions.csv")

    # ---- geometry --------------------------------------------------------------------------------
    g = []
    def add(section, category, n, denom_assessed=None, note=""):
        g.append({"section": section, "category": category, "n_series": int(n),
                  "pct_of_MR_population": round(100 * n / n_pop, 3),
                  "pct_of_geometry_records": round(100 * n / denom_assessed, 3) if denom_assessed else None,
                  "note": note})
    nrec = con.execute("SELECT COUNT(*) FROM pop2 WHERE has_volume_geometry_record").fetchone()[0]
    st = q("""SELECT CASE WHEN NOT has_volume_geometry_record THEN 'no geometry record: ' || sop_class_name
                          WHEN regularly_spaced_3d_volume THEN 'record: all checks pass (regularly_spaced_3d_volume TRUE)'
                          WHEN NOT regularly_spaced_3d_volume THEN 'record: >=1 check failed (regularly_spaced_3d_volume FALSE)'
                          ELSE 'record: indeterminate (regularly_spaced_3d_volume NULL)' END cat, COUNT(*) n
              FROM pop2 GROUP BY 1 ORDER BY 1""")
    for c, n in zip(st.cat, st.n):
        add("assessment_status", c, n, nrec if c.startswith("record") else None)
    add("assessment_status", "geometry record present (any outcome)", nrec, nrec)
    for chk in GEOMETRY_CHECKS + ["regularly_spaced_3d_volume"]:
        r = q(f"""SELECT COUNT(*) FILTER (WHERE {chk}) t, COUNT(*) FILTER (WHERE NOT {chk}) f,
                  COUNT(*) FILTER (WHERE {chk} IS NULL) nl FROM pop2 WHERE has_volume_geometry_record""").iloc[0]
        add("check_result", f"{chk} = TRUE", r.t, nrec)
        add("check_result", f"{chk} = FALSE", r.f, nrec)
        add("check_result", f"{chk} = NULL", r.nl, nrec)
    fails = " + ".join(f"(CASE WHEN NOT {c} THEN 1 ELSE 0 END)" for c in GEOMETRY_CHECKS)
    nf = q(f"SELECT {fails} k, COUNT(*) n FROM pop2 WHERE has_volume_geometry_record GROUP BY 1 ORDER BY 1")
    for k, n in zip(nf.k, nf.n):
        add("n_failed_checks", f"{k} checks FALSE", n, nrec, "NULL check results are not counted as failures")
    for lbl, cond in [("all checks pass", "regularly_spaced_3d_volume"),
                      ("failed", "NOT regularly_spaced_3d_volume"),
                      ("indeterminate", "regularly_spaced_3d_volume IS NULL")]:
        r = q(f"""SELECT COUNT(*) n,
                COUNT(*) FILTER (WHERE len(ImageOrientationPatient) = 6) iop,
                COUNT(*) FILTER (WHERE len(origin_patient) = 3) op,
                COUNT(*) FILTER (WHERE slice_spacing_mm IS NOT NULL) ss,
                COUNT(*) FILTER (WHERE obliquity_degrees IS NOT NULL AND NOT isnan(obliquity_degrees)) ob
                FROM pop2 WHERE has_volume_geometry_record AND {cond}""").iloc[0]
        for k, nm in [("iop", "ImageOrientationPatient (6 values)"), ("op", "origin_patient (3 values)"),
                      ("ss", "slice_spacing_mm"), ("ob", "obliquity_degrees")]:
            add("value_availability", f"{lbl}: {nm} available", r[k], nrec, f"of {int(r.n)} series with status '{lbl}'")
    for lbl, cond in [("all checks pass", "regularly_spaced_3d_volume"), ("failed", "NOT regularly_spaced_3d_volume")]:
        ob = q(f"""SELECT CASE WHEN obliquity_degrees = 0 THEN 'a: 0' WHEN obliquity_degrees <= 1 THEN 'b: (0,1]'
                    WHEN obliquity_degrees <= 5 THEN 'c: (1,5]' WHEN obliquity_degrees <= 15 THEN 'd: (5,15]'
                    WHEN obliquity_degrees <= 30 THEN 'e: (15,30]' ELSE 'f: >30' END b, COUNT(*) n
                   FROM pop2 WHERE has_volume_geometry_record AND {cond} GROUP BY 1 ORDER BY 1""")
        for b, n in zip(ob.b, ob.n):
            add("obliquity_degrees_distribution", f"{lbl}: {b[3:]} deg", n, nrec)
    ic = q("""SELECT CASE WHEN regularly_spaced_3d_volume THEN 'pass' WHEN NOT regularly_spaced_3d_volume THEN 'fail'
                         ELSE 'indeterminate' END s,
                     CASE WHEN instanceCount = 1 THEN '1' WHEN instanceCount <= 3 THEN '2-3' WHEN instanceCount <= 10 THEN '4-10'
                          ELSE '>10' END ic, COUNT(*) n
              FROM pop2 WHERE has_volume_geometry_record GROUP BY ALL ORDER BY ALL""")
    for s, i, n in zip(ic.s, ic.ic, ic.n):
        add("status_by_instanceCount", f"{s}: instanceCount {i}", n, nrec)
    write(pd.DataFrame(g), STEP_DIR / "geometry_summary.csv")

    combo_expr = "concat_ws(' + ', " + ", ".join(
        f"CASE WHEN NOT {c} THEN '{c}' END" for c in GEOMETRY_CHECKS) + ")"
    combos = q(f"""SELECT {combo_expr} failed_checks, COUNT(*) n_series, COUNT(DISTINCT collection_id) n_collections,
                   list(DISTINCT collection_id ORDER BY collection_id)[1:8] example_collections
                   FROM pop2 WHERE has_volume_geometry_record AND NOT regularly_spaced_3d_volume
                   GROUP BY 1 ORDER BY 2 DESC, 1""")
    combos["pct_of_failed"] = (100 * combos.n_series / combos.n_series.sum()).round(3)
    combos["example_collections"] = combos["example_collections"].map(lambda l: ";".join(l))
    write(combos, SUPPORTING / "geometry_failure_combinations.csv")

    gbc = q(f"""SELECT collection_id, COUNT(*) n_series,
            COUNT(*) FILTER (WHERE NOT has_volume_geometry_record) n_no_record,
            COUNT(*) FILTER (WHERE regularly_spaced_3d_volume) n_pass,
            COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume) n_fail,
            COUNT(*) FILTER (WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL) n_indeterminate,
            {", ".join(f"COUNT(*) FILTER (WHERE NOT {c}) n_fail_{c}" for c in GEOMETRY_CHECKS)},
            median(obliquity_degrees) FILTER (WHERE has_volume_geometry_record) median_obliquity_deg,
            COUNT(*) FILTER (WHERE obliquity_degrees > 1) n_obliquity_gt1deg
            FROM pop2 GROUP BY 1 ORDER BY n_series DESC, collection_id""")
    gbc["pct_pass"] = (100 * gbc.n_pass / gbc.n_series).round(2)
    gbc["pct_fail"] = (100 * gbc.n_fail / gbc.n_series).round(2)
    write(gbc, SUPPORTING / "geometry_by_collection.csv")

    nog = q("""SELECT collection_id,
               CASE WHEN instanceCount = 1 THEN '1' WHEN instanceCount <= 3 THEN '2-3' ELSE '>3' END instance_count_bin,
               has_mr_index_record, COUNT(*) n_series,
               list(DISTINCT SeriesDescription ORDER BY SeriesDescription)[1:5] example_series_descriptions
               FROM pop2 WHERE sop_class_name = 'MR Image Storage' AND NOT has_volume_geometry_record
               GROUP BY ALL ORDER BY n_series DESC, 1, 2, 3""")
    nog["example_series_descriptions"] = nog["example_series_descriptions"].map(lambda l: ";".join(str(x) for x in l))
    write(nog, SUPPORTING / "mr_image_storage_without_geometry_record.csv")

    # ---- geometry internal-consistency validation ----------------------------------------------------
    allpass = " AND ".join(GEOMETRY_CHECKS)
    anyfalse = " OR ".join(f"NOT {c}" for c in GEOMETRY_CHECKS)
    vc = q(f"""SELECT
        COUNT(*) FILTER (WHERE regularly_spaced_3d_volume AND NOT coalesce({allpass}, FALSE)) regular_true_but_not_all_pass,
        COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume AND NOT coalesce({anyfalse}, FALSE)) regular_false_without_false_check,
        COUNT(*) FILTER (WHERE regularly_spaced_3d_volume IS NULL AND has_volume_geometry_record AND coalesce({anyfalse}, FALSE)) indeterminate_with_false_check,
        COUNT(*) FILTER (WHERE regularly_spaced_3d_volume IS NULL AND has_volume_geometry_record AND uniform_slice_spacing IS NOT NULL) indeterminate_with_nonnull_uniform_spacing,
        COUNT(*) FILTER (WHERE regularly_spaced_3d_volume AND (len(ImageOrientationPatient) <> 6 OR len(origin_patient) <> 3 OR slice_spacing_mm IS NULL)) regular_missing_geometry_values,
        COUNT(*) FILTER (WHERE NOT coalesce(regularly_spaced_3d_volume, FALSE) AND has_volume_geometry_record AND (len(ImageOrientationPatient) > 0 OR len(origin_patient) > 0 OR slice_spacing_mm IS NOT NULL)) nonregular_with_geometry_values,
        COUNT(*) FILTER (WHERE has_volume_geometry_record AND (ImageOrientationPatient IS NULL OR origin_patient IS NULL)) record_with_NULL_arrays,
        COUNT(*) FILTER (WHERE has_volume_geometry_record AND sop_class_name NOT IN ('MR Image Storage')) record_on_non_MR_image_storage_sop
        FROM pop2""").iloc[0]
    expected = {k: 0 for k in vc.index}
    expected["record_on_non_MR_image_storage_sop"] = None
    vrows = [{"check": k, "observed": int(v), "expected": expected[k],
              "pass": (int(v) == expected[k]) if expected[k] is not None else "informative"} for k, v in vc.items()]
    vrows.append({"check": "PatientID normalisation (upper/trim) changes distinct count",
                  "observed": int(norm.raw[0] - norm.normalised[0]), "expected": 0,
                  "pass": int(norm.raw[0] - norm.normalised[0]) == 0})
    vrows.append({"check": "collection-scoped patient key normalisation changes distinct count",
                  "observed": int(norm.coll_scoped[0] - norm.coll_scoped_normalised[0]), "expected": 0,
                  "pass": int(norm.coll_scoped[0] - norm.coll_scoped_normalised[0]) == 0})
    sm = q("""SELECT COUNT(*) FROM (SELECT StudyInstanceUID FROM pop2 GROUP BY 1
              HAVING COUNT(DISTINCT patient_key) > 1)""").iloc[0, 0]
    vrows.append({"check": "StudyInstanceUID spanning >1 patient or collection", "observed": int(sm),
                  "expected": 0, "pass": int(sm) == 0})
    write(pd.DataFrame(vrows), VALIDATION / "geometry_and_identity_consistency_checks.csv")


if __name__ == "__main__":
    main()
