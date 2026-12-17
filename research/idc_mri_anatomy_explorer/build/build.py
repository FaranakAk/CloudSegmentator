"""Build the IDC MRI Anatomy Explorer dataset and its self-contained edition.

Reads the verified research outputs of ../idc_mri_cohort_v2/cohort_design_v2/ (read-only), checks their
SHA-256, joins them one row per SeriesInstanceUID and writes:

  app/data/explorer_data.json.gz    compact, dictionary-encoded dataset (deterministic)
  app/data/build_manifest.json      inputs, hashes, versions, exclusions, outputs
  standalone/idc_mri_anatomy_explorer_standalone.html
                                    app/index.html with CSS, JS and data inlined

Run from anywhere with the cohort package's pinned cohortchar-idc25 environment:
  ..\\idc_mri_cohort_v2\\.venvs\\cohortchar-idc25\\Scripts\\python.exe -I -B build\\build.py
"""
from __future__ import annotations

import base64
import datetime as dt
import gzip
import hashlib
import json
import platform
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # idc_mri_anatomy_explorer/
PROJECT = ROOT.parent / "idc_mri_cohort_v2"  # sibling cohort package; input paths are recorded relative to it
CD = PROJECT / "cohort_design_v2"
SEL = CD / "05_cohort_selection"
APP = ROOT / "app"
OUT_DATA = APP / "data" / "explorer_data.json.gz"
OUT_MANIFEST = APP / "data" / "build_manifest.json"
OUT_STANDALONE = ROOT / "standalone" / "idc_mri_anatomy_explorer_standalone.html"

DATA_FORMAT = "idc-mri-anatomy-explorer-data/1"

# Expected SHA-256 of the verified inputs (Task 1; PACKAGE_CONTENTS.md and the public README).
VERIFIED = {
    "classification": (CD / "02B1b_anatomical_classification/idc_mri_anatomical_classification_provisional.parquet",
                       "1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713"),
    "population": (CD / "02A_population_inventory/idc_mri_population.parquet",
                   "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b"),
    "characterization": (CD / "03_integrated_characterization/idc_mri_integrated_characterization.parquet",
                         "42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd"),
    "cohort_lock": (SEL / "lock/cohort_lock.json",
                    "66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd"),
}
# Records whose hashes are listed inside cohort_lock.json (verified against the lock).
LOCKED_RECORDS = {
    "lock_manifest": "lock/cohort_lock_manifest.csv",
    "rejected_and_superseded": "lock/rejected_and_superseded.csv",
    "replacement_log": "selection/replacement_log.csv",
    "visual_qc_final_volumes": "visual_qc/consolidation/final_volumes.csv",
    "researcher_decisions_round1": "visual_qc/researcher_visual_qc_decisions_round1.csv",
    "researcher_decisions_round2": "visual_qc/researcher_visual_qc_decisions_round2.csv",
    "initial_selection_manifest": "selection/initial_selection_manifest.csv",
}
# Records not covered by the lock: hashed and recorded as "current identity", not verification.
UNLOCKED_RECORDS = {
    "technical_qc_initial": SEL / "technical_qc/technical_qc_volumes_initial.csv",
    "technical_qc_round1": SEL / "technical_qc/technical_qc_volumes_replacement_round1.csv",
    "technical_qc_round2": SEL / "technical_qc/technical_qc_volumes_replacement_round2.csv",
    "extraction_provenance": CD / "02A_population_inventory/provenance/extraction_provenance.json",
    "decision_rules_table": CD / "02B1b_anatomical_classification/tables/decision_rules.csv",
    "collection_rules_config": CD / "02B1b_anatomical_classification/config/collection_rules.toml",
}

REGIONS = ["head", "neck", "spine", "breast", "chest", "abdomen", "pelvis",
           "upper_limb", "lower_limb", "limb_unspecified"]

# Columns kept from each source. Everything is dictionary-encoded except the series UID.
CLASSIFICATION_COLS = [
    "collection_id", "StudyInstanceUID", "SeriesInstanceUID",
    "BodyPartExamined", "StudyDescription", "SeriesDescription",
    "object_type", "represented_object",
    "reported_regions_tag", "reported_focus_tag", "reported_regions_study", "reported_focus_study",
    "reported_regions_series", "reported_focus_series",
    "multi_region_basis", "tag_demoted_as_constant", "reported_focus_not_adopted",
    "classification_status", "inferred_regions", "n_inferred_regions",
    "inferred_imaging_focus", "inferred_imaging_focus_source",
    "evidence_type", "evidence_sources", "decision_rule", "collection_rules", "applied_rules",
    "field_conflicts", "overridden_fields", "metadata_override",
    "possible_additional_regions", "candidate_regions", "unresolved_reason",
    "collection_protocol_check", "cautions", "series_kind",
    "clinical_target_collection", "cancer_types_collection",
    "grid_plane", "geometry_flags",
    "annotation_structure_regions", "annotation_types", "annotation_relation",
    "verified_anatomical_coverage", "classification_version",
] + [f"region_{r}" for r in REGIONS]
CHARACTERIZATION_COLS = [
    "SeriesInstanceUID", "acquisition_plane", "plane_source", "weighting", "weighting_source",
    "sequence_family", "contrast_state", "fat_suppression",
    "flag_weak_constant_tag", "flag_qin_sarcoma_anatomy_unverified",
]
POPULATION_COLS = [
    "SeriesInstanceUID", "SeriesNumber", "instanceCount", "license_short_name", "source_DOI",
    "series_init_idc_version", "series_revised_idc_version",
]
EXCLUDED = {
    "PatientID": "personal identifier not needed for exploration; studies group the series",
    "PatientAge, PatientSex, StudyDate, SeriesDate": "demographics and dates",
    "crdc_series_uuid, series_aws_url, bucket fields": "download addresses; the dashboard links to the viewer only",
    "AI review notes, structure ratings, suggestion, confidence, sheet lists": "raw AI responses and AI confidence",
    "02B1c private comparison key and per-case audit files": "would end the blinding of the 150 audit cases",
    "training-source provenance flags (population columns and the cohort records' provenance = ts_source_collection/other_collection)":
        "collection-level cohort-design attribute, easily misread as series-level training exposure",
    "grid extents and other acquisition parameters": "not needed for the first version",
}
W_MIXED_STUDY_TEXT = ("The region comes from the exam name or tag, while another series of the same "
                      "study names a different region.")  # anatomical_classification_methodology.md §7


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(PROJECT).as_posix()


def rel_out(path: Path) -> str:  # outputs and builder: relative to research/
    return path.resolve().relative_to(ROOT.parent).as_posix()


def fail(msg: str) -> None:
    sys.exit(f"BUILD STOPPED: {msg}")


def check_inputs() -> list[dict]:
    records = []
    for key, (path, expected) in VERIFIED.items():
        if not path.exists():
            fail(f"missing input {rel(path)}")
        got = sha256(path)
        if got != expected:
            fail(f"{rel(path)} SHA-256 {got} differs from the verified {expected}")
        records.append({"key": key, "path": rel(path), "bytes": path.stat().st_size,
                        "sha256": got, "status": "verified (matches recorded SHA-256)"})
    lock = json.loads(VERIFIED["cohort_lock"][0].read_text(encoding="utf-8"))
    for key, sub in LOCKED_RECORDS.items():
        path = SEL / sub
        expected = lock["records"].get(sub)
        if expected is None:
            fail(f"{sub} is not listed in cohort_lock.json")
        got = sha256(path)
        if got != expected:
            fail(f"{rel(path)} SHA-256 {got} differs from cohort_lock.json {expected}")
        records.append({"key": key, "path": rel(path), "bytes": path.stat().st_size,
                        "sha256": got, "status": "verified against cohort_lock.json"})
    for key, path in UNLOCKED_RECORDS.items():
        if not path.exists():
            fail(f"missing input {rel(path)}")
        records.append({"key": key, "path": rel(path), "bytes": path.stat().st_size,
                        "sha256": sha256(path), "status": "current identity (no recorded hash)"})
    return records


def split_tokens(value) -> list[str]:
    if value is None or (isinstance(value, float) and np.isnan(value)) or value == "":
        return []
    return [t.strip() for t in str(value).split(";") if t.strip()]


def build_table() -> pd.DataFrame:
    c = pd.read_parquet(VERIFIED["classification"][0], columns=CLASSIFICATION_COLS)
    ch = pd.read_parquet(VERIFIED["characterization"][0], columns=CHARACTERIZATION_COLS)
    p = pd.read_parquet(VERIFIED["population"][0], columns=POPULATION_COLS)
    for name, df in (("classification", c), ("characterization", ch), ("population", p)):
        if len(df) != 127798 or not df.SeriesInstanceUID.is_unique:
            fail(f"{name}: expected 127,798 unique series, found {len(df)} rows")
    d = c.merge(ch, on="SeriesInstanceUID", how="inner", validate="1:1")
    d = d.merge(p, on="SeriesInstanceUID", how="inner", validate="1:1")
    if len(d) != 127798:
        fail(f"join lost or duplicated series: {len(d)} rows")

    # Region bitmask from the region_* flags; it must equal the parsed inferred_regions.
    mask = np.zeros(len(d), dtype=np.int64)
    for i, r in enumerate(REGIONS):
        mask |= d[f"region_{r}"].to_numpy().astype(np.int64) << i
    parsed = d.inferred_regions.map(lambda v: sum(1 << REGIONS.index(t) for t in split_tokens(v)))
    if not (parsed.to_numpy() == mask).all():
        fail("region_* flags disagree with inferred_regions")
    if not (d.n_inferred_regions.to_numpy() == d.inferred_regions.map(lambda v: len(split_tokens(v))).to_numpy()).all():
        fail("n_inferred_regions disagrees with inferred_regions")
    d = d.drop(columns=[f"region_{r}" for r in REGIONS])

    # Deterministic row order: collection, study, numeric series number, series UID.
    sn = pd.to_numeric(d.SeriesNumber, errors="coerce")
    d = d.assign(_sn=sn.fillna(np.inf)).sort_values(
        ["collection_id", "StudyInstanceUID", "_sn", "SeriesInstanceUID"], kind="mergesort"
    ).drop(columns="_sn").reset_index(drop=True)
    return d


def build_qc(series_index: dict[str, int]) -> list[dict]:
    lk = pd.read_csv(SEL / LOCKED_RECORDS["lock_manifest"], dtype=str)
    rj = pd.read_csv(SEL / LOCKED_RECORDS["rejected_and_superseded"], dtype=str)
    rl = pd.read_csv(SEL / LOCKED_RECORDS["replacement_log"], dtype=str)
    fv = pd.read_csv(SEL / LOCKED_RECORDS["visual_qc_final_volumes"], dtype=str)
    r1 = pd.read_csv(SEL / LOCKED_RECORDS["researcher_decisions_round1"], dtype=str)
    r2 = pd.read_csv(SEL / LOCKED_RECORDS["researcher_decisions_round2"], dtype=str)
    init = pd.read_csv(SEL / LOCKED_RECORDS["initial_selection_manifest"], dtype=str)
    tq = pd.concat([
        pd.read_csv(UNLOCKED_RECORDS[k], dtype=str).assign(_round=n)
        for k, n in (("technical_qc_initial", "initial"), ("technical_qc_round1", "replacement round 1"),
                     ("technical_qc_round2", "replacement round 2"))
    ])
    if len(lk) != 64 or len(rj) != 6 or lk.SeriesInstanceUID.nunique() != 64:
        fail("cohort lock or rejection record has an unexpected size")
    decisions = pd.concat([r1, r2]).query("kind == 'volume'")
    if decisions.code.duplicated().any():
        fail("a volume has more than one researcher decision")
    decisions = decisions.set_index("code")

    rows = []
    sources = [(r, "locked") for r in lk.to_dict("records")] + [(r, "rejected") for r in rj.to_dict("records")]
    init_codes = set(init.volume_code)
    for rec, kind in sources:
        code, uid = rec["volume_code"], rec["SeriesInstanceUID"]
        if uid not in series_index:
            fail(f"{code}: SeriesInstanceUID not in the population")
        q = {"series": uid, "code": code}
        src = lk if kind == "locked" else init
        base = src[src.volume_code == code]
        b = base.iloc[0] if len(base) else None
        if kind == "locked":
            q["role"] = "locked"
            q["selected_in"] = rec["selected_in"]
            q["lock_technical_qc"] = rec["technical_qc"]
            q["lock_visual_qc"] = rec["visual_qc"]
        else:
            q["role"] = "rejected_technical" if rec["stage"] == "technical QC" else "rejected_visual"
            q["selected_in"] = "initial draw" if code in init_codes else "unknown"
            q["rejection_stage"] = rec["stage"]
            q["rejection_reason"] = rec["reason"]
            q["replaced_by"] = rec["replaced_by"]
            q["replacement_kind"] = rec["replacement_kind"]
            q["rejection_round"] = rec["round"]
            q["lock_status"] = rec["status"]
        if b is not None:
            # "provenance" (ts_source_collection / other_collection) is deliberately not carried over:
            # a collection-level cohort-design attribute that is easily misread as series-level training use.
            for k in ("pair_code", "sampling_row"):
                v = b.get(k)
                if isinstance(v, str) and v:
                    q[k] = v
        # Intended region: the region of the cohort sampling slot (sampling_row, e.g. "abdomen pair axial")
        # in the selection/lock record. Visual QC derived its intended_region from the same field
        # (05_cohort_selection/scripts/06_review_material.py, 11_finalize_and_lock.py), so it exists
        # for every cohort series, including MR052, which was rejected before visual screening.
        slot = q.get("sampling_row")
        if not slot or slot.split()[0] not in ("abdomen", "pelvis"):
            fail(f"{code}: no usable sampling_row ({slot!r})")
        q["intended_region"] = slot.split()[0]
        q["intended_region_source"] = f"cohort sampling slot \"{slot}\""
        if b is not None and isinstance(b.get("region_stratum"), str) and b["region_stratum"] != q["intended_region"]:
            fail(f"{code}: sampling slot region {q['intended_region']} differs from region_stratum {b['region_stratum']}")
        rep = rl[rl.replacement_volume == code]
        if len(rep):
            q["replaces"] = rep.iloc[0].rejected_volume
            q["replacement_round"] = rep.iloc[0]["round"]
            q["replacement_kind"] = rep.iloc[0].replacement_kind
            q["replacement_reason"] = rep.iloc[0].reason
        t = tq[tq.volume_code == code]
        if len(t):
            if t.status.nunique() != 1:
                fail(f"{code}: inconsistent technical QC records")
            q["technical_qc"] = t.status.iloc[0]
            q["technical_qc_rounds"] = "; ".join(t._round)
            fails = [f for f in t.failures.dropna() if f]
            if fails:
                q["technical_qc_failures"] = "; ".join(sorted(set(fails)))
        v = fv[fv.volume_code == code]
        if len(v):
            v = v.iloc[0]
            q["visually_reviewed"] = True
            q["vqc_batch"] = v.batch
            q["vqc_intended_region"] = v.intended_region
            if v.intended_region != q["intended_region"]:
                fail(f"{code}: visual QC intended_region {v.intended_region} differs from the sampling slot {q['intended_region']}")
            q["vqc_observed_region"] = v.observed_region
            if isinstance(v.screening_category, str):
                q["vqc_screening_category"] = v.screening_category
            q["vqc_researcher_decision"] = v.researcher_decision
            q["vqc_researcher_reason"] = v.researcher_reason
            q["vqc_reviewer"] = v.reviewer
            q["vqc_review_date"] = v.review_date
            q["vqc_cohort_status"] = v.cohort_status
            if code in decisions.index:
                q["vqc_basis"] = decisions.loc[code, "basis"]
                q["vqc_decision_recorded_utc"] = decisions.loc[code, "recorded_utc"]
        else:
            q["visually_reviewed"] = False
        rows.append(q)
    if len(rows) != 70 or len({r["series"] for r in rows}) != 70:
        fail("cohort/QC records do not map to 70 distinct series")
    return rows


def encode(d: pd.DataFrame) -> dict:
    cols = {}
    for name in d.columns:
        s = d[name]
        if name == "SeriesInstanceUID":
            cols[name] = {"t": "s", "v": s.tolist()}
            continue
        if s.dtype == bool:
            s = s.map({True: "yes", False: "no"})
        if pd.api.types.is_integer_dtype(s):
            s = s.astype("Int64").astype(str).where(s.notna(), None)
        vals = s.astype(object).where(s.notna(), None)
        uniq = sorted({v for v in vals if v is not None})
        has_null = vals.isna().any()
        values = uniq + ([None] if has_null else [])
        lookup = {v: i for i, v in enumerate(uniq)}
        null_code = len(uniq)
        codes = [lookup[v] if v is not None else null_code for v in vals]
        cols[name] = {"t": "d", "v": values, "c": codes}
    return cols


def glossary() -> dict:
    rules = pd.read_csv(UNLOCKED_RECORDS["decision_rules_table"], dtype=str)
    cfg = tomllib.loads(UNLOCKED_RECORDS["collection_rules_config"].read_text(encoding="utf-8"))
    cautions = {c["id"]: c["reason"] for c in cfg.get("caution", [])}
    cautions["W_MIXED_STUDY"] = W_MIXED_STUDY_TEXT
    return {
        "decision_rule": dict(zip(rules.decision_rule, rules.meaning)),
        "cautions": cautions,
        "sources": {
            "decision_rule": "02B1b_anatomical_classification/tables/decision_rules.csv",
            "cautions": "02B1b_anatomical_classification/config/collection_rules.toml; "
                        "W_MIXED_STUDY from anatomical_classification_methodology.md section 7",
        },
    }


def build_standalone(data_gz: bytes) -> bytes:
    html = (APP / "index.html").read_text(encoding="utf-8")
    css = (APP / "assets/styles.css").read_text(encoding="utf-8")
    js = (APP / "assets/app.js").read_text(encoding="utf-8")
    for needle in ('<link rel="stylesheet" href="assets/styles.css">', '<script src="assets/app.js"></script>'):
        if html.count(needle) != 1:
            fail(f"index.html must contain exactly one {needle}")
    if "</script" in js.lower() or "</style" in css.lower():
        fail("app.js or styles.css contains a closing tag that would break inlining")
    b64 = base64.b64encode(data_gz).decode("ascii")
    html = html.replace('<link rel="stylesheet" href="assets/styles.css">', f"<style>\n{css}\n</style>")
    html = html.replace('<script src="assets/app.js"></script>',
                        f'<script id="embedded-data" type="application/octet-stream">{b64}</script>\n'
                        f"<script>\n{js}\n</script>")
    return html.encode("utf-8")


def main() -> None:
    inputs = check_inputs()
    d = build_table()
    series_index = {u: i for i, u in enumerate(d.SeriesInstanceUID)}
    qc = build_qc(series_index)
    prov = json.loads(UNLOCKED_RECORDS["extraction_provenance"].read_text(encoding="utf-8"))
    versions = sorted(d.classification_version.unique())
    if versions != ["0.3-provisional"]:
        fail(f"unexpected classification version(s) {versions}")
    if prov.get("idc_version") != "v25" or prov["packages"].get("idc-index-data") != "25.1.1":
        fail("extraction provenance does not record IDC v25 / idc-index-data 25.1.1")

    payload = {
        "format": DATA_FORMAT,
        "n": int(len(d)),
        "meta": {
            "title": "IDC MRI Anatomy Explorer",
            "idc_version": prov["idc_version"],
            "idc_index_data": prov["packages"]["idc-index-data"],
            "idc_index": prov["packages"]["idc-index"],
            "classification_version": versions[0],
            "population_filter": prov.get("population_filter"),
            "regions": REGIONS,
            "inputs": [{k: r[k] for k in ("key", "path", "sha256", "status")} for r in inputs],
            "glossary": glossary(),
            "viewer_url_template": "https://viewer.imaging.datacommons.cancer.gov/v3/viewer/"
                                   "?StudyInstanceUIDs={StudyInstanceUID}&initialSeriesInstanceUID={SeriesInstanceUID}",
            "viewer_url_status": "provisional (Form A). Manual viewer-link checks (intended series opens, images render "
                                 "and scroll): MR064 (series 8, 63 images) in the local edition; MR023 (series 6, 55 "
                                 "images, same study) and MR052 (series 4, 15 images) from the hosted Artifact. No other "
                                 "series checked. Viewer-link checks are not anatomical validation",
        },
        "columns": encode(d),
        "qc": qc,
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    data_gz = gzip.compress(raw, compresslevel=9, mtime=0)
    OUT_DATA.parent.mkdir(parents=True, exist_ok=True)
    OUT_DATA.write_bytes(data_gz)

    standalone = build_standalone(data_gz)
    OUT_STANDALONE.parent.mkdir(parents=True, exist_ok=True)
    OUT_STANDALONE.write_bytes(standalone)

    import pyarrow  # noqa: F401  (version record only)
    manifest = {
        "title": "IDC MRI Anatomy Explorer: build manifest",
        "built_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "builder": "idc_mri_anatomy_explorer/build/build.py",
        "builder_sha256": sha256(Path(__file__)),
        "data_format": DATA_FORMAT,
        "idc_version": prov["idc_version"], "idc_index_data": prov["packages"]["idc-index-data"],
        "classification_version": versions[0],
        "software": {"python": platform.python_version(), "pandas": pd.__version__,
                     "numpy": np.__version__, "pyarrow": sys.modules["pyarrow"].__version__},
        "inputs": inputs,
        "excluded_fields": EXCLUDED,
        "counts": {"series": int(len(d)), "studies": int(d.StudyInstanceUID.nunique()),
                   "collections": int(d.collection_id.nunique()), "columns": int(d.shape[1]),
                   "cohort_qc_series": len(qc)},
        "outputs": [
            {"path": rel_out(OUT_DATA), "bytes": len(data_gz), "sha256": hashlib.sha256(data_gz).hexdigest(),
             "uncompressed_bytes": len(raw), "uncompressed_sha256": hashlib.sha256(raw).hexdigest()},
            {"path": rel_out(OUT_STANDALONE), "bytes": len(standalone),
             "sha256": hashlib.sha256(standalone).hexdigest()},
        ],
        "determinism": "explorer_data.json.gz depends only on the inputs (gzip mtime 0, sorted dictionaries, "
                       "fixed row order); this manifest's built_utc changes on every build",
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"series {len(d):,}  columns {d.shape[1]}  cohort/QC {len(qc)}")
    print(f"data  {len(raw)/1e6:.2f} MB json -> {len(data_gz)/1e6:.2f} MB gzip  sha256 {hashlib.sha256(data_gz).hexdigest()}")
    print(f"standalone {len(standalone)/1e6:.2f} MB")


if __name__ == "__main__":
    main()
