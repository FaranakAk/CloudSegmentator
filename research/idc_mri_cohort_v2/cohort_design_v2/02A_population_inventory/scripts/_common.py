"""Shared paths and helpers for Step 2A (IDC MRI population inventory).

Run every script with the dedicated environment:
    .venvs/cohortchar-idc25/Scripts/python.exe -I cohort_design_v2/02A_population_inventory/scripts/<script>.py
"""
from __future__ import annotations

import hashlib
from pathlib import Path

STEP_DIR = Path(__file__).resolve().parents[1]
QUERIES = STEP_DIR / "queries"
FIGURES = STEP_DIR / "figures"
PROVENANCE = STEP_DIR / "provenance"
VALIDATION = STEP_DIR / "validation"
REFERENCE = STEP_DIR / "reference"
SUPPORTING = STEP_DIR / "supporting"
POPULATION_PARQUET = STEP_DIR / "idc_mri_population.parquet"

EXPECTED_IDC_VERSION = "v25"
EXPECTED_IDC_INDEX = "0.13.7"
EXPECTED_IDC_INDEX_DATA = "25.1.1"

SIDE_TABLES = ["mr_index", "volume_geometry_index", "contrast_index"]
AUX_TABLES = ["collections_index", "analysis_results_index"]

GEOMETRY_CHECKS = [
    "single_orientation",
    "orthogonal_orientation",
    "unique_slice_positions",
    "consistent_in_plane_row",
    "consistent_in_plane_col",
    "consistent_pixel_spacing",
    "consistent_image_dimensions",
    "uniform_slice_spacing",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_client():
    """IDCClient with version assertions (a stale index silently returns wrong rows)."""
    import idc_index
    import idc_index_data
    from idc_index import IDCClient

    assert idc_index.__version__ == EXPECTED_IDC_INDEX, idc_index.__version__
    assert idc_index_data.__version__ == EXPECTED_IDC_INDEX_DATA, idc_index_data.__version__
    client = IDCClient()
    assert client.get_idc_version() == EXPECTED_IDC_VERSION, client.get_idc_version()
    for t in SIDE_TABLES + AUX_TABLES:
        client.fetch_index(t)
    return client


def duckdb_with_idc_tables(client):
    """DuckDB connection exposing exactly the tables idc-index exposes to sql_query()."""
    import duckdb

    con = duckdb.connect()
    for name in ["index"] + SIDE_TABLES + AUX_TABLES:
        df = getattr(client, name)
        assert df is not None, name
        con.register(name, df)
    return con


def population_connection():
    """DuckDB connection with the exported population registered as view `pop`."""
    import duckdb

    con = duckdb.connect()
    con.execute(f"CREATE VIEW pop AS SELECT * FROM read_parquet('{POPULATION_PARQUET.as_posix()}')")
    return con
