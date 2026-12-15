"""Step 2A-5: two descriptive tables based on the collection-level `tumor_locations` label.

`collections_index.tumor_locations` describes a collection. It is NOT a series-level
anatomical classification: labels are used exactly as stored, never split or harmonized.

Inputs : idc_mri_population.parquet (unchanged), collections_index (idc-index-data 25.1.1),
         validation/mcp_tumor_location_responses.json (independent MCP result, query V6)
Outputs: supporting/tumor_location_summary.csv
         supporting/geometry_breast_vs_other.csv
         validation/tumor_location_checks.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import GEOMETRY_CHECKS, SUPPORTING, VALIDATION, get_client, population_connection

REVIEW = {"series in Breast-labelled collections": 85583, "series in Prostate-labelled collections": 22741,
          "geometry failures in Breast-labelled collections": 21134}
COUNTS = """COUNT(DISTINCT collection_id) n_collections, COUNT(*) n_series,
    COUNT(DISTINCT collection_id || '/' || PatientID) n_patients,
    COUNT(*) FILTER (WHERE regularly_spaced_3d_volume) n_pass,
    COUNT(*) FILTER (WHERE NOT regularly_spaced_3d_volume) n_fail,
    COUNT(*) FILTER (WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NULL) n_indeterminate,
    COUNT(*) FILTER (WHERE NOT has_volume_geometry_record) n_no_record"""


def main() -> None:
    con = population_connection()
    con.register("collections_index", get_client().collections_index)
    con.execute("""CREATE TABLE t AS SELECT p.*, c.tumor_locations FROM pop p
                   LEFT JOIN collections_index c USING (collection_id)""")
    n_series, n_pat, n_null = con.execute("""SELECT COUNT(*), COUNT(DISTINCT collection_id || '/' || PatientID),
        COUNT(*) FILTER (WHERE tumor_locations IS NULL) FROM t""").fetchone()

    # Table 1: exact label
    full = con.execute(f"""SELECT tumor_locations, {COUNTS},
        string_agg(DISTINCT collection_id, ';' ORDER BY collection_id) collections
        FROM t GROUP BY 1 ORDER BY n_series DESC, 1""").df()
    t1 = full[["tumor_locations", "n_collections", "n_series", "n_patients", "collections"]].copy()
    t1.insert(3, "pct_series", (100 * t1.n_series / n_series).round(2))
    t1.insert(5, "pct_patients", (100 * t1.n_patients / n_pat).round(2))
    t1.to_csv(SUPPORTING / "tumor_location_summary.csv", index=False, lineterminator="\n", encoding="utf-8")

    # Table 2: Breast vs all remaining collections (plus one context row and the total)
    fails = ", ".join(f"COUNT(*) FILTER (WHERE NOT {c}) n_fail_{c}" for c in GEOMETRY_CHECKS)
    groups = [("Breast", "tumor_locations = 'Breast'"),
              ("All remaining collections", "tumor_locations IS DISTINCT FROM 'Breast'"),
              ("All collections", "TRUE"),
              ("Context: remaining collections excluding label 'Prostate'",
               "tumor_locations IS DISTINCT FROM 'Breast' AND tumor_locations IS DISTINCT FROM 'Prostate'")]
    t2 = pd.concat([con.execute(f"SELECT '{g.replace(chr(39), chr(39) * 2)}' AS collection_group, {COUNTS}, {fails} "
                                f"FROM t WHERE {w}").df() for g, w in groups], ignore_index=True)
    rec = t2.n_series - t2.n_no_record
    t2.insert(4, "n_geometry_record", rec)
    t2["fail_pct_of_all_series"] = (100 * t2.n_fail / t2.n_series).round(2)
    t2["fail_pct_of_geometry_records"] = (100 * t2.n_fail / rec).round(2)
    t2["fail_pct_of_pass_plus_fail"] = (100 * t2.n_fail / (t2.n_pass + t2.n_fail)).round(2)
    t2["share_of_all_failures_pct"] = (100 * t2.n_fail / t2.n_fail[2]).round(2)
    t2.to_csv(SUPPORTING / "geometry_breast_vs_other.csv", index=False, lineterminator="\n", encoding="utf-8")

    # Checks
    rows = []

    def chk(what, observed, expected):
        rows.append({"check": what, "observed": observed, "expected": expected, "pass": observed == expected})
    f = full.set_index("tumor_locations")
    got = dict(zip(REVIEW, [f.n_series["Breast"], f.n_series["Prostate"], f.n_fail["Breast"]]))
    for k, v in REVIEW.items():
        chk(f"independent review: {k}", int(got[k]), v)
    chk("series without a tumor_locations label", int(n_null), 0)
    for c, total in [("n_series", 127798), ("n_patients", 8264), ("n_collections", 72)]:
        chk(f"table 1 sums to population: {c}", int(t1[c].sum()), total)
        chk(f"table 2 Breast + remaining = all: {c}", int(t2[c][0] + t2[c][1]), int(t2[c][2]))
    for c, total in [("n_pass", 97242), ("n_fail", 27234), ("n_indeterminate", 743), ("n_no_record", 2579)]:
        chk(f"table 2 Breast + remaining = all: {c}", int(t2[c][0] + t2[c][1]), total)
    mcp = json.loads((VALIDATION / "mcp_tumor_location_responses.json").read_text(encoding="utf-8"))
    m = pd.DataFrame(mcp["rows"], columns=mcp["columns"]).set_index("tumor_locations")
    chk("MCP: same set of labels", sorted(m.index) == sorted(f.index), True)
    diff = int((f.loc[m.index, m.columns].astype(int) != m.astype(int)).to_numpy().sum())
    chk(f"MCP: mismatching values ({len(m)} labels x {len(m.columns)} counts)", diff, 0)
    out = pd.DataFrame(rows)
    out.to_csv(VALIDATION / "tumor_location_checks.csv", index=False, lineterminator="\n")
    print(t1.drop(columns="collections").to_string()); print(t2.T.to_string())
    print(f"{out['pass'].sum()}/{len(out)} checks pass")
    if not out["pass"].all():
        print(out[~out["pass"]].to_string()); sys.exit(1)


if __name__ == "__main__":
    main()
