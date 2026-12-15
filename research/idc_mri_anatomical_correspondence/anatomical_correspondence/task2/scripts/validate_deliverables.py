"""Validate Task 2 deliverables against the machine-readable mapping data (stdlib + LibreOffice headless).

1. Workbook data sheets == source CSVs (row counts, IDs and every cell of key columns).
2. Workbook structure: autofilter, frozen header, conditional formatting on eligibility columns.
3. Overview formulas: a copy with cached values stripped is recalculated by LibreOffice; results
   must equal statistics_v2.json (and the cached values written by the builder).
4. Figures: their counts are recomputed independently from the refined CSVs.
5. Word summary: key numbers present in the document text equal statistics_v2.json.
6. Numeric ranges quoted in curation/task2_findings.csv and refinement_v2.csv are recomputed from the
   measurement CSVs.
7. Task 1 baseline files are not modified by Task 2 (current SHA-256 identity recorded; mtimes precede Task 2).
"""
import csv, json, os, re, sys, zipfile, subprocess, tempfile, shutil, hashlib, collections, glob
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
T2 = os.path.dirname(HERE)
AC = os.path.dirname(T2)
INV = os.path.join(T2, "investigation")
XLSX = os.path.join(T2, "deliverables", "IDC_MRI_anatomical_correspondence_v2.1_public.xlsx")  # public edition
DOCX = os.path.join(T2, "deliverables", "IDC_MRI_anatomical_correspondence_meeting_summary_v2.1_2026-12-15.docx")
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
R = []


def check(cid, ok, detail):
    R.append({"check_id": cid, "result": "PASS" if ok else "FAIL", "detail": detail})


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    names = [s.get("name") for s in wb.find("m:sheets", NS)]
    sheets = {}
    for i, n in enumerate(names, start=1):
        root = ET.fromstring(z.read("xl/worksheets/sheet%d.xml" % i))
        grid = {}
        for row in root.find("m:sheetData", NS):
            r = int(row.get("r")) - 1
            for c in row:
                t = c.get("t"); v = None
                if t == "inlineStr":
                    v = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                else:
                    ve = c.find("m:v", NS)
                    v = ve.text if ve is not None else ""
                grid[(r, col_index(c.get("r")))] = v
        af = root.find("m:autoFilter", NS)
        pane = root.find("m:sheetViews/m:sheetView/m:pane", NS)
        cfs = [cf.get("sqref") for cf in root.findall("m:conditionalFormatting", NS)]
        sheets[n] = {"grid": grid, "autofilter": af.get("ref") if af is not None else None,
                     "frozen": pane is not None and pane.get("state") == "frozen", "cf": cfs}
    return names, sheets


def sheet_rows(sh):
    g = sh["grid"]
    maxr = max(r for r, c in g); maxc = max(c for r, c in g)
    header = [g.get((0, c), "") for c in range(maxc + 1)]
    rows = [[g.get((r, c), "") for c in range(maxc + 1)] for r in range(1, maxr + 1)]
    return header, rows


def compare_sheet(sheets, name, src, keymap, idkey):
    """keymap: header text -> source csv key."""
    header, rows = sheet_rows(sheets[name])
    check("XL-%s-01" % name[:12].replace(" ", ""), len(rows) == len(src), "%s: %d data rows vs %d source rows" % (name, len(rows), len(src)))
    mism = 0; n = 0
    hidx = {h: i for i, h in enumerate(header)}
    srcby = collections.OrderedDict((s[idkey] if idkey else str(i), s) for i, s in enumerate(src))
    idcol = [h for h, k in keymap.items() if k == idkey][0] if idkey else None
    for i, row in enumerate(rows):
        s = srcby[row[hidx[idcol]]] if idkey else src[i]
        for h, k in keymap.items():
            n += 1
            a, b = str(row[hidx[h]]), str(s[k])
            if a != b and not (a.replace(".0", "") == b):
                mism += 1
    check("XL-%s-02" % name[:12].replace(" ", ""), mism == 0, "%s: %d/%d compared cells equal to source" % (name, n - mism, n))
    sh = sheets[name]
    check("XL-%s-03" % name[:12].replace(" ", ""), bool(sh["autofilter"]) and sh["frozen"], "%s: autofilter %s, frozen header %s" % (name, sh["autofilter"], sh["frozen"]))


def lo_recalc_overview(xlsx, expect):
    tmp = tempfile.mkdtemp(prefix="ac_val_")
    try:
        stripped = os.path.join(tmp, "stripped.xlsx")
        zin = zipfile.ZipFile(xlsx)
        with zipfile.ZipFile(stripped, "w", zipfile.ZIP_DEFLATED) as z:
            for it in zin.infolist():
                data = zin.read(it.filename)
                if it.filename == "xl/worksheets/sheet1.xml":
                    data = re.sub(rb"(<f>[^<]*</f>)<v>[^<]*</v>", rb"\1", data)
                z.writestr(it, data)
        n_stripped = len(re.findall(rb"<f>", zipfile.ZipFile(stripped).read("xl/worksheets/sheet1.xml")))
        subprocess.run([SOFFICE, "--headless", "--convert-to", "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,false,false,false,1", "--outdir", tmp, stripped],
                       check=True, capture_output=True, timeout=300)
        out = [p for p in glob.glob(os.path.join(tmp, "*.csv"))][0]
        with open(out, encoding="utf-8-sig") as fh:
            grid = list(csv.reader(fh))
        bad = []
        for cell, v in expect.items():
            ref = cell.split("!")[1]
            r = int(re.search(r"\d+", ref).group(0)) - 1; c = col_index(ref)
            got = grid[r][c] if r < len(grid) and c < len(grid[r]) else ""
            if str(got).strip() != str(v):
                bad.append("%s expected %s got %r" % (cell, v, got))
        return n_stripped, bad
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def rng_text(vals, fmt="%.0f"):
    return (fmt % min(vals)) + "-" + (fmt % max(vals))


def main():
    S = json.load(open(os.path.join(T2, "refined", "statistics_v2.json"), encoding="utf-8"))
    corr = rd(os.path.join(T2, "refined", "correspondence_v2.csv"))
    pw = rd(os.path.join(T2, "refined", "pairwise_v2.csv"))
    ct = rd(os.path.join(T2, "refined", "comparison_targets_v2.csv"))
    disp = rd(os.path.join(T2, "refined", "native_label_disposition_v2.csv"))
    inv = rd(os.path.join(AC, "inventories", "unified_native_label_inventory.csv"))
    names, sheets = read_xlsx(XLSX)
    want = ["Overview", "Anatomical Correspondence", "Comparison Targets", "Pairwise Relationships", "Native Label Inventory", "Harmonization Rules",
            "Union Recipes", "Unique Labels", "Open Questions", "Evidence and Sources", "Validation"]
    check("XL-00", names == want, "sheet order: %s" % names)
    compare_sheet(sheets, "Anatomical Correspondence", corr, {"Corr. ID": "corr_id", "Proposed harmonization code (not final)": "target_code", "Canonical target": "canonical_target",
        "TotalSegmentator 2.18.0 native label(s)": "TS_native_labels", "MRSegmentator 2.0.0 native label(s)": "MRS_native_labels",
        "VIBESegmentator native label(s)": "VIBE_native_labels", "IMPACT-Seg native label(s)": "IMPACT_native_labels",
        "Anatomical relationship": "anatomical_relationship", "Comparison eligibility": "comparison_eligibility", "Evidence strength": "evidence_strength",
        "Target status (selected-target view)": "target_status", "Primary 4-model core": "primary_four_model_core", "N models": "n_models",
        "TS native keys": "TS_native_keys", "MRS native keys": "MRS_native_keys", "VIBE native keys": "VIBE_native_keys", "IMPACT native keys": "IMPACT_native_keys"}, "corr_id")
    compare_sheet(sheets, "Comparison Targets", ct, {"Corr. ID": "corr_id", "Counted in selected comparison targets": "counted_in_selected_comparison_targets",
        "Comparison eligibility": "comparison_eligibility", "Comparable models": "comparable_models", "Comparison set": "comparison_set"}, "corr_id")
    compare_sheet(sheets, "Pairwise Relationships", pw, {"Corr. ID": "corr_id", "Model A": "model_a", "Model B": "model_b", "Pair relationship": "pair_relationship", "Pair eligibility": "pair_eligibility"}, None)
    dmap = {d["native_key"]: d for d in disp}
    inv2 = [dict(r, disposition_v2=dmap[r["native_key"]]["disposition_v2"]) for r in inv]
    compare_sheet(sheets, "Native Label Inventory", inv2, {"Native key": "native_key", "Model": "model", "Native name": "native_name", "Label status": "label_status",
        "Cross-model disposition (v2)": "disposition_v2"}, "native_key")
    for n in ("Anatomical Correspondence", "Comparison Targets", "Pairwise Relationships"):
        check("XL-CF-%s" % n[:8].replace(" ", ""), len(sheets[n]["cf"]) >= 4, "%s: %d conditional-format ranges" % (n, len(sheets[n]["cf"])))

    # ---- formulas
    expect = json.load(open(os.path.join(T2, "validation", "workbook_expected_formula_values.json"), encoding="utf-8"))
    g = sheets["Overview"]["grid"]
    cached_bad = [c for c, v in expect.items() if str(g.get((int(re.search(r"\d+", c.split("!")[1]).group(0)) - 1, col_index(c.split("!")[1])), "")) != str(v)]
    check("XL-F-01", not cached_bad, "cached formula values equal statistics_v2.json (%d cells; mismatches %s)" % (len(expect), cached_bad or "none"))
    n_stripped, bad = lo_recalc_overview(XLSX, expect)
    check("XL-F-02", not bad and n_stripped == len(expect), "LibreOffice recalculation of %d stripped Overview formulas equals expected values (mismatches: %s)" % (n_stripped, bad or "none"))

    # ---- figures: independent recomputation
    f1 = {m: collections.Counter(d["disposition_v2"] for d in disp if d["model"] == m) for m in ("TS", "MRS", "VIBE", "IMPACT")}
    check("FIG-01", all(dict(f1[m]) == S["native_label_disposition_v2"][m] for m in f1), "F1 counts recomputed from native_label_disposition_v2.csv")
    tot1 = {m: sum(v for k, v in f1[m].items() if k != "EXCLUDED_NOT_AN_MRI_OUTPUT_LABEL") for m in f1}
    check("FIG-02", tot1 == S["native_output_labels"], "F1 bar totals equal output-label counts %s" % tot1)
    prim = [r for r in ct if r["counted_in_selected_comparison_targets"] == "Y"]
    f2 = collections.Counter((r["n_models"], r["comparison_eligibility"]) for r in prim)
    check("FIG-03", sum(f2.values()) == S["selected_multi_model_comparison_targets"] and all(sum(v for (n, e), v in f2.items() if e == k) == S["selected_targets_by_eligibility"][k] for k in S["selected_targets_by_eligibility"]),
          "F2 counts recomputed from comparison_targets_v2.csv: %s" % dict(f2))
    pid = {r["corr_id"] for r in prim}
    ok3 = True
    for k, v in S["pairwise_on_selected_targets"].items():
        a, b = k.split("-")
        c = collections.Counter(p["pair_eligibility"] for p in pw if p["corr_id"] in pid and {p["model_a"], p["model_b"]} == {a, b})
        ok3 &= all(c.get(e, 0) == n for e, n in v.items())
    ups = collections.Counter(r["comparable_models"] for r in prim if r["comparison_eligibility"] in ("DIRECTLY_COMPARABLE_CANDIDATE", "CONDITIONALLY_COMPARABLE") and len(r["comparable_models"].split(";")) >= 2)
    check("FIG-04", ok3 and dict(ups) == S["upset_comparable_model_sets_selected_targets"], "F3 pair matrix and UpSet sets recomputed from pairwise_v2.csv / comparison_targets_v2.csv")
    for f in ("F1_native_output_coverage.png", "F2_comparison_eligibility_selected_targets.png", "F3_model_pair_overlap_selected_targets.png"):
        p = os.path.join(T2, "figures", f)
        check("FIG-FILE-" + f[:2], os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(os.path.join(T2, "refined", "statistics_v2.json")), "%s exists and is newer than statistics_v2.json" % f)

    # ---- docx text
    doc = zipfile.ZipFile(DOCX).read("word/document.xml").decode("utf-8")
    text = re.sub(r"<[^>]+>", "", doc)
    needles = ["%d correspondence rows" % S["correspondence_rows"], "%d selected multi-model comparison targets" % S["selected_multi_model_comparison_targets"],
               "%d MRI output labels" % S["total_mri_output_labels"], "%d named anatomical output labels" % S["total_named_anatomical_output_labels"],
               "%d provisional direct four-model candidates" % len(S["primary_four_model_core"]), "%d conditional four-model targets" % S["selected_targets_by_comparison_set"]["FOUR_MODEL_CONDITIONAL"],
               "not statistically independent", "proposed harmonization codes", "not finalized semantic definitions or validated DICOM coding",
               "do not eliminate the effects of anatomical scope differences", "valid input-image coverage",
               "%d rows (" % len(S["primary_four_model_core"]), "VIBE %d named, IMPACT %d" % (S["unique_native_labels"]["VIBE"], S["unique_native_labels"]["IMPACT"]),
               "71 (67 named + 4 residual tissue)", "Four-model conditional targets (%d rows)" % S["selected_targets_by_comparison_set"]["FOUR_MODEL_CONDITIONAL"]]
    miss = [n for n in needles if n not in text]
    check("DOC-01", not miss, "Word summary contains the statistics_v2 numbers (missing: %s)" % (miss or "none"))
    nimg = len([n for n in zipfile.ZipFile(DOCX).namelist() if n.startswith("word/media/")])
    check("DOC-02", nimg == 8, "Word summary embeds %d images (3 figures + 5 evidence sheets)" % nimg)

    # ---- numeric ranges quoted in curation text
    fnd = open(os.path.join(T2, "curation", "task2_findings.csv"), encoding="utf-8").read()
    refn = open(os.path.join(T2, "curation", "refinement_v2.csv"), encoding="utf-8").read()
    allt = fnd + refn
    dec = rd(os.path.join(INV, "liver_heart_discrepancy_decomposition.csv"))
    lv = [r for r in dec if r["structure"] == "liver" and r["narrower_A"] == "TS" and r["wider_B"] in ("MRS", "VIBE", "IMPACT")]
    claims = {
        "liver net difference ml": (rng_text([float(r["B_ml"]) - float(r["A_ml"]) for r in lv]) + " ml", "101-294 ml"),
        "liver net difference %": (rng_text([100 * (float(r["B_ml"]) / float(r["A_ml"]) - 1) for r in lv]) + "%", "6-22%"),
        "liver model-exclusive ml": (rng_text([float(r["B_only_ml"]) for r in lv]) + " ml", "111-299 ml"),
        "liver TS-exclusive ml": (rng_text([float(r["A_ml"]) - float(r["B_ml"]) + float(r["B_only_ml"]) for r in lv]) + " ml", "1-36 ml"),
        "liver within 3mm %": (rng_text([100 * float(r["B_only_within_3mm_of_A_frac"]) for r in lv]) + "%", "37-83%"),
        "liver beyond 10mm max": ("<=%.0f%%" % (100 * max(float(r["B_only_beyond_10mm_frac"]) for r in lv)), "<=22%"),
    }
    il = [r for r in rd(os.path.join(INV, "iliac_extent.csv")) if r["case"].startswith("s") and r["model"] == "IMPACT"]
    ix = rd(os.path.join(INV, "iliac_inferior_to_impact_end.csv"))
    claims["IMPACT iliac SI extent"] = (rng_text([float(r["si_extent_mm"]) for r in il]) + " mm", "147-189 mm")
    claims["IMPACT end below femoral head"] = (rng_text([-float(r["inferior_end_minus_femoral_head_top_mm"]) for r in il]) + " mm", "30-69 mm")
    claims["max fraction below IMPACT end"] = ("%.1f%%" % (100 * max(float(r["fraction_inferior_to_impact_end"]) for r in ix)), "1.3%")
    vt = rd(os.path.join(INV, "vertebra_posterior_fraction.csv"))
    fr = lambda m, l: [float(r["fraction_posterior_to_canal_centroid"]) for r in vt if r["model"] == m and r["label"] == l]
    claims["IMPACT posterior fraction"] = (rng_text(fr("IMPACT", "vertebrae"), "%.2f"), "0.25-0.34")
    claims["VIBE body+post fraction"] = (rng_text(fr("VIBE", "vertebrae"), "%.2f"), "0.30-0.34")
    claims["VIBE posterior elements"] = (rng_text(fr("VIBE", "vertebra_posterior_elements"), "%.2f"), "0.86-0.88")
    claims["TS/MRS/REF/VIBE body = 0"] = ("0" if max(fr("TS", "vertebrae") + fr("MRS", "vertebrae") + fr("REF", "vertebrae") + fr("VIBE", "vertebra_body")) == 0 else "nonzero", "0")
    co = rd(os.path.join(INV, "cord_canal_extent_area.csv"))
    ar = lambda m, l: [float(r["median_axial_area_mm2_common_range"]) for r in co if r["model"] == m and r["label"] == l]
    claims["TS cord area"] = (rng_text(ar("TS", "spinal_cord")) + " mm2", "139-210 mm2")
    claims["REF cord area"] = (rng_text(ar("REF", "spinal_cord")), "125-171")
    claims["VIBE cord area"] = (rng_text(ar("VIBE", "spinal_cord")), "51-55")
    claims["VIBE channel area"] = (rng_text(ar("VIBE", "spinal_channel")), "221-289")
    claims["IMPACT canal area"] = (rng_text(ar("IMPACT", "spinal_canal")), "210-275")
    claims["TS cord below sacrum top"] = (rng_text([-float(r["inferior_end_minus_sacrum_top_mm"]) for r in co if r["model"] == "TS" and r["inferior_end_minus_sacrum_top_mm"]]) + " mm", "1-21 mm")
    cc = rd(os.path.join(INV, "cord_canal_containment.csv"))
    cf = lambda a, b: [100 * float(r["fraction_of_a_inside_b"]) for r in cc if r["mask_a"] == a and r["mask_b"] == b]
    claims["VIBE cord inside TS"] = (rng_text(cf("VIBE:spinal_cord", "TS:spinal_cord")), "99-100")
    claims["TS inside VIBE union"] = (rng_text(cf("TS:spinal_cord", "VIBE:cord_plus_channel")), "89-96")
    claims["TS inside IMPACT canal"] = (rng_text(cf("TS:spinal_cord", "IMPACT:spinal_canal")), "93-97")
    claims["TS covers IMPACT canal"] = (rng_text(cf("IMPACT:spinal_canal", "TS:spinal_cord")) + "%", "64-78%")
    h = rd(os.path.join(INV, "heart_laa.csv"))
    hv = lambda meas: [float(r["value"]) for r in h if r["measure"] == meas]
    hd = [r for r in dec if r["structure"] == "heart" and r["wider_B"] == "VIBE"]
    claims["LAA ml"] = (rng_text(hv("VIBE atrial_appendage_left ml"), "%.1f") + " ml", "4.4-4.7 ml")
    claims["LAA shell"] = (rng_text([100 * x for x in hv("fraction of LAA boundary shell labelled VIBE heart")]) + "%", "58-62%")
    claims["LAA in TS/MRS heart"] = (rng_text([100 * x for x in hv("fraction of VIBE LAA inside TS heart") + hv("fraction of VIBE LAA inside MRS heart")], "%.1f") + "%", "0.0-2.4%")
    claims["VIBE heart exclusive"] = (rng_text([float(r["B_only_ml"]) for r in hd]) + " ml", "62-183 ml")
    claims["VIBE heart net"] = (rng_text([float(r["B_ml"]) - float(r["A_ml"]) for r in hd]) + " ml", "61-176 ml")
    claims["TS heart exclusive vs VIBE"] = (rng_text([float(r["A_ml"]) - float(r["B_ml"]) + float(r["B_only_ml"]) for r in hd]) + " ml", "1-7 ml")
    claims["VIBE heart within 3mm"] = (rng_text([100 * float(r["B_only_within_3mm_of_A_frac"]) for r in hd]) + "%", "48-59%")
    sv = [r for r in rd(os.path.join(INV, "amos_vibe_case_survey.csv")) if r.get("laa_ml", "") != ""]
    claims["LAA non-empty count"] = ("%d/%d" % (sum(float(r["laa_ml"]) > 0 for r in sv), len(sv)), "27/60")
    for k, (computed, quoted) in claims.items():
        q2 = quoted.replace("0.0-2.4%", "0-2.4%")
        check("NUM-" + re.sub(r"\W+", "_", k)[:28], computed == quoted and q2 in allt, "%s: computed %s; quoted %s; present in curation text: %s" % (k, computed, quoted, q2 in allt))

    # ---- evidence sheets and Task 1 baseline
    for f in ("E1_liver_scope_C01.png", "E2_iliac_extent_s1119.png", "E3_vertebrae_body_vs_whole.png", "E4_spinal_cord_vs_canal.png", "E5_heart_laa_amos_0549.png"):
        check("EV-" + f[:2], os.path.exists(os.path.join(T2, "evidence_sheets", f)), "evidence sheet %s present" % f)
    t2_start = min(os.path.getmtime(p) for p in glob.glob(os.path.join(T2, "investigation", "*.csv")))
    base = []
    for sub in ("correspondence", "inventories", "curation", "findings", "questions", "sources", "validation", "scripts"):
        for p in glob.glob(os.path.join(AC, sub, "*")):
            if os.path.isfile(p):
                base.append({"path": os.path.relpath(p, AC).replace("\\", "/"), "sha256_current_identity": hashlib.sha256(open(p, "rb").read()).hexdigest(),
                             "modified_before_task2": os.path.getmtime(p) < t2_start})
    for p in (os.path.join(AC, "REPORT.md"), os.path.join(AC, "README.md")):
        base.append({"path": os.path.relpath(p, AC), "sha256_current_identity": hashlib.sha256(open(p, "rb").read()).hexdigest(), "modified_before_task2": os.path.getmtime(p) < t2_start})
    changed = [b["path"] for b in base if not b["modified_before_task2"]]
    check("T1-01", not changed, "Task 1 baseline files untouched by Task 2 (%d files; modified after Task 2 start: %s)" % (len(base), changed or "none"))
    with open(os.path.join(T2, "validation", "task1_baseline_current_identity.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(base[0])); w.writeheader(); w.writerows(base)

    with open(os.path.join(T2, "validation", "deliverable_checks_v2.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["check_id", "result", "detail"]); w.writeheader(); w.writerows(R)
    build = rd(os.path.join(T2, "validation", "build_checks_v2.csv"))
    summ = {"build_checks": {"pass": sum(c["result"] == "PASS" for c in build), "fail": sum(c["result"] == "FAIL" for c in build)},
            "deliverable_checks": {"pass": sum(c["result"] == "PASS" for c in R), "fail": sum(c["result"] == "FAIL" for c in R)},
            "failed": [c for c in build + R if c["result"] == "FAIL"],
            "key_statistics": {k: S[k] for k in ("native_output_labels", "named_anatomical_structures", "residual_tissue_classes", "correspondence_rows",
                                                  "selected_multi_model_comparison_targets", "selected_targets_by_comparison_set", "rows_changed_in_v2", "unique_native_labels")}}
    json.dump(summ, open(os.path.join(T2, "validation", "validation_summary_v2.json"), "w", encoding="utf-8"), indent=2)
    print("deliverable checks: %d PASS, %d FAIL" % (summ["deliverable_checks"]["pass"], summ["deliverable_checks"]["fail"]))
    for c in R:
        if c["result"] == "FAIL":
            print("FAIL", c["check_id"], c["detail"])
    return summ["deliverable_checks"]["fail"]


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
