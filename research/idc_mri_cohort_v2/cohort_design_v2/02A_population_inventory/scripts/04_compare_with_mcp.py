"""Step 2A-4: compare local (idc-index 0.13.7 / idc-index-data 25.1.1) results with the
independently obtained IDC MCP server responses (validation/mcp_verification_responses.json).

Output: validation/mcp_vs_local_comparison.csv (one row per compared value; all must match).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import STEP_DIR, VALIDATION, population_connection


def main() -> None:
    mcp = json.loads((VALIDATION / "mcp_verification_responses.json").read_text(encoding="utf-8"))
    prov = json.loads((STEP_DIR / "provenance" / "extraction_provenance.json").read_text(encoding="utf-8"))
    con = population_connection()
    rows = []

    def cmp(what, local, remote, tol=0.0):
        ok = (abs(float(local) - float(remote)) <= tol) if isinstance(remote, (int, float)) else local == remote
        rows.append({"comparison": what, "local": local, "mcp": remote, "match": bool(ok)})

    cmp("idc_version", prov["idc_version"], mcp["get_idc_version"]["idc_version"])
    cmp("idc_index_data_version", prov["packages"]["idc-index-data"], mcp["get_idc_version"]["idc_index_data_version"])

    t = con.execute("""SELECT COUNT(*) series, COUNT(DISTINCT SeriesInstanceUID) series_distinct,
        COUNT(DISTINCT StudyInstanceUID) studies, COUNT(DISTINCT collection_id||'/'||PatientID) patients_collection_scoped,
        COUNT(DISTINCT PatientID) patient_ids_raw, COUNT(DISTINCT collection_id) collections,
        SUM(instanceCount) instances, ROUND(SUM(series_size_MB),3) size_MB,
        COUNT(*) FILTER (WHERE analysis_result_id IS NOT NULL) with_analysis_result_id,
        COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.4') sop_mr_image,
        COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.66') sop_raw,
        COUNT(*) FILTER (WHERE SOPClassUID='1.2.840.10008.5.1.4.1.1.7') sop_sc,
        COUNT(*) FILTER (WHERE has_mr_index_record) mr_index_records,
        COUNT(*) FILTER (WHERE has_volume_geometry_record) geometry_records,
        COUNT(*) FILTER (WHERE has_contrast_record) contrast_records,
        COUNT(*) FILTER (WHERE regularly_spaced_3d_volume) geometry_pass,
        COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume) geometry_fail,
        COUNT(*) FILTER (WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL) geometry_indeterminate,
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
        FROM pop""").df().iloc[0]
    for k, v in mcp["run_sql_totals"].items():
        cmp(f"run_sql_totals.{k}", t[k].item(), v, tol=0.001 if k == "size_MB" else 0)

    bc = mcp["build_cohort_Modality_MR"]
    cmp("build_cohort.series", int(t.series), bc["series"])
    cmp("build_cohort.studies", int(t.studies), bc["studies"])
    cmp("build_cohort.patients (raw PatientID, not collection-scoped)", int(t.patient_ids_raw), bc["patients"])
    cmp("build_cohort.instances", int(t.instances), bc["instances"])
    cmp("build_cohort.size_TB (rounded 3 dp)", round(float(t.size_MB) / 1e6, 3), bc["size_TB"], tol=0.0005)

    for row in mcp["run_sql_geometry_arrays"]:
        cond = {True: "regularly_spaced_3d_volume", False: "NOT regularly_spaced_3d_volume",
                None: "has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL"}[row["r"]]
        g = con.execute(f"""SELECT COUNT(*) n, COUNT(ImageOrientationPatient) iop_nonnull,
            COUNT(*) FILTER (WHERE len(ImageOrientationPatient)=6) iop_len6,
            COUNT(*) FILTER (WHERE len(ImageOrientationPatient)=0) iop_len0, COUNT(origin_patient) op_nonnull,
            COUNT(*) FILTER (WHERE len(origin_patient)=3) op_len3, COUNT(slice_spacing_mm) ss,
            COUNT(obliquity_degrees) ob FROM pop WHERE {cond}""").df().iloc[0]
        for k in ["n", "iop_nonnull", "iop_len6", "iop_len0", "op_nonnull", "op_len3", "ss", "ob"]:
            cmp(f"geometry_arrays[r={row['r']}].{k}", int(g[k]), row[k])

    h = pd.read_csv(STEP_DIR / "population_hierarchy_summary.csv")
    d = h[(h.section == "distribution") & (h.scope == "all_MR_series")].set_index("metric")
    m = mcp["run_sql_hierarchy"]
    for metric in ["series_per_patient", "studies_per_patient", "series_per_study"]:
        cmp(f"{metric}.median", float(d.loc[metric, "median"]), m[f"{metric}_median"])
        cmp(f"{metric}.p95", float(d.loc[metric, "p95"]), m[f"{metric}_p95"], tol=1e-9)
        cmp(f"{metric}.max", float(d.loc[metric, "max"]), m[f"{metric}_max"])
    cross = pd.read_csv(STEP_DIR / "supporting" / "patientid_cross_collection.csv")
    cmp("PatientIDs in >1 collection", int(cross.PatientID.nunique()), m["patientids_multi_collection"])
    ts = pd.read_csv(STEP_DIR / "supporting" / "ts_mri_v2_source_collections_contribution.csv")
    tot = ts[ts.collection_id.str.startswith("TOTAL")].iloc[0]
    cmp("TS-MRI v2 source collections: series", int(tot.n_series), m["ts_source_series"])
    cmp("TS-MRI v2 source collections: patients (collection-scoped)", int(tot.n_patients), m["ts_source_patients"])

    cs = pd.read_csv(STEP_DIR / "collection_summary.csv").set_index("collection_id")
    remote = pd.DataFrame(mcp["run_sql_per_collection"], columns=mcp["run_sql_per_collection_columns"]).set_index("collection_id")
    cmp("per-collection: same set of 72 collection_ids", sorted(cs.index) == sorted(remote.index), True)
    mism = 0
    for cid, r in remote.iterrows():
        for k in ["n_series", "n_studies", "n_patients", "n_instances"]:
            if int(cs.loc[cid, k]) != int(r[k]):
                mism += 1
                rows.append({"comparison": f"per-collection {cid}.{k}", "local": int(cs.loc[cid, k]),
                             "mcp": int(r[k]), "match": False})
    cmp("per-collection: mismatching values (72 x 4)", mism, 0)

    out = pd.DataFrame(rows)
    out.to_csv(VALIDATION / "mcp_vs_local_comparison.csv", index=False, lineterminator="\n")
    print(f"{out.match.sum()}/{len(out)} comparisons match")
    if not out.match.all():
        print(out[~out.match].to_string())
        sys.exit(1)


if __name__ == "__main__":
    main()
