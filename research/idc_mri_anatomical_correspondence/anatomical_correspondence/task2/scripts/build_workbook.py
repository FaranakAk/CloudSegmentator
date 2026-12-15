"""Build the meeting Excel workbook from refined/*.csv, statistics_v2.json and curation tables (stdlib).

Overview counts are live COUNTIF/COUNTIFS formulas over the data sheets, with cached values taken
from statistics_v2.json; validate_deliverables.py checks formula results against the data.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ooxml import Workbook, Formula, col_letter, XS_HEADER, XS_WRAP, XS_TITLE, XS_NOTE, XS_BOLD, XS_INT, XS_BOLDWRAP, XS_SECTION, \
    DXF_DIRECT, DXF_COND, DXF_PENDING, DXF_NOTCOMP, DXF_CORE, DXF_FAIL

T2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AC = os.path.dirname(T2)
OUTP = os.path.join(T2, "deliverables", "IDC_MRI_anatomical_correspondence_v2.1_public.xlsx")  # public edition: no SNOMED CT code mappings
MODELS = ["TS", "MRS", "VIBE", "IMPACT"]


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


S = json.load(open(os.path.join(T2, "refined", "statistics_v2.json"), encoding="utf-8"))
CORR = rd(os.path.join(T2, "refined", "correspondence_v2.csv"))
PW = rd(os.path.join(T2, "refined", "pairwise_v2.csv"))
CT = rd(os.path.join(T2, "refined", "comparison_targets_v2.csv"))
DISP = {r["native_key"]: r for r in rd(os.path.join(T2, "refined", "native_label_disposition_v2.csv"))}
HR = rd(os.path.join(T2, "refined", "harmonization_rules_v2.csv"))
RULES = rd(os.path.join(T2, "curation", "harmonization_rules_v2.csv"))
QS = rd(os.path.join(AC, "questions", "unresolved_questions_and_evidence_gaps.csv"))
QV2 = {r["question_id"]: r for r in rd(os.path.join(T2, "curation", "question_status_v2.csv"))}
FND = rd(os.path.join(T2, "curation", "task2_findings.csv"))
RF = rd(os.path.join(AC, "findings", "reusable_anatomical_findings.csv"))
MV = rd(os.path.join(AC, "sources", "model_version_task_table.csv"))
SF = rd(os.path.join(AC, "sources", "source_files.csv"))
INV = rd(os.path.join(AC, "inventories", "unified_native_label_inventory.csv"))
CHK = rd(os.path.join(T2, "validation", "build_checks_v2.csv"))

ELIG_DXF = [("DIRECTLY_COMPARABLE_CANDIDATE", DXF_DIRECT), ("CONDITIONALLY_COMPARABLE", DXF_COND),
            ("PENDING_INVESTIGATION", DXF_PENDING), ("NOT_COMPARABLE", DXF_NOTCOMP)]
EXPECT = {}   # cell -> expected value, for validation


def data_sheet(wb, name, cols, rows, freeze_cols=1, height=None, int_cols=(), cond=None):
    """cols: list of (key, header, width, wrap)."""
    sh = wb.add(name)
    for j, (k, h, w, wrap) in enumerate(cols):
        sh.set(0, j, h, XS_HEADER); sh.widths[j] = w
    sh.heights[0] = 30
    for i, r in enumerate(rows, start=1):
        for j, (k, h, w, wrap) in enumerate(cols):
            v = r.get(k, "")
            if k in int_cols and str(v).lstrip("-").isdigit():
                sh.set(i, j, int(v), XS_INT)
            else:
                sh.set(i, j, v, XS_WRAP if wrap else XS_WRAP)
        if height:
            sh.heights[i] = height
    last = col_letter(len(cols) - 1)
    sh.autofilter = "A1:%s%d" % (last, len(rows) + 1)
    sh.freeze = (1, freeze_cols)
    for key, value, dxf in (cond or []):
        j = [c[0] for c in cols].index(key)
        sh.cond.append(("%s2:%s%d" % (col_letter(j), col_letter(j), len(rows) + 1), value, dxf))
    sh.colmap = {c[0]: col_letter(j) for j, c in enumerate(cols)}
    sh.nrows = len(rows)
    return sh


def elig_cond(key):
    return [(key, v, d) for v, d in ELIG_DXF]


def main():
    wb = Workbook("IDC MRI anatomical label correspondence v2.1 - public edition (preliminary)")
    ov = wb.add("Overview"); ov.selected = True

    # ---------------- Anatomical Correspondence
    ccols = [("corr_id", "Corr. ID", 9, False), ("target_code", "Proposed harmonization code (not final)", 19, False),
             ("canonical_target", "Canonical target", 26, True), ("laterality", "Side", 5, False),
             ("TS_native_labels", "TotalSegmentator 2.18.0 native label(s)", 24, True), ("MRS_native_labels", "MRSegmentator 2.0.0 native label(s)", 22, True),
             ("VIBE_native_labels", "VIBESegmentator native label(s)", 26, True), ("IMPACT_native_labels", "IMPACT-Seg native label(s)", 30, True),
             ("models_present", "Models with a label (coverage)", 15, True), ("n_models", "N models", 7, False),
             ("comparable_models", "Comparable models", 15, True), ("anatomical_relationship", "Anatomical relationship", 18, True),
             ("comparison_eligibility", "Comparison eligibility", 20, True), ("evidence_strength", "Evidence strength", 17, True),
             ("target_status", "Target status (selected-target view)", 16, True), ("comparison_set", "Comparison set", 18, True),
             ("primary_four_model_core", "Primary 4-model core", 9, False), ("known_scope_differences", "Known scope differences", 60, True),
             ("eligibility_conditions", "Eligibility conditions", 50, True), ("finding_ids", "Evidence IDs", 16, True), ("question_ids", "Open questions", 11, True),
             ("changed_in_v2", "Changed in v2", 8, False), ("change_note", "v2 change note", 40, True),
             ("task1_correspondence_type", "Task 1 relationship", 16, True), ("task1_comparison_eligibility", "Task 1 eligibility", 18, True),
             ("target_family", "Target family", 14, True), ("notes", "Notes (Task 1)", 40, True), ("evidence_basis_task1", "Evidence basis (Task 1)", 30, True)] + \
            [(m + "_native_keys", m + " native keys", 26, True) for m in MODELS]
    cs = data_sheet(wb, "Anatomical Correspondence", ccols, CORR, freeze_cols=3, height=48, int_cols=("n_models",),
                    cond=elig_cond("comparison_eligibility") + [("primary_four_model_core", "Y", DXF_CORE), ("changed_in_v2", "Y", DXF_PENDING)])

    # ---------------- Comparison Targets (all rows, selected targets flagged; counted rows first)
    order = sorted(CT, key=lambda r: (r["counted_in_selected_comparison_targets"] != "Y", r["corr_id"]))
    tcols = [("corr_id", "Corr. ID", 9, False), ("target_code", "Proposed harmonization code (not final)", 19, False), ("canonical_target", "Canonical target", 30, True),
             ("laterality", "Side", 5, False), ("counted_in_selected_comparison_targets", "Counted in selected comparison targets", 12, False),
             ("target_status", "Target status", 18, True), ("target_family", "Target family", 16, True), ("comparison_set", "Comparison set", 22, True),
             ("primary_four_model_core", "Primary 4-model core", 9, False), ("n_models", "N models with label", 9, False), ("models_present", "Models with a label", 18, True),
             ("comparable_models", "Comparable models", 18, True), ("comparison_eligibility", "Comparison eligibility", 22, True),
             ("anatomical_relationship", "Anatomical relationship", 20, True), ("evidence_strength", "Evidence strength", 18, True)]
    ts = data_sheet(wb, "Comparison Targets", tcols, order, freeze_cols=3, int_cols=("n_models",),
                    cond=elig_cond("comparison_eligibility") + [("counted_in_selected_comparison_targets", "Y", DXF_CORE), ("primary_four_model_core", "Y", DXF_CORE)])

    # ---------------- Pairwise
    pcols = [("corr_id", "Corr. ID", 9, False), ("canonical_target", "Canonical target", 26, True), ("model_a", "Model A", 8, False), ("model_b", "Model B", 8, False),
             ("model_a_labels", "Model A label(s)", 28, True), ("model_b_labels", "Model B label(s)", 28, True), ("transformation_required", "Transformation", 22, True),
             ("pair_relationship", "Pair relationship", 18, True), ("pair_eligibility", "Pair eligibility", 22, True), ("target_status", "Target status", 16, True),
             ("rationale", "Pair-specific rationale", 50, True), ("changed_in_v2", "Changed in v2", 8, False),
             ("task1_pair_relationship", "Task 1 pair relationship", 16, True), ("task1_pair_eligibility", "Task 1 pair eligibility", 20, True), ("question_ids", "Open questions", 11, True)]
    ps = data_sheet(wb, "Pairwise Relationships", pcols, PW, freeze_cols=4, cond=elig_cond("pair_eligibility") + [("changed_in_v2", "Y", DXF_PENDING)])

    # ---------------- Native inventory
    inv_rows = []
    for r in INV:
        d = DISP[r["native_key"]]
        inv_rows.append(dict(r, disposition_v2=d["disposition_v2"], corr_ids_v2=d["corr_ids"]))
    icols = [("native_key", "Native key", 26, False), ("model", "Model", 8, False), ("native_id", "Native ID", 7, False), ("output_id", "Output ID", 7, False),
             ("native_name", "Native name", 26, True), ("label_status", "Label status", 20, True), ("counted_anatomical", "Counted as MRI output label", 9, False),
             ("laterality", "Laterality", 8, False), ("structure_category", "Category", 14, True), ("body_region", "Body region", 12, True),
             ("disposition_v2", "Cross-model disposition (v2)", 24, True), ("corr_ids_v2", "Correspondence rows", 16, True),
             ("definition_or_scope_info", "Definition / scope information", 50, True), ("definition_evidence_level", "Definition evidence", 14, True),
             ("software_version", "Software version", 24, True), ("checkpoint_task", "Checkpoint / task", 24, True), ("source_primary", "Primary source", 40, True),
             ("snomed_qualification", "Terminology qualification (codes excluded)", 30, True), ("snomed_source", "Provenance of the excluded proposed SNOMED CT mapping", 40, True)]
    ins = data_sheet(wb, "Native Label Inventory", icols, inv_rows, freeze_cols=2, int_cols=("native_id", "output_id"))

    # ---------------- Harmonization rules + union recipes
    rs = data_sheet(wb, "Harmonization Rules", [("rule_id", "Rule", 6, False), ("rule", "Harmonization rule", 80, True), ("applies_to", "Applies to", 30, True),
                                                ("rationale", "Rationale", 50, True)], RULES, freeze_cols=1)
    us = data_sheet(wb, "Union Recipes", [("corr_id", "Corr. ID", 9, False), ("target_code", "Proposed harmonization code (not final)", 19, False), ("canonical_target", "Canonical target", 26, True),
                                          ("model", "Model", 8, False), ("operation", "Operation", 10, False), ("native_labels", "Native label(s)", 40, True),
                                          ("native_keys", "Native keys", 44, True), ("model_comparable_for_target", "Model comparable for target", 10, False),
                                          ("comparison_eligibility", "Target eligibility", 22, True), ("conditions", "Conditions", 50, True)],
                    HR, freeze_cols=1, cond=elig_cond("comparison_eligibility") + [("operation", "UNION", DXF_CORE)])

    # ---------------- Unique labels
    rowsby = {r["corr_id"]: r for r in CORR}
    uq = []
    for r in inv_rows:
        if r["disposition_v2"] in ("UNIQUE_NO_COUNTERPART", "RESIDUAL_TISSUE_CLASS", "RELATION_ONLY", "COUNTERPART_PENDING_OR_NOT_COMPARABLE"):
            cid = r["corr_ids_v2"].split(";")[0]
            uq.append(dict(r, canonical_target=rowsby[cid]["canonical_target"] if cid in rowsby else "", target_status=rowsby[cid]["target_status"] if cid in rowsby else ""))
    uq.sort(key=lambda r: (r["disposition_v2"], r["model"], r["native_name"]))
    ucols = [("model", "Model", 8, False), ("native_key", "Native key", 26, False), ("native_name", "Native name", 28, True), ("label_status", "Label status", 20, True),
             ("disposition_v2", "Disposition (v2)", 26, True), ("corr_ids_v2", "Correspondence rows", 18, True), ("canonical_target", "Canonical target (first row)", 28, True),
             ("target_status", "Target status", 18, True), ("structure_category", "Category", 14, True), ("body_region", "Body region", 12, True)]
    uqs = data_sheet(wb, "Unique Labels", ucols, uq, freeze_cols=3)

    # ---------------- Open questions
    qrows = [dict(q, status_v2=QV2[q["question_id"]]["status_v2"], task2_finding_ids=QV2[q["question_id"]]["task2_finding_ids"],
                  status_note=QV2[q["question_id"]]["status_note"]) for q in QS]
    qcols = [("question_id", "ID", 5, False), ("priority", "Priority", 10, True), ("status_v2", "Status after Task 2", 18, True), ("task2_finding_ids", "Task 2 evidence", 9, True),
             ("status_note", "Status note", 50, True), ("question", "Question", 50, True), ("structures", "Structures", 16, True), ("models", "Models", 12, True),
             ("corr_ids", "Correspondence rows", 14, True), ("why_it_matters", "Why it matters", 40, True), ("current_evidence", "Evidence (Task 1)", 40, True),
             ("proposed_investigation", "Proposed investigation", 40, True), ("needs_new_data_or_inference", "Needs new data / inference", 14, True)]
    qs = data_sheet(wb, "Open Questions", qcols, qrows, freeze_cols=1, height=60,
                    cond=[("status_v2", "OPEN", DXF_PENDING), ("status_v2", "PARTIALLY_RESOLVED", DXF_COND), ("status_v2", "DECIDED", DXF_DIRECT), ("status_v2", "SUPPORTED_BY_OUTPUT", DXF_COND)])

    # ---------------- Evidence and sources
    ev = []
    for f in FND:
        ev.append({"record_type": "TASK2_FINDING", "record_id": f["finding_id"], "topic": f["topic"], "summary": "Observed: " + f["observed_behaviour"],
                   "interpretation_or_status": f["interpretation"] + " Limitations: " + f["limitations"], "documented_definition": f["documented_definition"],
                   "cases_or_scope": f["cases"], "location": "anatomical_correspondence/task2/" + f["measurement_files"].replace("; ", "; anatomical_correspondence/task2/") + "; anatomical_correspondence/task2/" + f["evidence_sheet"]})
    for r in RF:
        ev.append({"record_type": "TASK1_REUSABLE_FINDING", "record_id": r["finding_id"], "topic": r["topic"], "summary": r["finding"],
                   "interpretation_or_status": "%s; %s. %s" % (r["reuse_status"], r["verification_status"], r["implication_for_comparison"]),
                   "documented_definition": r["evidence_axis"], "cases_or_scope": r["models"], "location": r["source_paths"] + " @ " + r["source_locator"]})
    for r in MV:
        ev.append({"record_type": "MODEL_SOURCE", "record_id": r["model"], "topic": r["role_in_idc_evaluation"],
                   "summary": "Version %s; code %s; checkpoint %s; configuration %s" % (r["software_version"], r["code_identity"], r["checkpoint_or_weights"], r["task_or_configuration"]),
                   "interpretation_or_status": "Verified output labels: %s. Excluded: %s" % (r["verified_anatomical_output_labels"], r["excluded_classes"]),
                   "documented_definition": r["output_label_definition_source (authoritative)"], "cases_or_scope": r["applicability_of_prior_terminology_work"], "location": r["environment_record"]})
    for r in SF:
        ev.append({"record_type": "SOURCE_FILE", "record_id": r["source_id"], "topic": "source file (current identity)", "summary": r["path"],
                   "interpretation_or_status": "sha256 (current identity) %s" % r["sha256_current_identity"], "documented_definition": "", "cases_or_scope": "%s bytes" % r["bytes"], "location": r["path"]})
    ecols = [("record_type", "Record type", 18, False), ("record_id", "ID", 10, False), ("topic", "Topic", 26, True), ("summary", "Summary / observation", 60, True),
             ("interpretation_or_status", "Interpretation / status", 50, True), ("documented_definition", "Documented definition / evidence axis", 36, True),
             ("cases_or_scope", "Cases / scope", 26, True), ("location", "File location(s)", 60, True)]
    es = data_sheet(wb, "Evidence and Sources", ecols, ev, freeze_cols=2)

    vs = data_sheet(wb, "Validation", [("check_id", "Check", 12, False), ("result", "Result", 8, False), ("detail", "Detail", 110, True)], CHK, freeze_cols=1,
                    cond=[("result", "FAIL", DXF_FAIL)])

    # ---------------- Overview (formulas)
    q = lambda s: "'%s'" % s.name
    def rng(sh, key):
        c = sh.colmap[key]; return "%s!$%s$2:$%s$%d" % (q(sh), c, c, sh.nrows + 1)
    r = 0
    ov.set(r, 0, "IDC MRI segmentation pilot - anatomical label correspondence across four MRI models (v2.1 public edition, preliminary)", XS_TITLE); r += 1
    ov.set(r, 0, "Prepared 2026-12-14 for the 2026-12-15 meeting (Action Item 4); v2.1 adds scientific wording corrections only (no change to results or eligibility). Preliminary: correspondences are provisional comparison candidates, not validated equivalences. SNOMED mappings are not finalised.", XS_NOTE); r += 2
    ov.set(r, 0, "Models and verified output-label counts", XS_SECTION); r += 1
    hdr = ["Model", "Version / checkpoint", "Task / configuration", "Output labels (formula)", "Named anatomical structures (formula)", "Residual tissue classes (formula)", "Defined, not MRI output"]
    for j, h in enumerate(hdr): ov.set(r, j, h, XS_HEADER)
    ov.heights[r] = 30
    r += 1
    mv = {x["model"]: x for x in MV}
    full = {"TS": "TotalSegmentator MRI", "MRS": "MRSegmentator", "VIBE": "VIBESegmentator", "IMPACT": "IMPACT-Seg"}
    for m in MODELS:
        x = next((v for k, v in mv.items() if k.startswith(full[m])), {})
        ov.set(r, 0, full[m], XS_BOLD)
        ov.set(r, 1, "%s; %s" % (x.get("software_version", ""), x.get("checkpoint_or_weights", "")), XS_WRAP)
        ov.set(r, 2, x.get("task_or_configuration", ""), XS_WRAP)
        f1 = 'COUNTIFS(%s,"%s",%s,"yes")' % (rng(ins, "model"), m, rng(ins, "counted_anatomical"))
        f2 = 'COUNTIFS(%s,"%s",%s,"ANATOMICAL_OUTPUT")' % (rng(ins, "model"), m, rng(ins, "label_status"))
        f3 = 'COUNTIFS(%s,"%s",%s,"RESIDUAL_TISSUE_OUTPUT")' % (rng(ins, "model"), m, rng(ins, "label_status"))
        f4 = 'COUNTIFS(%s,"%s",%s,"no")' % (rng(ins, "model"), m, rng(ins, "counted_anatomical"))
        for j, (f, v) in enumerate(((f1, S["native_output_labels"][m]), (f2, S["named_anatomical_structures"][m]), (f3, S["residual_tissue_classes"][m]), (f4, S["defined_but_not_mri_output_classes"][m])), start=3):
            ov.set(r, j, Formula(f, v), XS_INT); EXPECT["Overview!%s%d" % (col_letter(j), r + 1)] = v
        ov.heights[r] = 45
        r += 1
    r += 1
    ov.set(r, 0, "What is being counted (distinct quantities - do not mix)", XS_SECTION); r += 1
    for j, h in enumerate(["Quantity", "Definition", "Value (live formula)", "Sheet"]): ov.set(r, j, h, XS_HEADER)
    ov.heights[r] = 22
    r += 1
    counted = rng(ts, "counted_in_selected_comparison_targets")
    def cnt(sh, key, val): return 'COUNTIF(%s,"%s")' % (rng(sh, key), val)
    items = [
        ("MRI output labels (all four models)", "Labels the four models actually output on MRI: TS 50 + MRS 40 + VIBE 71 + IMPACT 126; includes the 4 VIBE residual tissue classes.", cnt(ins, "counted_anatomical", "yes"), S["total_mri_output_labels"], ins.name),
        ("  of which named anatomical output labels", "Output labels naming an anatomical structure (excludes the 4 residual tissue classes).", cnt(ins, "label_status", "ANATOMICAL_OUTPUT"), S["total_named_anatomical_output_labels"], ins.name),
        ("  of which residual tissue classes (VIBE)", "subcutaneous_fat, muscle_other, inner_fat, bone_other.", cnt(ins, "label_status", "RESIDUAL_TISSUE_OUTPUT"), S["total_residual_tissue_classes"], ins.name),
        ("Correspondence rows", "Rows of the Anatomical Correspondence sheet: one per side; mixes native, union, subdivision, relation and single-model rows. NOT a count of structures.", "ROWS(%s)" % rng(cs, "corr_id"), S["correspondence_rows"], cs.name),
        ("Selected multi-model comparison targets", "Primary targets present in >=2 models; each native label contributes to at most one, with one intentional overlap (VIBE vertebra_body in both C025 vertebral bodies and C026 whole vertebrae). A curated analysis set used for figures; not statistically independent targets.", "COUNTIF(%s,\"Y\")" % counted, S["selected_multi_model_comparison_targets"], ts.name),
        ("  of which provisional direct four-model candidates", "Four-model directly comparable candidates (provisional core; unchanged from Task 1; not validated equivalences).", cnt(cs, "primary_four_model_core", "Y"), len(S["primary_four_model_core"]), cs.name),
        ("  of which conditional four-model targets", "Four-model targets that need explicit conditions or union recipes (liver, heart, lungs, bowel, ...).", cnt(ts, "comparison_set", "FOUR_MODEL_CONDITIONAL"), S["selected_targets_by_comparison_set"].get("FOUR_MODEL_CONDITIONAL", 0), ts.name),
        ("  of which three-model subset (iliac)", "Labels exist in four models but only TS/MRS/IMPACT are comparable (VIBE extent unverified).", cnt(ts, "comparison_set", "3_MODEL_SUBSET"), S["selected_targets_by_comparison_set"].get("3_MODEL_SUBSET", 0), ts.name),
        ("  of which other three-model targets", "Targets labelled and comparable in exactly three models (e.g. prostate, humerus, spinal-canal contents).", cnt(ts, "comparison_set", "3_MODEL_TARGET"), S["selected_targets_by_comparison_set"].get("3_MODEL_TARGET", 0), ts.name),
        ("  of which two-model targets", "Targets comparable in exactly two models (e.g. thyroid, trachea, whole vertebrae VIBE-IMPACT, discs TS-VIBE).", cnt(ts, "comparison_set", "2_MODEL_TARGET"), S["selected_targets_by_comparison_set"].get("2_MODEL_TARGET", 0), ts.name),
        ("  of which pending investigation", "Multi-model primary targets still pending (carotid).", 'COUNTIFS(%s,"Y",%s,"PENDING_INVESTIGATION")' % (counted, rng(ts, "comparison_eligibility")), S["selected_targets_by_eligibility"]["PENDING_INVESTIGATION"], ts.name),
        ("Subdivision rows", "Finer representations of a primary target (lobes, small bowel/colon, cardiac chambers, LAA); not counted separately.", cnt(cs, "target_status", "SUBDIVISION"), S["subdivision_rows"], cs.name),
        ("Relation-only rows", "Part-whole / non-equivalent relations (body-only vs whole vertebra; TS vs VIBE spinal_cord; brain vs brainstem); never compared.", cnt(cs, "target_status", "RELATION_ONLY"), len(S["relation_only_rows"]), cs.name),
        ("Single-model descriptive rows", "Anatomy labelled by one model only (VIBE %d, IMPACT %d); descriptive only." % (S["single_model_descriptive_targets"]["VIBE"], S["single_model_descriptive_targets"]["IMPACT"]), cnt(cs, "target_status", "SINGLE_MODEL_TARGET"), sum(S["single_model_descriptive_targets"].values()), cs.name),
        ("Residual tissue rows (VIBE)", "subcutaneous_fat, muscle_other, inner_fat, bone_other; descriptive only.", cnt(cs, "target_status", "RESIDUAL_TISSUE"), S["rows_by_target_status"]["RESIDUAL_TISSUE"], cs.name),
        ("Rows changed in v2", "Relationship or eligibility changed by Task 2 output measurements.", cnt(cs, "changed_in_v2", "Y"), len(S["rows_changed_in_v2"]), cs.name),
        ("Pairwise relationship rows", "One per correspondence row and model pair with labels in both models.", "ROWS(%s)" % rng(ps, "corr_id"), len(PW), ps.name),
        ("Unique native labels: VIBE", "Named VIBE labels with no counterpart in any other model (residual classes excluded).", 'COUNTIFS(%s,"VIBE",%s,"UNIQUE_NO_COUNTERPART")' % (rng(ins, "model"), rng(ins, "disposition_v2")), S["unique_native_labels"]["VIBE"], ins.name),
        ("Unique native labels: IMPACT", "IMPACT labels with no counterpart in any other model.", 'COUNTIFS(%s,"IMPACT",%s,"UNIQUE_NO_COUNTERPART")' % (rng(ins, "model"), rng(ins, "disposition_v2")), S["unique_native_labels"]["IMPACT"], ins.name),
    ]
    for name, d, f, v, sheet in items:
        ov.set(r, 0, name, XS_BOLDWRAP); ov.set(r, 1, d, XS_WRAP); ov.set(r, 2, Formula(f, v), XS_INT); ov.set(r, 3, sheet, XS_WRAP)
        EXPECT["Overview!C%d" % (r + 1)] = v
        ov.heights[r] = 42
        r += 1
    r += 1
    ov.set(r, 0, "Vocabularies (three separate axes + target status)", XS_SECTION); r += 1
    for j, h in enumerate(["Axis", "Value", "Meaning"]): ov.set(r, j, h, XS_HEADER)
    r += 1
    vocab = [("Anatomical relationship", "DIRECT", "Same anatomical concept; native labels compared as they are."),
             ("Anatomical relationship", "DIRECT_SCOPE_DIFFERENCE", "Same concept with a known extent/boundary difference (e.g. liver boundary, iliac name vs extent)."),
             ("Anatomical relationship", "UNION_TRANSFORM", "Equivalent only after an explicit union of native labels in at least one model."),
             ("Anatomical relationship", "PARTIAL / NON_EQUIVALENT", "Part-whole or different concepts; not compared."),
             ("Anatomical relationship", "UNRESOLVED", "Relationship not yet established."),
             ("Comparison eligibility", "DIRECTLY_COMPARABLE_CANDIDATE", "Provisional candidate for direct agreement analysis (not a validated equivalence)."),
             ("Comparison eligibility", "CONDITIONALLY_COMPARABLE", "Comparable only under the stated conditions / recipe."),
             ("Comparison eligibility", "PENDING_INVESTIGATION", "Do not score yet."),
             ("Comparison eligibility", "NOT_COMPARABLE", "Never scored."),
             ("Evidence strength", "E0_NAME_LEVEL", "Label names only."),
             ("Evidence strength", "E1_DOCUMENTED", "Model documentation, dataset.json, README or paper."),
             ("Evidence strength", "E2_PRIOR_OBSERVATION", "Prior project visual review (A1.5 / F-xx; mostly one case)."),
             ("Evidence strength", "E3_OUTPUT_MEASURED", "Task 2 targeted mask measurements on existing outputs (4-7 cases). Output behaviour, not accuracy."),
             ("Target status", "PRIMARY_TARGET / SUBDIVISION / RELATION_ONLY / SINGLE_MODEL_TARGET / RESIDUAL_TISSUE", "Role in the selected comparison-target view.")]
    for a, b, c in vocab:
        ov.set(r, 0, a, XS_WRAP); ov.set(r, 1, b, XS_BOLDWRAP); ov.set(r, 2, c, XS_WRAP); r += 1
    r += 1
    ov.set(r, 0, "Shared label lineage: TS-MRI drafts came partly from MRSegmentator; MRSegmentator and VIBESegmentator were bootstrapped from TotalSegmentator CT; IMPACT-Seg kept TS-MRI labels; agreement between models is not independent evidence of accuracy.", XS_NOTE); r += 1
    ov.set(r, 0, "PUBLIC EDITION: the SNOMED CT code/meaning mappings proposed in draft contributions to TotalSegmentator, MRSegmentator and VIBESegmentator are intentionally excluded; anatomical qualifications are kept without codes, and the draft pull requests are cited as provenance.", XS_NOTE); r += 1
    ov.set(r, 0, "Proposed harmonization codes 99IDCMRAC:<corr_id> (private coding scheme) are for future DICOM SEG implementation; they are not finalized semantic definitions or validated DICOM coding.", XS_NOTE); r += 1
    ov.set(r, 0, "Observed output extents (liver boundary, IMPACT iliac and vertebrae, TS spinal_cord) describe model behaviour; they are consistent with, but do not establish, the underlying annotation definitions, and cannot be separated from segmentation error.", XS_NOTE); r += 1
    ov.set(r, 0, "Surface-distance metrics complement overlap metrics but do not remove the effect of anatomical scope differences; scope-different targets remain conditional.", XS_NOTE); r += 1
    ov.set(r, 0, "Generated by anatomical_correspondence/task2/scripts/build_workbook.py from task2/refined/*.csv and statistics_v2.json; do not edit counts by hand.", XS_NOTE)
    ov.widths.update({0: 40, 1: 62, 2: 26, 3: 18, 4: 20, 5: 18, 6: 14})
    os.makedirs(os.path.dirname(OUTP), exist_ok=True)
    wb.save(OUTP)
    with open(os.path.join(T2, "validation", "workbook_expected_formula_values.json"), "w", encoding="utf-8") as fh:
        json.dump(EXPECT, fh, indent=1)
    print("workbook:", OUTP, "sheets:", [s.name for s in wb.sheets], "formula cells:", len(EXPECT))


if __name__ == "__main__":
    main()
