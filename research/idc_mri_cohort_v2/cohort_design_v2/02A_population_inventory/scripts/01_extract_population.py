"""Step 2A-1: extract the complete, unfiltered IDC v25 MRI series-level population.

Population filter: index.Modality = 'MR' only. LEFT JOIN mr_index, volume_geometry_index,
contrast_index on SeriesInstanceUID after verifying schemas and key cardinality.

Outputs
  idc_mri_population.parquet                 complete inventory (one row per MR series)
  provenance/extraction_provenance.json      versions, source files + SHA-256, settings, counts
  provenance/table_schemas.csv               actual schemas of every table used
  provenance/population_data_dictionary.csv  every output column -> source table + type
  validation/join_validation.csv             pre-/post-join cardinality checks (all must pass)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import platform
import sys

from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (AUX_TABLES, POPULATION_PARQUET, PROVENANCE, QUERIES, REFERENCE,
                     SIDE_TABLES, VALIDATION, duckdb_with_idc_tables, get_client, sha256)


def main() -> None:
    client = get_client()
    con = duckdb_with_idc_tables(client)
    checks: list[dict] = []

    def check(name: str, observed, expected, note: str = "") -> None:
        ok = observed == expected
        checks.append({"check": name, "observed": observed, "expected": expected,
                       "pass": ok, "note": note})
        if not ok:
            print(f"FAIL {name}: observed={observed} expected={expected}", file=sys.stderr)

    # ---- schemas -------------------------------------------------------------
    schema_rows = []
    schemas: dict[str, list[tuple[str, str]]] = {}
    for t in ["index"] + SIDE_TABLES + AUX_TABLES:
        d = con.execute(f'DESCRIBE "{t}"').fetchall()
        schemas[t] = [(r[0], r[1]) for r in d]
        for pos, (col, typ) in enumerate(schemas[t], 1):
            schema_rows.append({"table": t, "position": pos, "column": col, "duckdb_type": typ})
    with open(PROVENANCE / "table_schemas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["table", "position", "column", "duckdb_type"])
        w.writeheader(); w.writerows(schema_rows)

    # column-name collisions between joined tables (excluding the join key)
    seen: dict[str, str] = {}
    for t in ["index"] + SIDE_TABLES:
        for col, _ in schemas[t]:
            if col == "SeriesInstanceUID" and t != "index":
                continue
            check(f"no_column_collision:{t}.{col}", col in seen, False,
                  f"already from {seen.get(col)}" if col in seen else "")
            seen.setdefault(col, t)
    checks = [c for c in checks if not (c["check"].startswith("no_column_collision") and c["pass"])] + \
        [{"check": "no_column_name_collisions_across_joined_tables",
          "observed": sum(1 for c in checks if c["check"].startswith("no_column_collision") and not c["pass"]),
          "expected": 0, "pass": all(c["pass"] for c in checks if c["check"].startswith("no_column_collision")),
          "note": "excluding the SeriesInstanceUID join key"}]

    # ---- pre-join key cardinality ------------------------------------------------
    n_index, n_index_uid, n_index_null = con.execute(
        'SELECT COUNT(*), COUNT(DISTINCT SeriesInstanceUID), COUNT(*)-COUNT(SeriesInstanceUID) FROM "index"').fetchone()
    check("index.SeriesInstanceUID unique", n_index_uid, n_index)
    check("index.SeriesInstanceUID non-null", n_index_null, 0)
    n_mr, n_mr_uid, n_mr_modnull = con.execute(
        """SELECT COUNT(*) FILTER (WHERE Modality='MR'), COUNT(DISTINCT SeriesInstanceUID) FILTER (WHERE Modality='MR'),
                  COUNT(*) FILTER (WHERE Modality IS NULL) FROM "index" """).fetchone()
    check("index MR rows unique on SeriesInstanceUID", n_mr_uid, n_mr)
    side_stats = {}
    for t in SIDE_TABLES:
        n, nu, nn, orphan, mr_rows, non_mr_rows = con.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT s.SeriesInstanceUID), COUNT(*)-COUNT(s.SeriesInstanceUID),
                   COUNT(*) FILTER (WHERE i.SeriesInstanceUID IS NULL),
                   COUNT(*) FILTER (WHERE i.Modality='MR'),
                   COUNT(*) FILTER (WHERE i.Modality IS DISTINCT FROM 'MR' AND i.SeriesInstanceUID IS NOT NULL)
            FROM {t} s LEFT JOIN "index" i ON i.SeriesInstanceUID = s.SeriesInstanceUID""").fetchone()
        side_stats[t] = {"rows": n, "distinct_uid": nu, "null_uid": nn, "rows_not_in_index": orphan,
                         "rows_joining_MR_series": mr_rows, "rows_joining_non_MR_series": non_mr_rows}
        check(f"{t}.SeriesInstanceUID unique (join is at most 1:1)", nu, n)
        check(f"{t}.SeriesInstanceUID non-null", nn, 0)
        check(f"{t} rows without index series", orphan, 0, "informative; not required for a LEFT JOIN")

    # ---- population extraction ---------------------------------------------------
    sql_text = (QUERIES / "01_mri_population.sql").read_text(encoding="utf-8")
    ref = REFERENCE / "ts_mri_v2_source_collections.csv"
    wrapped = f"""
        WITH p AS ({sql_text}),
        ref AS (SELECT collection_id, mapping_basis FROM read_csv('{ref.as_posix()}', header=true, all_varchar=true))
        SELECT p.*,
               (ref.collection_id IS NOT NULL) AS c1_ts_mri_v2_source_collection,
               ref.mapping_basis AS c1_mapping_basis
        FROM p LEFT JOIN ref ON ref.collection_id = p.collection_id
        ORDER BY p.collection_id, p.PatientID, p.StudyInstanceUID, p.SeriesInstanceUID"""
    tbl: pa.Table = con.execute(wrapped).to_arrow_table()
    if isinstance(tbl, pa.RecordBatchReader):
        tbl = tbl.read_all()

    con.register("pop_tmp", tbl)
    n_pop, n_pop_uid = con.execute("SELECT COUNT(*), COUNT(DISTINCT SeriesInstanceUID) FROM pop_tmp").fetchone()
    check("population rows == index MR series", n_pop, n_mr)
    check("population SeriesInstanceUID unique (no duplication)", n_pop_uid, n_pop)
    lost = con.execute("""SELECT COUNT(*) FROM "index" i WHERE i.Modality='MR'
                          AND i.SeriesInstanceUID NOT IN (SELECT SeriesInstanceUID FROM pop_tmp)""").fetchone()[0]
    extra = con.execute("""SELECT COUNT(*) FROM pop_tmp p WHERE p.SeriesInstanceUID NOT IN
                           (SELECT SeriesInstanceUID FROM "index" WHERE Modality='MR')""").fetchone()[0]
    check("MR series lost in join", lost, 0)
    check("non-MR or unknown series introduced by join", extra, 0)
    for t, flag in [("mr_index", "has_mr_index_record"), ("volume_geometry_index", "has_volume_geometry_record"),
                    ("contrast_index", "has_contrast_record")]:
        nflag = con.execute(f"SELECT COUNT(*) FILTER (WHERE {flag}) FROM pop_tmp").fetchone()[0]
        check(f"{flag} count == {t} rows joining MR series", nflag, side_stats[t]["rows_joining_MR_series"])
    n_ref = con.execute("SELECT COUNT(DISTINCT collection_id) FROM pop_tmp WHERE c1_ts_mri_v2_source_collection").fetchone()[0]
    check("TS-MRI v2 source collections present in MR population", n_ref, 18,
          "18 named collections; all 18 required to have MR series")

    # independent path: idc-index client.sql_query on the same population filter
    cq = client.sql_query("SELECT COUNT(*) n, COUNT(DISTINCT SeriesInstanceUID) u FROM index WHERE Modality='MR'")
    check("idc-index client.sql_query MR series count", int(cq.n[0]), n_pop)
    # raw parquet path (bypasses idc-index's in-memory post-processing)
    import idc_index_data
    raw_n = duckdb.sql(f"SELECT COUNT(*) FROM read_parquet('{idc_index_data.IDC_INDEX_PARQUET_FILEPATH}') "
                       "WHERE Modality='MR'").fetchone()[0]
    check("raw idc_index.parquet MR series count", raw_n, n_pop)

    # ---- write ---------------------------------------------------------------------
    meta = {b"step": b"cohort_design_v2/02A_population_inventory",
            b"idc_version": b"v25", b"idc_index_data": b"25.1.1",
            b"population_filter": b"index.Modality = 'MR' (no other filter)"}
    tbl = tbl.replace_schema_metadata({**(tbl.schema.metadata or {}), **meta})
    pq.write_table(tbl, POPULATION_PARQUET, compression="zstd", row_group_size=200_000)
    back = pq.read_table(POPULATION_PARQUET)
    check("parquet round-trip rows", back.num_rows, tbl.num_rows)
    check("parquet round-trip schema equal", back.schema.remove_metadata().equals(tbl.schema.remove_metadata()), True)

    # data dictionary: output column -> source table and type
    src_of = {}
    for t in ["index"] + SIDE_TABLES:
        for col, _ in schemas[t]:
            src_of.setdefault(col, t)
    derived = {"has_mr_index_record": "derived: mr_index row exists for SeriesInstanceUID",
               "has_volume_geometry_record": "derived: volume_geometry_index row exists",
               "has_contrast_record": "derived: contrast_index row exists",
               "c1_ts_mri_v2_source_collection": "derived: collection_id in reference/ts_mri_v2_source_collections.csv (descriptive only)",
               "c1_mapping_basis": "derived: DOCUMENTED / INFERENCE basis of the collection mapping (Step 1)"}
    with open(PROVENANCE / "population_data_dictionary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["position", "column", "arrow_type", "source_table", "note"])
        for i, fld in enumerate(tbl.schema, 1):
            w.writerow([i, fld.name, str(fld.type), "derived" if fld.name in derived else src_of[fld.name],
                        derived.get(fld.name, "")])

    with open(VALIDATION / "join_validation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["check", "observed", "expected", "pass", "note"])
        w.writeheader(); w.writerows(checks)

    files = {"index": idc_index_data.IDC_INDEX_PARQUET_FILEPATH}
    for t in SIDE_TABLES + AUX_TABLES:
        files[t] = client.indices_overview[t]["file_path"]
    import idc_index, pandas, numpy
    prov = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "idc_version": client.get_idc_version(),
        "packages": {"idc-index": idc_index.__version__, "idc-index-data": idc_index_data.__version__,
                     "duckdb": duckdb.__version__, "pyarrow": pa.__version__, "pandas": pandas.__version__,
                     "numpy": numpy.__version__},
        "python": sys.version, "platform": platform.platform(),
        "environment": ".venvs/cohortchar-idc25 (records: environment/cohortchar-idc25/)",
        "access_path": "idc-index in-memory tables (as used by IDCClient.sql_query) registered in a DuckDB connection; Arrow output",
        "idc_index_postprocessing_note": "IDCClient re-derives index.crdc_series_uuid from series_aws_url and casts series_size_MB to float after reading idc_index.parquet",
        "source_files": {t: {"path": str(p).replace(str(__import__('pathlib').Path.home()), "~"),
                             "sha256": sha256(__import__('pathlib').Path(p))} for t, p in files.items()},
        "query_file": "queries/01_mri_population.sql",
        "query_sha256": sha256(QUERIES / "01_mri_population.sql"),
        "reference_file": "reference/ts_mri_v2_source_collections.csv",
        "reference_sha256": sha256(ref),
        "population_filter": "index.Modality = 'MR' only",
        "side_table_stats": side_stats,
        "counts": {"index_rows": n_index, "index_MR_series": n_mr, "index_null_Modality": n_mr_modnull,
                   "population_rows": n_pop, "population_columns": tbl.num_columns},
        "output": {"file": POPULATION_PARQUET.name, "sha256": sha256(POPULATION_PARQUET),
                   "compression": "zstd", "sort": "collection_id, PatientID, StudyInstanceUID, SeriesInstanceUID"},
        "all_checks_pass": all(c["pass"] for c in checks),
    }
    (PROVENANCE / "extraction_provenance.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")
    print(json.dumps({"counts": prov["counts"], "side": side_stats, "all_checks_pass": prov["all_checks_pass"]}, indent=1))
    if not prov["all_checks_pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
