"""Independent expected values for validating the IDC MRI Anatomy Explorer.

Reads the SOURCE research files (not the dashboard dataset) and computes, with pandas,
the counts every test scenario must show. Writes validation/expected_results.json.

Run: ..\\idc_mri_cohort_v2\\.venvs\\cohortchar-idc25\\Scripts\\python.exe -I -B validation\\compute_expected.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent / "idc_mri_cohort_v2"  # sibling cohort package
CD = PROJECT / "cohort_design_v2"
SEL = CD / "05_cohort_selection"

# Facet key -> (source column, multi-valued)
FACETS = {
    "collection": ("collection_id", False), "object": ("object_type", False),
    "region": ("inferred_regions", True), "focus": ("inferred_imaging_focus", True),
    "status": ("classification_status", False), "plane": ("acquisition_plane", False),
    "weighting": ("weighting", False), "bpe": ("BodyPartExamined", False),
    "nreg": ("n_inferred_regions", False), "mrbasis": ("multi_region_basis", False),
    "evidence": ("evidence_type", False), "rule": ("decision_rule", False),
    "conflicts": ("field_conflicts", True), "unresolved": ("unresolved_reason", False),
    "candidates": ("candidate_regions", True), "possible": ("possible_additional_regions", True),
    "cautions": ("cautions", True), "kind": ("series_kind", True),
    "sequence": ("sequence_family", False), "contrast": ("contrast_state", False),
    "license": ("license_short_name", False),
}
SEARCH_COLS = ["collection_id", "SeriesDescription", "StudyDescription", "BodyPartExamined",
               "StudyInstanceUID", "SeriesInstanceUID"]


def load() -> pd.DataFrame:
    c = pd.read_parquet(CD / "02B1b_anatomical_classification/idc_mri_anatomical_classification_provisional.parquet")
    ch = pd.read_parquet(CD / "03_integrated_characterization/idc_mri_integrated_characterization.parquet",
                         columns=["SeriesInstanceUID", "acquisition_plane", "weighting", "sequence_family", "contrast_state"])
    p = pd.read_parquet(CD / "02A_population_inventory/idc_mri_population.parquet",
                        columns=["SeriesInstanceUID", "SeriesNumber", "instanceCount", "license_short_name"])
    d = c.merge(ch, on="SeriesInstanceUID", validate="1:1").merge(p, on="SeriesInstanceUID", validate="1:1")
    d["n_inferred_regions"] = d.n_inferred_regions.astype(str)

    # Cohort / QC tokens straight from the lock records.
    lk = pd.read_csv(SEL / "lock/cohort_lock_manifest.csv", dtype=str)
    rj = pd.read_csv(SEL / "lock/rejected_and_superseded.csv", dtype=str)
    fv = pd.read_csv(SEL / "visual_qc/consolidation/final_volumes.csv", dtype=str)
    rl = pd.read_csv(SEL / "selection/replacement_log.csv", dtype=str)
    code = {**dict(zip(lk.SeriesInstanceUID, lk.volume_code)), **dict(zip(rj.SeriesInstanceUID, rj.volume_code))}
    role = {u: "locked" for u in lk.SeriesInstanceUID}
    for u, stage in zip(rj.SeriesInstanceUID, rj.stage):
        role[u] = "rejected_technical" if stage == "technical QC" else "rejected_visual"
    reviewed = set(fv.volume_code)
    replacement = set(rl.replacement_series)
    d["qc_code"] = d.SeriesInstanceUID.map(code)

    def qc_tokens(u):
        if u not in role:
            return ["none"]
        t = [role[u], "any"]
        if u in replacement:
            t.append("replacement")
        if code[u] in reviewed:
            t.append("reviewed")
        return t
    d["qc_tokens"] = d.SeriesInstanceUID.map(qc_tokens)

    # Independent row order: collection, study, numeric series number (missing last), series UID.
    d["_sn"] = pd.to_numeric(d.SeriesNumber, errors="coerce").fillna(np.inf)
    d = d.sort_values(["collection_id", "StudyInstanceUID", "_sn", "SeriesInstanceUID"], kind="mergesort").reset_index(drop=True)
    return d


def tokens(v, multi):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ["(missing)"]
    if v == "":
        return ["(none)"]
    if multi:
        return [t.strip() for t in str(v).split(";") if t.strip()]
    return [str(v)]


TOKCACHE: dict[str, list] = {}


def facet_tokens(d, key):
    if key not in TOKCACHE:
        if key == "qc":
            TOKCACHE[key] = list(d.qc_tokens)
        else:
            col, multi = FACETS[key]
            TOKCACHE[key] = [tokens(v, multi) for v in d[col].astype(object).where(d[col].notna(), None)]
    return TOKCACHE[key]


def facet_mask(d, key, selected, mode="any"):
    sel = set(selected)
    toks = facet_tokens(d, key)
    if mode == "all":
        return np.array([sel.issubset(t) for t in toks])
    return np.array([bool(sel.intersection(t)) for t in toks])


def search_mask(d, q):
    q = q.strip().lower()
    m = np.zeros(len(d), dtype=bool)
    for c in SEARCH_COLS:
        m |= d[c].fillna("").str.lower().str.contains(q, regex=False).to_numpy()
    m |= d.qc_code.fillna("").str.lower().str.contains(q, regex=False).to_numpy() & d.qc_code.notna().to_numpy()
    return m


def masks(d, state, skip=None):
    m = np.ones(len(d), dtype=bool)
    for key, sel in state.get("sel", {}).items():
        if key == skip or not sel:
            continue
        mode = state.get("mode", {}).get(key, "any") if key == "region" else "any"
        m &= facet_mask(d, key, sel, mode)
    if state.get("q", "").strip():
        m &= search_mask(d, state["q"])
    return m


def summary(sub):
    n = sub.n_inferred_regions.astype(int)
    return {"series": int(len(sub)), "studies": int(sub.StudyInstanceUID.nunique()),
            "collections": int(sub.collection_id.nunique()),
            "unresolved": int((sub.classification_status == "unresolved").sum()),
            "multi": int((n == 2).sum()), "assignments": int(n.sum()), "noRegion": int((n == 0).sum())}


def result_counts(d, state, key):
    m = masks(d, state)
    c: dict[str, int] = {}
    for t, keep in zip(facet_tokens(d, key), m):
        if keep:
            for x in t:
                c[x] = c.get(x, 0) + 1
    return {"base": int(m.sum()), "counts": dict(sorted(c.items()))}


def token_counts(d, state, key, want):
    m = masks(d, state, skip=key)
    toks = [t for t, keep in zip(facet_tokens(d, key), m) if keep]
    return {"base": int(m.sum()), "counts": {w: int(sum(w in t for t in toks)) for w in want}}


SORT_COLS = {"series": "SeriesDescription", "instances": "instanceCount", "qc": "qc_code", "bpe": "BodyPartExamined"}


def sorted_page(d, state):
    m = masks(d, state)
    sub = d[m].copy()
    key, direction = state["sort"]["key"], state["sort"]["dir"]
    col = SORT_COLS[key]
    sub["_null"] = sub[col].isna()
    sub["_pos"] = sub.index
    if key == "instances":
        sub["_v"] = sub[col].astype(float)
    else:
        sub["_v"] = sub[col].fillna("")
    asc = direction == "asc"
    sub = sub.sort_values(["_null", "_v", "_pos"], ascending=[True, asc, True], kind="mergesort")
    page, size = state.get("page", 1), state.get("size", 50)
    return list(sub.SeriesInstanceUID.iloc[(page - 1) * size: page * size])


SCENARIOS = [
    ("S00", "full population", {}),
    ("S01", "human only", {"sel": {"object": ["human"]}}),
    ("S02", "region pelvis", {"sel": {"region": ["pelvis"]}}),
    ("S03", "region pelvis OR lower_limb", {"sel": {"region": ["pelvis", "lower_limb"]}}),
    ("S04", "region pelvis AND lower_limb", {"sel": {"region": ["pelvis", "lower_limb"]}, "mode": {"region": "all"}}),
    ("S05", "no region assigned", {"sel": {"region": ["(none)"]}}),
    ("S06", "unresolved", {"sel": {"status": ["unresolved"]}}),
    ("S07", "unresolved with abdomen candidate", {"sel": {"status": ["unresolved"], "candidates": ["abdomen"]}}),
    ("S08", "not applicable", {"sel": {"status": ["not_applicable"]}}),
    ("S09", "multi-region", {"sel": {"nreg": ["2"]}}),
    ("S10", "human, abdomen, inferred, axial", {"sel": {"object": ["human"], "region": ["abdomen"], "status": ["inferred"], "plane": ["axial"]}}),
    ("S11", "pelvis, axial, T2", {"sel": {"region": ["pelvis"], "plane": ["axial"], "weighting": ["T2"]}}),
    ("S12", "BodyPartExamined missing", {"sel": {"bpe": ["(missing)"]}}),
    ("S13", "BodyPartExamined missing, breast", {"sel": {"bpe": ["(missing)"], "region": ["breast"]}}),
    ("S14", "study text only, D32", {"sel": {"evidence": ["study_text_only"], "rule": ["D32"]}}),
    ("S15", "tag/study disjoint conflict", {"sel": {"conflicts": ["BodyPartExamined~StudyDescription:disjoint"]}}),
    ("S16", "mixed-study caution", {"sel": {"cautions": ["W_MIXED_STUDY"]}}),
    ("S17", "U1 multi-region study", {"sel": {"unresolved": ["U1_multi_region_study"]}}),
    ("S18", "focus liver (in any combination)", {"sel": {"focus": ["liver"]}}),
    ("S19", "prostate focus, diffusion", {"sel": {"focus": ["prostate"], "weighting": ["diffusion"]}}),
    ("S20", "locked cohort", {"sel": {"qc": ["locked"]}}),
    ("S21", "rejected at visual QC", {"sel": {"qc": ["rejected_visual"]}}),
    ("S22", "rejected at technical QC", {"sel": {"qc": ["rejected_technical"]}}),
    ("S23", "replacement series", {"sel": {"qc": ["replacement"]}}),
    ("S24", "visually reviewed", {"sel": {"qc": ["reviewed"]}}),
    ("S25", "no cohort/QC record", {"sel": {"qc": ["none"]}}),
    ("S26", "any cohort/QC record", {"sel": {"qc": ["any"]}}),
    ("S27", "search MR064 (known mismatch)", {"q": "MR064"}),
    ("S28", "search a StudyInstanceUID", {"q": "1.3.6.1.4.1.14519.5.2.1.2692.1975.243667887629664446484818904790"}),
    ("S29", "search description, case-insensitive", {"q": "t1_tse_tra (320)"}),
    ("S30", "search pelvis, human", {"q": "pelvis", "sel": {"object": ["human"]}}),
    ("S31", "CC BY-NC collection", {"sel": {"collection": ["duke_breast_cancer_mri"]}}),
    ("S32", "unknown plane and weighting", {"sel": {"plane": ["unknown"], "weighting": ["unknown"]}}),
    ("S33", "junction-structure multi-region", {"sel": {"mrbasis": ["junction_structure"]}}),
    ("S34", "possible additional region neck", {"sel": {"possible": ["neck"]}}),
    ("S35", "localizers", {"sel": {"kind": ["localizer"]}}),
    ("S36", "mouse head", {"sel": {"object": ["mouse"], "region": ["head"]}}),
    ("S37", "search for '<' (markup characters)", {"q": "<"}),
    ("S38", "visually rejected, pelvis inferred", {"sel": {"qc": ["rejected_visual"], "region": ["pelvis"]}}),
    ("S39", "two collections OR, T1", {"sel": {"collection": ["tcga_kirc", "cptac_sar"], "weighting": ["T1"]}}),
    # Task 3 regression scenarios.
    ("S40", "human, pelvis, cptac_sar", {"sel": {"object": ["human"], "region": ["pelvis"], "collection": ["cptac_sar"]}}),
    ("S41", "U2 tag/study conflict", {"sel": {"unresolved": ["U2_tag_study_conflict"]}}),
    ("S42", "U5 no evidence", {"sel": {"unresolved": ["U5_no_evidence"]}}),
    ("S43", "empty result: human, not applicable", {"sel": {"object": ["human"], "status": ["not_applicable"]}}),
    ("S44", "custom population: mouse or canine", {"sel": {"object": ["mouse", "canine"]}}),
    ("S45", "region lower_limb, collection-protocol evidence", {"sel": {"region": ["lower_limb"], "evidence": ["collection_protocol"]}}),
]
# Chart semantics: token counts over the rows that pass EVERY filter (including the facet's own).
CHART_CHECKS = {
    "S00": ["region", "status", "object"],
    "S02": ["region"],
    "S03": ["region"],
    "S04": ["region"],
    "S09": ["region"],
    "S11": ["region", "status", "object"],
    "S40": ["region", "qc", "object", "collection"],
    "S43": ["region", "status"],
    "S44": ["object", "region"],
}
# Values stated in the Task 3 brief; the script stops if the source data disagree.
USER_STATED = {
    "S40": {"series": 38, "studies": 3, "qc": {"locked": 2, "rejected_visual": 4, "none": 32}},
    "S11": {"series": 1977, "studies": 1767},
    "S41": {"series": 93},
    "S42": {"series": 265},
}
TOKEN_CHECKS = {
    "S00": ("region", ["pelvis", "breast", "lower_limb", "(none)"]),
    "S10": ("region", ["abdomen", "pelvis", "(none)"]),
    "S11": ("weighting", ["T2", "T1", "diffusion"]),
    "S20": ("status", ["inferred", "unresolved"]),
    "S06": ("candidates", ["abdomen", "pelvis", "(none)"]),
    "S31": ("license", ["CC BY-NC 4.0"]),
}
TOKEN_CHECKS_ALL = {"S11": ["region", "weighting", "plane"], "S40": ["region", "object", "qc"]}


def token_counts_all(d, state, key):
    m = masks(d, state, skip=key)
    c: dict[str, int] = {}
    for t, keep in zip(facet_tokens(d, key), m):
        if keep:
            for x in t:
                c[x] = c.get(x, 0) + 1
    return {"base": int(m.sum()), "counts": dict(sorted(c.items()))}


SORT_SCENARIOS = [
    ("T01", "pelvis, series description ascending, page 1", {"sel": {"region": ["pelvis"]}, "sort": {"key": "series", "dir": "asc"}, "page": 1, "size": 50}),
    ("T02", "all, images descending, page 3", {"sort": {"key": "instances", "dir": "desc"}, "page": 3, "size": 25}),
    ("T03", "all, cohort code ascending, page 2", {"sort": {"key": "qc", "dir": "asc"}, "page": 2, "size": 50}),
    ("T04", "unresolved, BodyPart descending (missing last)", {"sel": {"status": ["unresolved"]}, "sort": {"key": "bpe", "dir": "desc"}, "page": 4, "size": 100}),
]


def main():
    d = load()
    out = {"note": "Computed from the source research files with pandas, independently of the dashboard dataset.",
           "fixed": {}, "scenarios": [], "sorts": [], "known": {}}
    n = d.n_inferred_regions.astype(int)
    out["fixed"] = {
        "series": int(d.SeriesInstanceUID.nunique()), "rows": int(len(d)), "studies": int(d.StudyInstanceUID.nunique()),
        "collections": int(d.collection_id.nunique()),
        "inferred": int((d.classification_status == "inferred").sum()),
        "unresolved": int((d.classification_status == "unresolved").sum()),
        "not_applicable": int((d.classification_status == "not_applicable").sum()),
        "multi_region": int((n == 2).sum()), "anatomical_assignments": int(n.sum()),
        "expanded_rows_keeping_empty": int(n.clip(lower=1).sum()),
        "human_non_cadaver": int((d.object_type == "human").sum()),
        "locked": int(sum("locked" in t for t in d.qc_tokens)),
        "rejected_or_superseded": int(sum(("rejected_visual" in t) or ("rejected_technical" in t) for t in d.qc_tokens)),
        "anatomical_rejections": int(sum("rejected_visual" in t for t in d.qc_tokens)),
        "technical_rejections": int(sum("rejected_technical" in t for t in d.qc_tokens)),
        "visually_screened": int(sum("reviewed" in t for t in d.qc_tokens)),
    }
    for sid, desc, st in SCENARIOS:
        sub = d[masks(d, st)]
        rec = {"id": sid, "desc": desc, "state": st, "expected": summary(sub)}
        if sid in TOKEN_CHECKS:
            key, want = TOKEN_CHECKS[sid]
            rec["tokens"] = {"facet": key, **token_counts(d, st, key, want)}
        if sid in CHART_CHECKS:
            rec["chart"] = {k: result_counts(d, st, k) for k in CHART_CHECKS[sid]}
        if sid in TOKEN_CHECKS_ALL:
            rec["sidebar"] = {k: token_counts_all(d, st, k) for k in TOKEN_CHECKS_ALL[sid]}
        if len(sub) <= 12:
            rec["uids"] = sorted(sub.SeriesInstanceUID)
        if sid in USER_STATED:
            u = USER_STATED[sid]
            got = {"series": rec["expected"]["series"], "studies": rec["expected"]["studies"]}
            for k in ("series", "studies"):
                if k in u and u[k] != got[k]:
                    raise SystemExit(f"{sid}: brief states {k}={u[k]}, source data give {got[k]}")
            if "qc" in u:
                qc = rec["chart"]["qc"]["counts"]
                for k, v in u["qc"].items():
                    if qc.get(k, 0) != v:
                        raise SystemExit(f"{sid}: brief states qc {k}={v}, source data give {qc.get(k, 0)}")
            rec["user_stated"] = u
        out["scenarios"].append(rec)
    for sid, desc, st in SORT_SCENARIOS:
        out["sorts"].append({"id": sid, "desc": desc, "state": st, "page_uids": sorted_page(d, st)})

    # Known mismatch and same-study examples.
    lk = pd.read_csv(SEL / "lock/cohort_lock_manifest.csv", dtype=str)
    rj = pd.read_csv(SEL / "lock/rejected_and_superseded.csv", dtype=str)
    uid = {**dict(zip(lk.volume_code, lk.SeriesInstanceUID)), **dict(zip(rj.volume_code, rj.SeriesInstanceUID))}
    for code in ["MR064", "MR023", "MR048", "MR052", "MR066", "MR065"]:
        r = d[d.SeriesInstanceUID == uid[code]].iloc[0]
        out["known"][code] = {
            "SeriesInstanceUID": r.SeriesInstanceUID, "StudyInstanceUID": r.StudyInstanceUID,
            "SeriesNumber": r.SeriesNumber, "SeriesDescription": r.SeriesDescription, "instanceCount": int(r.instanceCount),
            "inferred_regions": r.inferred_regions, "classification_status": r.classification_status,
            "viewer_url": ("https://viewer.imaging.datacommons.cancer.gov/v3/viewer/?StudyInstanceUIDs="
                           f"{r.StudyInstanceUID}&initialSeriesInstanceUID={r.SeriesInstanceUID}"),
            "study_series": int((d.StudyInstanceUID == r.StudyInstanceUID).sum()),
        }
    # Selected series versus the filtered result (out-of-filter notice). Membership and result size
    # come from the pandas masks; the selected series never enters the computation.
    F = {"region": ["pelvis"], "plane": ["axial"], "weighting": ["T2"]}
    SEL_CASES = [
        ("M01", "MR023 with pelvis + axial + T2", {"sel": F}, "MR023"),
        ("M02", "MR064 with pelvis + axial + T2", {"sel": F}, "MR064"),
        ("M03", "MR064 with pelvis + axial + T1", {"sel": {**F, "weighting": ["T1"]}}, "MR064"),
        ("M04", "MR066 (replacement of MR064) with pelvis + axial + T2", {"sel": F}, "MR066"),
        ("M05", "MR064 with pelvis + axial (weighting filter removed)", {"sel": {"region": ["pelvis"], "plane": ["axial"]}}, "MR064"),
        ("M06", "MR023 with zero matching results (human + not applicable)", {"sel": {"object": ["human"], "status": ["not_applicable"]}}, "MR023"),
        ("M07", "MR023 with pelvis + axial + T2 and search 'tcga'", {"sel": F, "q": "tcga"}, "MR023"),
        ("M08", "MR023 with pelvis + axial + T2 and search 'cptac_sar'", {"sel": F, "q": "cptac_sar"}, "MR023"),
    ]
    out["selection_membership"] = []
    for cid, desc, stt, code in SEL_CASES:
        mm = masks(d, stt)
        sel_uid = uid[code]
        out["selection_membership"].append({"id": cid, "desc": desc, "state": stt, "code": code, "SeriesInstanceUID": sel_uid,
                                            "result_series": int(mm.sum()), "in_result": bool(mm[(d.SeriesInstanceUID == sel_uid).to_numpy()].any())})
    # Intended region of every cohort series, from the sampling slot of the lock / initial selection records.
    init = pd.read_csv(SEL / "selection/initial_selection_manifest.csv", dtype=str)
    slot = {**dict(zip(init.volume_code, init.sampling_row)), **dict(zip(lk.volume_code, lk.sampling_row))}
    fv = pd.read_csv(SEL / "visual_qc/consolidation/final_volumes.csv", dtype=str)
    out["intended_regions"] = {}
    for c in sorted(uid):
        r = slot[c].split()[0]
        v = fv[fv.volume_code == c]
        out["intended_regions"][c] = {"SeriesInstanceUID": uid[c], "sampling_row": slot[c], "intended_region": r,
                                      "visual_qc_intended_region": v.intended_region.iloc[0] if len(v) else None}
    if any(x["visual_qc_intended_region"] not in (None, x["intended_region"]) for x in out["intended_regions"].values()):
        raise SystemExit("sampling slot and visual QC intended region disagree")
    # Series whose descriptions contain markup characters (safe-rendering probes).
    p1 = d[d.SeriesDescription.fillna("").str.contains("<", regex=False)].iloc[0]
    p2 = d[d.StudyDescription.fillna("").str.contains("&", regex=False)
           & d.StudyDescription.fillna("").str.contains("'", regex=False)]
    p2 = p2.iloc[0] if len(p2) else d[d.StudyDescription.fillna("").str.contains("'", regex=False)].iloc[0]
    out["markup_probes"] = [
        {"SeriesInstanceUID": p1.SeriesInstanceUID, "field": "SeriesDescription", "text": p1.SeriesDescription},
        {"SeriesInstanceUID": p2.SeriesInstanceUID, "field": "StudyDescription", "text": p2.StudyDescription},
    ]
    (HERE / "expected_results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out["fixed"], indent=1))
    print("scenarios", len(out["scenarios"]), "sorts", len(out["sorts"]))
    print("markup probes:", [p["text"] for p in out["markup_probes"]])


if __name__ == "__main__":
    main()
