"""Concise Word meeting summary (for IDC collaborators), generated from the refined v2 data.

All numbers are read from refined/statistics_v2.json, refined/*.csv and curation/task2_findings.csv.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ooxml import Document

T2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AC = os.path.dirname(T2)
OUTP = os.path.join(T2, "deliverables", "IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_2026-12-15.docx")


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


S = json.load(open(os.path.join(T2, "refined", "statistics_v2.json"), encoding="utf-8"))
CORR = rd(os.path.join(T2, "refined", "correspondence_v2.csv"))
FND = {r["finding_id"]: r for r in rd(os.path.join(T2, "curation", "task2_findings.csv"))}
QV2 = rd(os.path.join(T2, "curation", "question_status_v2.csv"))
QS = {r["question_id"]: r for r in rd(os.path.join(AC, "questions", "unresolved_questions_and_evidence_gaps.csv"))}
MV = rd(os.path.join(AC, "sources", "model_version_task_table.csv"))
SV = [r for r in rd(os.path.join(T2, "investigation", "amos_vibe_case_survey.csv")) if r.get("laa_ml", "") != ""]
LAA_EMPTY = sum(float(r["laa_ml"]) == 0 for r in SV)


def structures(rows):
    """Collapse L/R rows into 'name (L/R)'."""
    out, seen = [], {}
    for r in rows:
        b = r["base_corr_id"]
        name = r["canonical_target"].replace(" (left)", "").replace(" (right)", "")
        if b in seen:
            continue
        sides = [x["laterality"] for x in rows if x["base_corr_id"] == b]
        seen[b] = 1
        out.append("%s%s" % (name, " (L/R)" if set(sides) >= {"L", "R"} else ""))
    return out


def main():
    d = Document("IDC MRI anatomical label correspondence - meeting summary")
    d.p("Anatomical label correspondence across four MRI segmentation models", "Title")
    d.p("IDC MRI segmentation pilot - Action Item 4 (meeting 2026-12-15). Preliminary; prepared 2026-12-14 (v2.1: scientific wording corrections; results and eligibility decisions unchanged). Machine-readable tables and the Excel workbook are the authoritative versions of every count below.", "Subtitle")

    d.h1("1. Objective")
    d.p("Establish which native output labels of TotalSegmentator MRI, MRSegmentator, VIBESegmentator and IMPACT-Seg can be compared anatomically on IDC MRI, "
        "under which explicit transformations, and where scope differences or open questions remain - so that a model-agreement analysis compares like with like. "
        "Correspondences are provisional comparison candidates, not validated equivalences; SNOMED coding is not finalised.")

    d.h1("2. Models, versions and verified output-label counts")
    full = {"TS": "TotalSegmentator MRI", "MRS": "MRSegmentator", "VIBE": "VIBESegmentator", "IMPACT": "IMPACT-Seg"}
    rows = []
    for m in ("TS", "MRS", "VIBE", "IMPACT"):
        x = next(v for v in MV if v["model"].startswith(full[m]))
        lab = "%d" % S["native_output_labels"][m]
        if S["residual_tissue_classes"][m]:
            lab += " (%d named + %d residual tissue)" % (S["named_anatomical_structures"][m], S["residual_tissue_classes"][m])
        rows.append([full[m], x["software_version"].split(" + ")[0][:60], x["checkpoint_or_weights"].split(";")[0].replace("_", "_\u200b")[:110], x["task_or_configuration"].split(";")[0][:70], lab])
    d.table(["Model", "Software", "Checkpoint", "Configuration", "MRI output labels"], rows, [1.1, 1.0, 2.2, 1.4, 1.2])
    d.p("Not counted: defined-but-not-MRI-output classes (VIBE %d: 'rib (ct only)' and 'ignore'; IMPACT %d suppressed by ignore_classes). "
        "TotalSegmentator stays on the pinned 2.18.0 total_mr (tasks 850/851) by researcher decision." % (S["defined_but_not_mri_output_classes"]["VIBE"], S["defined_but_not_mri_output_classes"]["IMPACT"]))

    d.h1("3. Coverage and overlap")
    d.p("Distinct quantities, reported separately and never mixed:")
    for t in ["**%d MRI output labels** across the four models, including %d residual tissue classes (VIBE); **%d named anatomical output labels**." % (S["total_mri_output_labels"], S["total_residual_tissue_classes"], S["total_named_anatomical_output_labels"]),
              "**%d correspondence rows** (one per side; they mix native, union, subdivision, relation and single-model rows, so they are not a count of structures)." % S["correspondence_rows"],
              "**%d selected multi-model comparison targets**: primary targets present in at least two models, each native label contributing to at most one, with one intentional overlap (VIBE vertebra_body serves both the vertebral-body and the whole-vertebra target). This is a curated analysis set; the targets are not statistically independent." % S["selected_multi_model_comparison_targets"],
              "Within them, **%d provisional direct four-model candidates** and **%d conditional four-model targets**." % (len(S["primary_four_model_core"]), S["selected_targets_by_comparison_set"]["FOUR_MODEL_CONDITIONAL"]),
              "**Unique native labels**: VIBE %d named, IMPACT %d; TS and MRS none." % (S["unique_native_labels"]["VIBE"], S["unique_native_labels"]["IMPACT"])]:
        d.bullet(t)
    d.image(os.path.join(T2, "figures", "F1_native_output_coverage.png"), 6.4, "Figure 1. Native output labels per model and their cross-model disposition in the refined (v2) mapping.")
    cs = S["selected_targets_by_comparison_set"]
    d.p("Of the %d selected targets, %d are provisional direct four-model candidates, %d are conditional four-model targets, %d are the iliac three-model subset, %d are other three-model targets, %d are two-model targets and %d remain pending (carotid)."
        % (S["selected_multi_model_comparison_targets"], cs.get("FOUR_MODEL_PRIMARY_CORE", 0), cs.get("FOUR_MODEL_CONDITIONAL", 0), cs.get("3_MODEL_SUBSET", 0), cs.get("3_MODEL_TARGET", 0), cs.get("2_MODEL_TARGET", 0), cs.get("NOT_YET_COMPARABLE", 0)))
    d.image(os.path.join(T2, "figures", "F2_comparison_eligibility_selected_targets.png"), 6.4, "Figure 2. Comparison eligibility of the selected multi-model comparison targets by number of models with a label.")
    d.image(os.path.join(T2, "figures", "F3_model_pair_overlap_selected_targets.png"), 6.6, "Figure 3. Model-pair overlap (direct + conditional) and UpSet of comparable-model sets, both on the selected comparison targets.")

    d.h1("4. Primary four-model comparison candidates")
    core = [r for r in CORR if r["primary_four_model_core"] == "Y"]
    d.p("**%d rows (%d structures, provisional):** %s. Unchanged from Task 1; their correspondence is name-level or documentation-level, not yet output-verified." % (len(core), len(structures(core)), "; ".join(structures(core))))
    cond4 = [r for r in CORR if r["comparison_set"] == "FOUR_MODEL_CONDITIONAL"]
    d.p("**Four-model conditional targets (%d rows):** %s. Each needs the condition or union recipe listed in the workbook." % (len(cond4), "; ".join(structures(cond4))))

    d.h1("5. Pairwise and subset opportunities")
    sub = [r for r in CORR if r["comparison_set"] in ("3_MODEL_SUBSET", "3_MODEL_TARGET", "2_MODEL_TARGET")]
    rows = []
    for r in sub:
        if r["laterality"] == "R" and any(x["base_corr_id"] == r["base_corr_id"] and x["laterality"] == "L" for x in sub):
            continue
        rows.append([r["canonical_target"].replace(" (left)", " (L/R)"), r["comparable_models"].replace(";", ", "), r["comparison_eligibility"].replace("_", " ").lower(), r["anatomical_relationship"].replace("_", " ").lower()])
    d.table(["Target", "Comparable models", "Eligibility", "Relationship"], rows, [2.2, 1.6, 1.6, 1.5])
    pw = S["pairwise_on_selected_targets"]
    best = sorted(pw.items(), key=lambda kv: -(kv[1]["DIRECTLY_COMPARABLE_CANDIDATE"] + kv[1]["CONDITIONALLY_COMPARABLE"]))
    d.p("Largest pairwise overlap (direct + conditional, selected targets): " + "; ".join("%s %d" % (k, v["DIRECTLY_COMPARABLE_CANDIDATE"] + v["CONDITIONALLY_COMPARABLE"]) for k, v in best) + ".")

    d.h1("6. Harmonization rules (summary)")
    for t in ["Key labels by model + checkpoint/task + native ID; never by numeric ID or name alone.",
              "Build unions only from the explicit recipes (heart, lungs, bowel, whole vertebrae, spinal-canal contents); record the recipe ID with each derived mask.",
              "One row per side; never compare a native label with a union containing it in the same analysis (use the selected-target view).",
              "Exclude relation-only rows (body-only vs whole vertebra; TS vs VIBE spinal_cord; brain vs brainstem) and pending pairs from metrics.",
              "Define the evaluation domain from valid input-image coverage and predefined eligibility criteria, independently of predicted foreground; never restrict it to the overlap of predicted mask extents to accommodate missing or truncated predictions. Flag truncated structures; an empty prediction is not evidence of absence.",
              "No silent resampling; exact reorientation only, any interpolation nearest-neighbour and logged.",
              "Report liver and heart boundary differences as net total-volume differences and model-exclusive volumes separately, alongside overlap metrics. Surface-distance metrics complement overlap metrics but do not eliminate the effects of anatomical scope differences.",
              "Treat TS spinal_cord as canal-like output (spinal-canal contents; precise definition unverified) and IMPACT common_iliac_* as having observed common + external iliac extent (exact branch inclusion unverified); keep native names in provenance.",
              "99IDCMRAC:<corr_id> identifiers are proposed harmonization codes (private scheme) for future DICOM SEG implementation, not finalized semantic definitions or validated DICOM coding."]:
        d.bullet(t)

    d.h1("7. Scope mismatches - focused investigation on existing outputs")
    d.p("No new inference or downloads. Cases: C01 (IDC TCGA-G3-A7M7, all four models), four TotalSegmentator-MRI v3 test-split cases from the WS3 study (s0996, s1091, s1119, s1153; TS, MRS, IMPACT plus the dataset's reference masks) and two AMOS22 MRI cases (amos_0549, amos_0575; TS, MRS, VIBE). "
        "All predictions shared the image grid after exact reorientation; nothing was resampled. Three sheared WS3 cases were excluded. Measurements describe output behaviour, not accuracy; interpretations of annotation definitions are provisional because definition and segmentation error cannot be separated. Volumes distinguish net total-volume differences (B minus A in ml) from model-exclusive volume (voxels in mask B but not in mask A).")
    sheets = {"T2F01": "E1_liver_scope_C01.png", "T2F02": "E2_iliac_extent_s1119.png", "T2F03": "E3_vertebrae_body_vs_whole.png", "T2F04": "E4_spinal_cord_vs_canal.png", "T2F05": "E5_heart_laa_amos_0549.png"}
    for i, (fid, png) in enumerate(sheets.items(), start=1):
        f = FND[fid]
        d.h2("%d. %s" % (i, f["topic"]))
        d.p("**Observed:** " + f["observed_behaviour"])
        d.p("**Documented:** " + f["documented_definition"])
        d.p("**Interpretation:** " + f["interpretation"].replace("[S] ", "") + " **Implication:** " + f["implication"])
        d.image(os.path.join(T2, "evidence_sheets", png), 6.6, "Evidence sheet E%d (%s). Limitations: %s" % (i, png, f["limitations"]))

    d.h1("8. Uncertainties and implications")
    rows = []
    for q in QV2:
        if q["status_v2"] in ("OPEN",) and QS[q["question_id"]]["priority"].startswith(("HIGH", "MEDIUM")) or q["status_v2"] == "PARTIALLY_RESOLVED":
            rows.append([q["question_id"], QS[q["question_id"]]["question"][:150], q["status_v2"].replace("_", " ").lower(), (q["status_note"] or QS[q["question_id"]]["why_it_matters"])[:200]])
    d.table(["ID", "Question", "Status", "Note / implication"], rows, [0.4, 2.8, 1.0, 2.7])

    d.h1("9. Recommendations")
    for t in ["Adopt the %d-row four-model core and the four-model conditional targets as the preliminary comparison set; report statistics on the selected comparison-target view (not statistically independent targets)." % len(core),
              "Compare iliac vessels for TS, MRS and IMPACT only; obtain one VIBE case with full pelvic coverage before adding VIBE.",
              "Treat TS spinal_cord as canal-like output (qualified as spinal-canal contents) and never pair it with VIBE spinal_cord; compare canal contents via the explicit union recipe.",
              "Keep VIBE heart = heart + atrial_appendage_left as an anatomically motivated conditional union (not established equivalence to other whole-heart masks); report the VIBE wider heart boundary and the TS smaller liver as net and model-exclusive volumes.",
              "Use whole-vertebra-like (VIBE body + posterior elements vs IMPACT 24-level union; definitions and level-wise correctness unverified) and vertebral-body (TS, MRS, VIBE) targets separately; level-wise comparison is IMPACT-only for now.",
              "Before any accuracy claim, use an independent reference (e.g. AMOS expert-refined labels) and report agreement, not accuracy, among these lineage-sharing models.",
              "Next step: expand the targeted measurements to the remaining open MEDIUM questions (hip, aorta wall, rectum/sigmoid, duodenum boundary) on existing outputs."]:
        d.bullet(t)

    d.h1("10. Limitations")
    for t in ["Shared label lineage across all four models (TS-MRI drafts came partly from MRSegmentator; MRSegmentator and VIBESegmentator were bootstrapped from TotalSegmentator CT; IMPACT-Seg kept TS-MRI labels); the WS3 cases are TS-MRI v3 dataset cases whose reference masks share that lineage. Agreement is therefore not independent evidence of accuracy.",
              "Small, convenience sample (7 cases, 3 sources); WS3 cases from one protocol family; VIBE and IMPACT co-occur only in C01 (liver-centred field of view).",
              "Mask measurements characterise output behaviour, which mixes label definition with segmentation error; no expert review was performed in Task 2.",
              "Empty predictions (e.g. VIBE LAA in %d/%d AMOS cases) are not evidence of anatomical absence; truncated structures were flagged, not interpreted." % (LAA_EMPTY, len(SV)),
              "Native-name-to-extent mismatches (IMPACT common iliac) remain undocumented by the model authors.",
              "99IDCMRAC codes are proposed harmonization identifiers only; SNOMED mapping and DICOM SEG coding are not finalized or validated."]:
        d.bullet(t)
    d.p("**Files:** workbook anatomical_correspondence/task2/deliverables/IDC_MRI_anatomical_correspondence_v2.1_2026-12-14.xlsx; refined tables anatomical_correspondence/task2/refined/; evidence sheets anatomical_correspondence/task2/evidence_sheets/; scripts anatomical_correspondence/task2/scripts/.")
    d.save(OUTP)
    print("docx:", OUTP)


if __name__ == "__main__":
    main()
