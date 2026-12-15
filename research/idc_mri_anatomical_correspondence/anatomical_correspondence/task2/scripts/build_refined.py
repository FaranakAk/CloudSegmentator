"""Build the Task 2 refined (v2) correspondence from the Task 1 baseline plus the v2 curation layer.

Stdlib only. Task 1 files are read, never modified. Every count used by the workbook, the meeting
summary and the figures is computed here and written to refined/statistics_v2.json.

Inputs  : ../correspondence/*.csv, ../inventories/unified_native_label_inventory.csv,
          ../questions/unresolved_questions_and_evidence_gaps.csv,
          curation/refinement_v2.csv, curation/pairwise_overrides_v2.csv, curation/task2_findings.csv
Outputs : refined/correspondence_v2.csv, pairwise_v2.csv, comparison_targets_v2.csv,
          native_label_disposition_v2.csv, harmonization_rules_v2.csv, statistics_v2.json,
          validation/build_checks_v2.csv
"""
import csv, json, os, collections, itertools, sys

HERE = os.path.dirname(os.path.abspath(__file__))
T2 = os.path.dirname(HERE)
AC = os.path.dirname(T2)
OUT = os.path.join(T2, "refined")
VAL = os.path.join(T2, "validation")
MODELS = ["TS", "MRS", "VIBE", "IMPACT"]
TYPES = {"DIRECT", "DIRECT_SCOPE_DIFFERENCE", "UNION_TRANSFORM", "PARTIAL", "UNRESOLVED", "NON_EQUIVALENT", "SINGLE_MODEL"}
ELIG = ["DIRECTLY_COMPARABLE_CANDIDATE", "CONDITIONALLY_COMPARABLE", "PENDING_INVESTIGATION", "NOT_COMPARABLE", "NOT_APPLICABLE_SINGLE_MODEL"]
STATUS = ["PRIMARY_TARGET", "SUBDIVISION", "RELATION_ONLY", "SINGLE_MODEL_TARGET", "RESIDUAL_TISSUE"]
EVID = ["E0_NAME_LEVEL", "E1_DOCUMENTED", "E2_PRIOR_OBSERVATION", "E3_OUTPUT_MEASURED"]
NONRED_EXCEPTIONS = {"VIBE/ID100-Dataset100/69": "vertebra_body contributes to C025 (vertebral bodies) and C026 (whole vertebrae): separate anatomical targets by researcher decision"}
CODING_SCHEME = "99IDCMRAC"   # proposed private harmonization coding scheme for future DICOM SEG; not finalized semantics, not validated DICOM coding, not SNOMED
CHECKS = []


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def wr(p, rows, keys=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    keys = keys or list(dict.fromkeys(k for r in rows for k in r))
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="raise"); w.writeheader(); w.writerows(rows)


def check(cid, ok, detail):
    CHECKS.append({"check_id": cid, "result": "PASS" if ok else "FAIL", "detail": detail})


def keys_of(r, m):
    return [k.strip() for k in r[m + "_native_keys"].split("+") if k.strip()]


def evidence_from_basis(basis):
    b = basis.lower()
    if any(t in b for t in ("o1", "o2", "f-0", "observ", "behavioural")):
        return "E2_PRIOR_OBSERVATION"
    if any(t in b for t in ("document", "paper", "readme", "dataset", "source statement", "cads", "author")):
        return "E1_DOCUMENTED"
    return "E0_NAME_LEVEL"


def default_status(r):
    if r["correspondence_type"] == "SINGLE_MODEL":
        return "RESIDUAL_TISSUE" if r["base_corr_id"].startswith("C049") else "SINGLE_MODEL_TARGET"
    if r["correspondence_type"] in ("PARTIAL", "NON_EQUIVALENT") and r["comparison_eligibility"] == "NOT_COMPARABLE":
        return "RELATION_ONLY"
    return "PRIMARY_TARGET"


def join(*xs):
    return " | ".join(x for x in xs if x)


def main():
    t1 = rd(os.path.join(AC, "correspondence", "preliminary_correspondence.csv"))
    t1pw = rd(os.path.join(AC, "correspondence", "pairwise_relationships.csv"))
    inv = rd(os.path.join(AC, "inventories", "unified_native_label_inventory.csv"))
    ref = {r["base_corr_id"]: r for r in rd(os.path.join(T2, "curation", "refinement_v2.csv"))}
    pov = rd(os.path.join(T2, "curation", "pairwise_overrides_v2.csv"))
    fnd = {r["finding_id"]: r for r in rd(os.path.join(T2, "curation", "task2_findings.csv"))}
    bases = {r["base_corr_id"] for r in t1}
    check("V2-IN-01", all(b in bases for b in ref), "every refinement_v2 base_corr_id exists in Task 1 (%d rows)" % len(ref))
    check("V2-IN-02", all(f in fnd for r in ref.values() for f in r["task2_finding_ids"].split(";") if f),
          "every task2_finding_id cited in refinement_v2 exists in task2_findings.csv")

    rows = []
    for r in t1:
        b = r["base_corr_id"]; f = ref.get(b, {})
        ctype = f.get("v2_correspondence_type") or r["correspondence_type"]
        elig = f.get("v2_comparison_eligibility") or r["comparison_eligibility"]
        status = f.get("target_status") or default_status(r)
        evid = f.get("evidence_strength_override") or evidence_from_basis(r["evidence_basis"])
        changed = ctype != r["correspondence_type"] or elig != r["comparison_eligibility"]
        side = {"left": "L", "right": "R", "none": "-"}.get(r["side"], r["side"])
        o = {"corr_id": r["corr_id"], "base_corr_id": b, "target_code": "%s:%s" % (CODING_SCHEME, r["corr_id"]),
             "canonical_target": r["structure"], "laterality": side,
             "target_family": f.get("target_family") or b, "target_status": status,
             "n_models": int(r["n_models"]), "models_present": r["models_present"]}
        for m in MODELS:
            o[m + "_native_labels"] = r[m + "_native_labels"]
            o[m + "_form"] = r[m + "_form"]
            o[m + "_native_keys"] = r[m + "_native_keys"]
        o.update({"anatomical_relationship": ctype, "comparison_eligibility": elig, "evidence_strength": evid,
                  "eligibility_conditions": join(r["eligibility_conditions"], f.get("v2_conditions_add", "")),
                  "known_scope_differences": join(r["known_scope_differences"], f.get("v2_scope_add", "")),
                  "evidence_basis_task1": r["evidence_basis"],
                  "finding_ids": ";".join(x for x in (r["finding_ids"], f.get("task2_finding_ids", "")) if x),
                  "question_ids": r["question_ids"], "notes": r["notes"],
                  "task1_correspondence_type": r["correspondence_type"], "task1_comparison_eligibility": r["comparison_eligibility"],
                  "changed_in_v2": "Y" if changed else "N", "change_note": f.get("change_note", "")})
        rows.append(o)

    # ---- pairwise v2 ---------------------------------------------------------------------------
    ovr = {(p["corr_id"], frozenset((p["model_a"], p["model_b"]))): p for p in pov}
    used = set()
    pw = []
    status_by = {r["corr_id"]: r for r in rows}
    for p in t1pw:
        base = status_by[p["corr_id"]]["base_corr_id"]
        k = (base, frozenset((p["model_a"], p["model_b"])))
        q = ovr.get(k)
        if q: used.add(k)
        pw.append({"corr_id": p["corr_id"], "base_corr_id": base, "canonical_target": p["structure"],
                   "model_a": p["model_a"], "model_b": p["model_b"], "model_a_labels": p["model_a_labels"], "model_b_labels": p["model_b_labels"],
                   "transformation_required": p["transformation_required"],
                   "pair_relationship": q["pair_relationship"] if q else p["pair_relationship"],
                   "pair_eligibility": q["pair_eligibility"] if q else p["pair_eligibility"],
                   "rationale": q["rationale"] if q else p["pair_specific_rationale"],
                   "task1_pair_relationship": p["pair_relationship"], "task1_pair_eligibility": p["pair_eligibility"],
                   "changed_in_v2": "Y" if q and (q["pair_relationship"] != p["pair_relationship"] or q["pair_eligibility"] != p["pair_eligibility"]) else "N",
                   "target_status": status_by[p["corr_id"]]["target_status"], "question_ids": p["question_ids"]})
    check("V2-PW-01", used == set(ovr), "every pairwise override matched a Task 1 pair (%d/%d)" % (len(used), len(ovr)))
    check("V2-PW-02", len(pw) == len(t1pw), "pairwise row count preserved (%d)" % len(pw))

    # eligible model set per row: models in >=1 pair that is DIRECT or CONDITIONAL
    good = ("DIRECTLY_COMPARABLE_CANDIDATE", "CONDITIONALLY_COMPARABLE")
    elig_models = collections.defaultdict(set)
    for p in pw:
        if p["pair_eligibility"] in good:
            elig_models[p["corr_id"]] |= {p["model_a"], p["model_b"]}
    core_t1 = {r["corr_id"] for r in t1 if r["n_models"] == "4" and r["comparison_eligibility"] == "DIRECTLY_COMPARABLE_CANDIDATE"}
    for o in rows:
        em = [m for m in MODELS if m in elig_models[o["corr_id"]]]
        o["comparable_models"] = ";".join(em)
        o["n_comparable_models"] = len(em)
        core = o["target_status"] == "PRIMARY_TARGET" and o["n_models"] == 4 and o["comparison_eligibility"] == "DIRECTLY_COMPARABLE_CANDIDATE"
        o["primary_four_model_core"] = "Y" if core else "N"
        if o["target_status"] == "PRIMARY_TARGET" and o["n_models"] >= 2:
            if core:
                o["comparison_set"] = "FOUR_MODEL_PRIMARY_CORE"
            elif len(em) == 4:
                o["comparison_set"] = "FOUR_MODEL_CONDITIONAL"
            elif len(em) >= 2:
                o["comparison_set"] = "%d_MODEL_%s" % (len(em), "SUBSET" if o["n_models"] > len(em) else "TARGET")
            else:
                o["comparison_set"] = "NOT_YET_COMPARABLE"
        else:
            o["comparison_set"] = {"SUBDIVISION": "SUBDIVISION_OF_PRIMARY", "RELATION_ONLY": "RELATION_NOT_TARGET",
                                   "SINGLE_MODEL_TARGET": "SINGLE_MODEL_DESCRIPTIVE", "RESIDUAL_TISSUE": "RESIDUAL_TISSUE_DESCRIPTIVE"}.get(o["target_status"], "MULTI_MODEL_" + o["target_status"])
        o["summary_category"] = {"DIRECTLY_COMPARABLE_CANDIDATE": "SHARED_DIRECTLY_COMPARABLE_CANDIDATE", "CONDITIONALLY_COMPARABLE": "SHARED_CONDITIONALLY_COMPARABLE",
                                 "PENDING_INVESTIGATION": "SHARED_UNRESOLVED", "NOT_COMPARABLE": "NON_EQUIVALENT_OR_PART_WHOLE",
                                 "NOT_APPLICABLE_SINGLE_MODEL": "UNIQUE_TO_ONE_MODEL"}.get(o["comparison_eligibility"], "INVALID_VOCABULARY")
    core_v2 = {o["corr_id"] for o in rows if o["primary_four_model_core"] == "Y"}
    check("V2-CORE-01", core_v2 == core_t1 and len(core_v2) == 20, "primary four-model core unchanged from Task 1: %d rows (%s)" % (len(core_v2), ", ".join(sorted(core_v2))))
    iliac_core = [o["corr_id"] for o in rows if o["base_corr_id"] in ("C018", "C019") and o["primary_four_model_core"] == "Y"]
    check("V2-CORE-02", not iliac_core, "iliac rows excluded from the primary four-model core")

    # ---- validation of vocabularies / preservation -----------------------------------------------
    check("V2-VOC-01", all(o["anatomical_relationship"] in TYPES for o in rows), "anatomical_relationship vocabulary")
    check("V2-VOC-02", all(o["comparison_eligibility"] in ELIG for o in rows), "comparison_eligibility vocabulary")
    check("V2-VOC-03", all(o["target_status"] in STATUS for o in rows), "target_status vocabulary")
    check("V2-VOC-04", all(o["evidence_strength"] in EVID for o in rows), "evidence_strength vocabulary")
    check("V2-VOC-05", all(p["pair_eligibility"] in ELIG for p in pw), "pair_eligibility vocabulary")
    check("V2-PRES-01", len(rows) == len(t1) and [o["corr_id"] for o in rows] == [r["corr_id"] for r in t1], "101 Task 1 correspondence IDs preserved in order" if len(rows) == 101 else "row count %d" % len(rows))
    check("V2-PRES-02", all(o[m + "_native_keys"] == r[m + "_native_keys"] and o[m + "_native_labels"] == r[m + "_native_labels"] for o, r in zip(rows, t1) for m in MODELS),
          "exact native labels and keys preserved for all models")
    check("V2-PRES-03", len({o["target_code"] for o in rows}) == len(rows), "target codes unique")
    check("V2-CHG-01", all(o["change_note"] and o["finding_ids"] for o in rows if o["changed_in_v2"] == "Y"), "every changed row has a change note and finding IDs")
    check("V2-CHG-02", all(o["evidence_strength"] == "E3_OUTPUT_MEASURED" for o in rows if o["changed_in_v2"] == "Y"), "every eligibility/relationship change is backed by Task 2 output measurements")
    single_ok = all((o["n_models"] == 1) == (o["anatomical_relationship"] == "SINGLE_MODEL") for o in rows)
    check("V2-VOC-06", single_ok, "SINGLE_MODEL relationship iff exactly one model present")

    # ---- nonredundancy -------------------------------------------------------------------------
    prim = [o for o in rows if o["target_status"] == "PRIMARY_TARGET" and o["n_models"] >= 2]
    seen = collections.defaultdict(list)
    for o in prim:
        for m in MODELS:
            for k in keys_of(o, m):
                seen[k].append(o["corr_id"])
    dups = {k: v for k, v in seen.items() if len(v) > 1}
    undeclared = {k: v for k, v in dups.items() if k not in NONRED_EXCEPTIONS}
    check("V2-NR-01", not undeclared, "each native key contributes to at most one primary multi-model target (declared exceptions: %s; undeclared: %s)" % (
        "; ".join("%s in %s" % (k, ",".join(v)) for k, v in dups.items() if k in NONRED_EXCEPTIONS) or "none", undeclared or "none"))
    fam_prim = collections.Counter((o["target_family"], o["laterality"]) for o in prim)
    sub_fams = {(o["target_family"]) for o in rows if o["target_status"] == "SUBDIVISION"}
    check("V2-NR-02", all(any(f == p["target_family"] for p in prim) for f in sub_fams), "every subdivision family has a primary target")

    # ---- native label disposition v2 ----------------------------------------------------------
    disp = []
    by_key = collections.defaultdict(list)
    for o in rows:
        for m in MODELS:
            for k in keys_of(o, m):
                by_key[k].append(o)
    pw_by = collections.defaultdict(list)
    for p in pw:
        pw_by[p["corr_id"]].append(p)
    for r in inv:
        k, m = r["native_key"], r["model"]
        if r["counted_anatomical"] != "yes":
            d = "EXCLUDED_NOT_AN_MRI_OUTPUT_LABEL"
        else:
            rs = by_key.get(k, [])
            comp = [o for o in rs if o["n_models"] >= 2 and o["target_status"] in ("PRIMARY_TARGET", "SUBDIVISION") and
                    any(p["pair_eligibility"] in good and m in (p["model_a"], p["model_b"]) for p in pw_by[o["corr_id"]])]
            pend = [o for o in rs if o["n_models"] >= 2 and o["target_status"] in ("PRIMARY_TARGET", "SUBDIVISION")]
            rel = [o for o in rs if o["target_status"] == "RELATION_ONLY"]
            if r["label_status"] == "RESIDUAL_TISSUE_OUTPUT":
                d = "RESIDUAL_TISSUE_CLASS"
            elif comp:
                d = "COMPARABLE_COUNTERPART"
            elif pend:
                d = "COUNTERPART_PENDING_OR_NOT_COMPARABLE"
            elif rel:
                d = "RELATION_ONLY"
            else:
                d = "UNIQUE_NO_COUNTERPART"
        disp.append({"native_key": k, "model": m, "native_name": r["native_name"], "label_status": r["label_status"],
                     "corr_ids": ";".join(o["corr_id"] for o in by_key.get(k, [])), "disposition_v2": d})
    cov = {o: 0 for o in ()}
    for r in inv:
        if r["counted_anatomical"] == "yes" and r["native_key"] not in by_key:
            cov[r["native_key"]] = 1
    check("V2-DISP-01", not cov, "every counted native output label appears in >=1 correspondence row (%d missing)" % len(cov))

    # ---- statistics -----------------------------------------------------------------------------
    st = collections.OrderedDict()
    out_labels = {m: sum(1 for r in inv if r["model"] == m and r["counted_anatomical"] == "yes") for m in MODELS}
    named = {m: sum(1 for r in inv if r["model"] == m and r["label_status"] == "ANATOMICAL_OUTPUT") for m in MODELS}
    resid = {m: sum(1 for r in inv if r["model"] == m and r["label_status"] == "RESIDUAL_TISSUE_OUTPUT") for m in MODELS}
    excl = {m: sum(1 for r in inv if r["model"] == m and r["counted_anatomical"] != "yes") for m in MODELS}
    st["native_output_labels"] = out_labels
    st["named_anatomical_structures"] = named
    st["residual_tissue_classes"] = resid
    st["defined_but_not_mri_output_classes"] = excl
    check("V2-CNT-01", out_labels == {"TS": 50, "MRS": 40, "VIBE": 71, "IMPACT": 126} and named["VIBE"] == 67 and resid["VIBE"] == 4,
          "output labels TS 50 / MRS 40 / VIBE 71 (67 named + 4 residual) / IMPACT 126")
    st["total_mri_output_labels"] = sum(out_labels.values())
    st["total_named_anatomical_output_labels"] = sum(named.values())
    st["total_residual_tissue_classes"] = sum(resid.values())
    check("V2-CNT-05", (st["total_mri_output_labels"], st["total_named_anatomical_output_labels"], st["total_residual_tissue_classes"]) == (287, 283, 4),
          "totals: 287 MRI output labels = 283 named anatomical + 4 residual tissue classes")
    st["selected_target_definition"] = ("Selected multi-model comparison targets: PRIMARY_TARGET rows present in >=2 models; each native key contributes to at most one "
                                        "selected target, with one intentional exception (VIBE vertebra_body in C025 vertebral bodies and C026 whole vertebrae). "
                                        "A curated analysis set, not statistically independent targets.")
    st["target_code_note"] = ("99IDCMRAC:<corr_id> are proposed harmonization codes (private coding scheme) for future DICOM SEG implementation; "
                              "they are not finalized semantic definitions or validated DICOM coding, and SNOMED mapping is not finalized.")
    st["correspondence_rows"] = len(rows)
    st["base_correspondence_entries"] = len({o["base_corr_id"] for o in rows})
    st["rows_by_target_status"] = dict(collections.Counter(o["target_status"] for o in rows))
    st["rows_by_n_models"] = {str(k): v for k, v in sorted(collections.Counter(o["n_models"] for o in rows).items(), reverse=True)}
    st["rows_by_n_models_and_eligibility"] = {str(n): dict(collections.Counter(o["comparison_eligibility"] for o in rows if o["n_models"] == n)) for n in (4, 3, 2, 1)}
    st["task1_rows_by_n_models_and_eligibility"] = {str(n): dict(collections.Counter(r["comparison_eligibility"] for r in t1 if r["n_models"] == str(n))) for n in (4, 3, 2, 1)}
    t1two = st["task1_rows_by_n_models_and_eligibility"]["2"]
    check("V2-ERR-01", t1two == {"DIRECTLY_COMPARABLE_CANDIDATE": 2, "CONDITIONALLY_COMPARABLE": 7, "PENDING_INVESTIGATION": 4, "NOT_COMPARABLE": 1},
          "Task 1 REPORT.md erratum: two-model rows in preliminary_correspondence.csv are %s (REPORT.md stated 2 direct / 7 conditional / 2 pending / 3 not comparable)" % t1two)
    st["rows_by_eligibility"] = dict(collections.Counter(o["comparison_eligibility"] for o in rows))
    st["rows_by_relationship"] = dict(collections.Counter(o["anatomical_relationship"] for o in rows))
    st["rows_by_evidence_strength"] = dict(collections.Counter(o["evidence_strength"] for o in rows))
    st["rows_changed_in_v2"] = [o["corr_id"] for o in rows if o["changed_in_v2"] == "Y"]
    st["selected_multi_model_comparison_targets"] = len(prim)
    st["selected_targets_by_eligibility"] = {e: sum(1 for o in prim if o["comparison_eligibility"] == e) for e in ELIG[:4]}
    st["selected_targets_by_comparison_set"] = dict(collections.Counter(o["comparison_set"] for o in prim))
    st["selected_targets_by_n_models_present"] = {str(n): sum(1 for o in prim if o["n_models"] == n) for n in (4, 3, 2)}
    st["selected_targets_by_n_comparable_models"] = {str(n): sum(1 for o in prim if o["n_comparable_models"] == n) for n in (4, 3, 2, 0)}
    st["primary_four_model_core"] = sorted(core_v2)
    st["single_model_descriptive_targets"] = {m: sum(1 for o in rows if o["target_status"] == "SINGLE_MODEL_TARGET" and o["models_present"] == m) for m in MODELS}
    st["subdivision_rows"] = sum(1 for o in rows if o["target_status"] == "SUBDIVISION")
    st["relation_only_rows"] = [o["corr_id"] for o in rows if o["target_status"] == "RELATION_ONLY"]
    st["native_label_disposition_v2"] = {m: dict(collections.Counter(d["disposition_v2"] for d in disp if d["model"] == m)) for m in MODELS}
    st["unique_native_labels"] = {m: sum(1 for d in disp if d["model"] == m and d["disposition_v2"] == "UNIQUE_NO_COUNTERPART") for m in MODELS}
    st["nonredundancy_exceptions"] = NONRED_EXCEPTIONS
    # pairwise counts on selected primary comparison targets only
    prim_ids = {o["corr_id"] for o in prim}
    pair = {}
    for a, b in itertools.combinations(MODELS, 2):
        ps = [p for p in pw if p["corr_id"] in prim_ids and {p["model_a"], p["model_b"]} == {a, b}]
        pair["%s-%s" % (a, b)] = {e: sum(1 for p in ps if p["pair_eligibility"] == e) for e in ELIG[:4]}
    st["pairwise_on_selected_targets"] = pair
    st["pairwise_all_rows_by_eligibility"] = dict(collections.Counter(p["pair_eligibility"] for p in pw))
    # UpSet: comparable-model set of each selected target with eligibility direct/conditional
    ups = collections.Counter(o["comparable_models"] for o in prim if o["comparison_eligibility"] in good and o["n_comparable_models"] >= 2)
    st["upset_comparable_model_sets_selected_targets"] = dict(sorted(ups.items(), key=lambda kv: -kv[1]))
    st["task2_findings"] = list(fnd)
    check("V2-CNT-02", sum(st["selected_targets_by_eligibility"].values()) == len(prim), "selected comparison targets partition by eligibility")
    check("V2-CNT-03", sum(st["rows_by_target_status"].values()) == len(rows), "rows partition by target status")
    check("V2-CNT-04", sum(sum(v.values()) for v in st["native_label_disposition_v2"].values()) == len(inv), "disposition covers all inventory rows")

    # ---- comparison target view ------------------------------------------------------------------
    ctv = []
    for o in rows:
        ctv.append({"corr_id": o["corr_id"], "target_code": o["target_code"], "canonical_target": o["canonical_target"], "laterality": o["laterality"],
                    "target_family": o["target_family"], "target_status": o["target_status"],
                    "counted_in_selected_comparison_targets": "Y" if o["corr_id"] in prim_ids else "N",
                    "comparison_set": o["comparison_set"], "n_models": o["n_models"], "models_present": o["models_present"],
                    "comparable_models": o["comparable_models"], "comparison_eligibility": o["comparison_eligibility"],
                    "anatomical_relationship": o["anatomical_relationship"], "evidence_strength": o["evidence_strength"],
                    "primary_four_model_core": o["primary_four_model_core"]})

    # ---- harmonization rules (machine-readable recipes) --------------------------------------
    hr = []
    for o in rows:
        if o["target_status"] not in ("PRIMARY_TARGET", "SUBDIVISION") or o["n_models"] < 2:
            continue
        for m in MODELS:
            if not o[m + "_native_keys"]:
                continue
            hr.append({"corr_id": o["corr_id"], "target_code": o["target_code"], "canonical_target": o["canonical_target"], "model": m,
                       "operation": "UNION" if "+" in o[m + "_native_keys"] else "IDENTITY", "native_labels": o[m + "_native_labels"],
                       "native_keys": o[m + "_native_keys"], "model_comparable_for_target": "Y" if m in o["comparable_models"].split(";") else "N",
                       "comparison_eligibility": o["comparison_eligibility"], "conditions": o["eligibility_conditions"]})

    order = ["corr_id", "target_code", "base_corr_id", "canonical_target", "laterality", "target_family", "target_status", "comparison_set",
             "primary_four_model_core", "n_models", "models_present", "comparable_models", "n_comparable_models"] + \
            [m + s for m in MODELS for s in ("_native_labels", "_form", "_native_keys")] + \
            ["anatomical_relationship", "comparison_eligibility", "evidence_strength", "summary_category", "eligibility_conditions",
             "known_scope_differences", "evidence_basis_task1", "finding_ids", "question_ids", "notes",
             "task1_correspondence_type", "task1_comparison_eligibility", "changed_in_v2", "change_note"]
    wr(os.path.join(OUT, "correspondence_v2.csv"), rows, order)
    wr(os.path.join(OUT, "pairwise_v2.csv"), pw)
    wr(os.path.join(OUT, "comparison_targets_v2.csv"), ctv)
    wr(os.path.join(OUT, "native_label_disposition_v2.csv"), disp)
    wr(os.path.join(OUT, "harmonization_rules_v2.csv"), hr)
    with open(os.path.join(OUT, "statistics_v2.json"), "w", encoding="utf-8") as fh:
        json.dump(st, fh, indent=2)
    wr(os.path.join(VAL, "build_checks_v2.csv"), CHECKS)
    nf = sum(c["result"] == "FAIL" for c in CHECKS)
    print("build checks: %d PASS, %d FAIL" % (len(CHECKS) - nf, nf))
    for c in CHECKS:
        if c["result"] == "FAIL":
            print("FAIL", c)
    return nf


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
