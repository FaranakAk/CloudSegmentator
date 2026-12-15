"""Action Item 4, Task 1: native label inventories and preliminary cross-model correspondence.

Reads only local, version-matched primary sources and the curated tables in ../curation/,
writes all outputs under anatomical_correspondence/, and validates completeness, duplicates,
cross-source consistency and traceability. Standard library only; deterministic.

Run from anywhere:
    .tools/Python31210/python.exe -I anatomical_correspondence/scripts/build_correspondence.py
"""
from __future__ import annotations

import ast
import csv
import hashlib
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

AC = Path(__file__).resolve().parents[1]          # anatomical_correspondence/
ROOT = AC.parent                                   # project root
EXT = ROOT.parent                                  # sibling working copies (A2 contributions)
CUR = AC / "curation"

MODELS = ["TS", "MRS", "VIBE", "IMPACT"]
MODEL_NAME = {"TS": "TotalSegmentator MRI", "MRS": "MRSegmentator", "VIBE": "VIBESegmentator", "IMPACT": "IMPACT-Seg"}

IMP_SNAP = "models/impactseg/hf_21c630b7/hub/models--HCedric--IMPACTSeg/snapshots/21c630b7987c70fac1bd5dd4613f5b3bab56a3d8/fine-3d"
SRC = {
    "TS850": "models/totalsegmentator/c59be95b_v250/nnunet/results/Dataset850_TotalSegMRI_part1_organs_1088subj/nnUNetTrainer_2000epochs_NoMirroring__nnUNetPlans__3d_fullres/dataset.json",
    "TS851": "models/totalsegmentator/c59be95b_v250/nnunet/results/Dataset851_TotalSegMRI_part2_muscles_1088subj/nnUNetTrainer_2000epochs_NoMirroring__nnUNetPlans__3d_fullres/dataset.json",
    "TS_MAP": ".venvs/totalseg218-cu128/Lib/site-packages/totalsegmentator/map_to_binary.py",
    "TS_NNUNET": ".venvs/totalseg218-cu128/Lib/site-packages/totalsegmentator/nnunet.py",
    "TS_README": "terminology/snomed_mapping_audit_v2/external_sources/ts_c59be95b_readme/README.md",
    "TS_SNOMED": "../a2_ts_work/preserved/O2_attempt02_post_commit_b1f3e518/TotalSegmentator/totalsegmentator/resources/totalsegmentator_snomed_mapping.csv",
    "MRS_DS": "models/mrsegmentator/w120_base/base/dataset.json",
    "MRS_VER": "models/mrsegmentator/w120_base/base/version.json",
    "MRS_CODES_ORIG": "cohort_design_v2/01_model_characterization/evidence/raw/mrsegmentator/repo_96585773261ce149e743aff5ccf65ee29522e335/src/dicom_helper/class_codes.py",
    "MRS_CODES_CONTRIB": "../a2_mrs_work/backups/cs_a_c0298e4/MRSegmentator/src/dicom_helper/class_codes.py",
    "MRS_MAPPINGS": "cohort_design_v2/01_model_characterization/evidence/raw/mrsegmentator/repo_96585773261ce149e743aff5ccf65ee29522e335/evaluation/mappings.py",
    "MRS_CONFIG": ".venvs/mrseg200-cu128/Lib/site-packages/mrsegmentator/config.py",
    "VIBE_DS": "models/vibesegmentator/d72826e_id100/nnUNet_results/Dataset100/nnUNetTrainerNoMirroring__nnUNetPlannerResEncL__3d_fullres/dataset.json",
    "VIBE_README": "../a2_vibe_work/backups/vibe4_1a053b8/VIBESegmentator/README.md",
    "VIBE_SNOMED": "../a2_vibe_work/backups/vibe4_1a053b8/VIBESegmentator/resources/vibesegmentator_snomed_mapping.csv",
    "IMP_APP": f"{IMP_SNAP}/app.json",
    "IMP_PRED": f"{IMP_SNAP}/Prediction.yml",
    "IMP_LABELS_JSON_HF": "annotated_idc_pilot/sources/impactseg_hf_model_21c630b/labels.json",
    "IMP_LABELS_JSON_GH": "annotated_idc_pilot/sources/impactseg_github_066e9df/configs/labels.json",
    "IMP_LABELS_PY": "annotated_idc_pilot/sources/impactseg_github_066e9df/impactseg/labels.py",
    "PRIOR_CROSSWALK": "quality_control/C01/harmonization/crosswalk/native_label_registry.csv",
    "PRIOR_I5": "quality_control/C01/impactseg_i5/registry/impactseg_native_label_registry.csv",
    "PRIOR_WS3": "ws3_comparative_evaluation/lib/ws3_crosswalk_v1.csv",
    "PRIOR_A14": "terminology/workstream_a/a1_4_verification/s2_review_01/A14_PER_LABEL_AUDIT_S2rev1.csv",
    "PRIOR_COHORT": "cohort_design_v2/03_integrated_characterization/config/label_comparison.csv",
}


def p(key: str) -> Path:
    return (ROOT / SRC[key]).resolve()


def rel(path: Path) -> str:
    path = path.resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return "../" + path.relative_to(EXT).as_posix()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lines(key: str) -> list[str]:
    return p(key).read_text(encoding="utf-8").splitlines()


def find_line(key: str, pattern: str, start: int = 1, end: int | None = None) -> int | None:
    rx = re.compile(pattern)
    for i, ln in enumerate(lines(key), start=1):
        if i < start or (end and i > end):
            continue
        if rx.search(ln):
            return i
    return None


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


CHECKS: list[dict] = []
DISCREPANCIES: list[dict] = []


def check(cid: str, desc: str, ok: bool, detail: str = "") -> bool:
    CHECKS.append({"check_id": cid, "description": desc, "result": "PASS" if ok else "FAIL", "detail": detail})
    return ok


def discrepancy(did: str, models: str, labels: str, sources: str, description: str, resolution: str, status: str) -> None:
    DISCREPANCIES.append({"discrepancy_id": did, "models": models, "native_labels": labels, "sources_compared": sources,
                          "description": description, "resolution_in_this_inventory": resolution, "status": status})


# ----------------------------------------------------------------- helpers: names, laterality, categories
SIDE_RX = re.compile(r"(^|_)(left|right)(?=_|$)")


def laterality(name: str) -> str:
    m = SIDE_RX.search(name)
    return {"left": "left", "right": "right"}[m.group(2)] if m else "none (unpaired/midline or collective)"


def base_name(name: str) -> str:
    b = SIDE_RX.sub("_", name)
    return re.sub(r"_+", "_", b).strip("_")


CATS = [(re.compile(r["base_regex"]), r) for r in read_csv(CUR / "label_categories.csv")]


def categorize(name: str) -> tuple[str, str, str]:
    b = base_name(name)
    for rx, r in CATS:
        if rx.search(b):
            return r["structure_category"], r["body_region"], r["note"]
    return "", "", ""


# ----------------------------------------------------------------- per-model extraction
def load_json(key: str):
    return json.loads(p(key).read_text(encoding="utf-8"))


def ts_inventory() -> list[dict]:
    d850, d851 = load_json("TS850"), load_json("TS851")
    l850 = {v: k for k, v in d850["labels"].items() if v != 0}
    l851 = {v: k for k, v in d851["labels"].items() if v != 0}
    tree = ast.parse(p("TS_MAP").read_text(encoding="utf-8"))
    total_mr, tm_lines = None, None
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "class_map":
            for k, v in zip(node.value.keys, node.value.values):
                if isinstance(k, ast.Constant) and k.value == "total_mr":
                    total_mr = {kk.value: vv.value for kk, vv in zip(v.keys, v.values)}
                    tm_lines = (v.lineno, v.end_lineno)
    check("TS-01", "class_map['total_mr'] found in installed map_to_binary.py", total_mr is not None, f"lines {tm_lines}")
    names850 = [l850[i] for i in sorted(l850)]
    names851 = [l851[i] for i in sorted(l851)]
    check("TS-02", "Dataset850 has 29 and Dataset851 has 21 foreground labels", (len(names850), len(names851)) == (29, 21),
          f"{len(names850)}/{len(names851)}")
    check("TS-03", "850 and 851 name sets are disjoint", not set(names850) & set(names851))
    combined = [total_mr[i] for i in sorted(total_mr)]
    check("TS-04", "total_mr combined IDs 1-50 equal 850 names then 851 names, in order",
          combined == names850 + names851 and sorted(total_mr) == list(range(1, 51)))
    # README TA2 table (total_mr class map)
    rl = lines("TS_README")
    start = find_line("TS_README", r"Class map for task `total_mr`")
    ta2 = {}
    for i in range(start, min(start + 70, len(rl))):
        cells = [c.strip() for c in rl[i].split("|")]
        if len(cells) >= 5 and cells[1].isdigit():
            ta2[cells[2].replace("\\_", "_")] = (cells[3], i + 1, int(cells[1]))
    check("TS-05", "README total_mr class map lists the same 50 names with the same combined IDs",
          {k: v[2] for k, v in ta2.items()} == {v: k for k, v in total_mr.items()}, f"{len(ta2)} rows from L{start}")
    sn = {r["Structure"]: r for r in read_csv(p("TS_SNOMED"))}
    check("TS-06", "Contributed SNOMED table (commit b1f3e518) has a row for every total_mr label",
          all(n in sn for n in combined), ",".join(n for n in combined if n not in sn))
    quals = {r["native_name"]: r for r in read_csv(CUR / "snomed_qualifications.csv") if r["model"] == "TS"}
    rev850 = {v: k for k, v in l850.items()}
    rev851 = {v: k for k, v in l851.items()}
    rows = []
    for cid in sorted(total_mr):
        name = total_mr[cid]
        task, tid = ("Dataset850", rev850[name]) if name in rev850 else ("Dataset851", rev851[name])
        dskey = "TS850" if task == "Dataset850" else "TS851"
        s = sn.get(name, {})
        cat, reg, cnote = categorize(name)
        ta2_txt, ta2_line, _ = ta2.get(name, ("", "", ""))
        mline = find_line("TS_MAP", rf'^\s*{cid}\s*:\s*"{re.escape(name)}"', tm_lines[0], tm_lines[1])
        rows.append({
            "native_key": f"TS218/{task}/{tid}", "model": "TS", "model_name": MODEL_NAME["TS"],
            "software_version": "TotalSegmentator 2.18.0 (commit c59be95b839252dd993e1e32ff3369168d9f4eab)",
            "checkpoint_task": f"total_mr = {task} (v2.5.0-weights, fold 0, 3d_fullres, 1.5 mm)",
            "native_id": tid, "output_id": cid, "native_name": name,
            "output_representation": f"binary NIfTI segmentations/{name}.nii.gz (default); value {cid} in --ml multilabel map",
            "label_status": "ANATOMICAL_OUTPUT", "counted_anatomical": "yes",
            "laterality": laterality(name), "structure_category": cat, "body_region": reg,
            "definition_or_scope_info": (f"README TA2 name: '{ta2_txt}'" if ta2_txt else "README class map: name only") +
                                        ("; README vertebrae_body: vertebral bodies without arch (part of total_mr for MR)" if name == "vertebrae" else ""),
            "definition_evidence_level": "D2 (README definition)" if name == "vertebrae" else "D1 (name/TA2 only)",
            "source_primary": f"{rel(p(dskey))} :: labels[\"{name}\"]={tid} (L{find_line(dskey, rf'\"{re.escape(name)}\"\s*:')})",
            "source_secondary": f"{rel(p('TS_MAP'))} L{mline} class_map['total_mr'][{cid}]; {rel(p('TS_README'))} L{ta2_line}",
            "snomed_existing": f"{s.get('SegmentedPropertyTypeCodeSequence.CodeValue','')} {s.get('SegmentedPropertyTypeCodeSequence.CodeMeaning','')}"
                               + (f" | modifier {s.get('SegmentedPropertyTypeModifierCodeSequence.CodeMeaning')}" if s.get("SegmentedPropertyTypeModifierCodeSequence.CodeMeaning") else ""),
            "snomed_source": f"{SRC['TS_SNOMED']} (local merge commit b1f3e518; draft PR fedorov/TotalSegmentator#1)",
            "snomed_qualification": quals.get(name, {}).get("qualification", ""),
        })
    return rows


def parse_class_codes(key: str) -> dict[int, tuple[str, str, int]]:
    text = p(key).read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"(\d+):\s*CodedConcept\(\s*value=\"(\d+)\",\s*scheme_designator=\"(\w+)\",\s*meaning=\"([^\"]+)\"", text):
        out[int(m.group(1))] = (m.group(2), m.group(4), text[: m.start()].count("\n") + 1)
    return out


def mrs_inventory() -> list[dict]:
    ds = load_json("MRS_DS")
    lab = {v: k for k, v in ds["labels"].items() if v != 0}
    ver = load_json("MRS_VER")
    check("MRS-01", "MRS dataset.json has 40 contiguous foreground labels and weights version 1.2",
          sorted(lab) == list(range(1, 41)) and ver.get("weights_version") == 1.2, f"version.json={ver}")
    orig, contrib = parse_class_codes("MRS_CODES_ORIG"), parse_class_codes("MRS_CODES_CONTRIB")
    check("MRS-02", "Original (96585773) and contributed (c0298e4e) CLASS_CODES both cover IDs 1-40",
          sorted(orig) == sorted(contrib) == list(range(1, 41)))
    mp = p("MRS_MAPPINGS").read_text(encoding="utf-8")
    ch = ast.literal_eval(re.search(r"channels = (\[.*?\])", mp, re.S).group(1))
    check("MRS-03", "Upstream evaluation/mappings.py `channels` equals dataset.json names in ID order",
          ch == [lab[i] for i in range(1, 41)])
    quals = {r["native_name"]: r for r in read_csv(CUR / "snomed_qualifications.csv") if r["model"] == "MRS"}
    rows = []
    for i in range(1, 41):
        name = lab[i]
        cat, reg, _ = categorize(name)
        o, c = orig[i], contrib[i]
        rows.append({
            "native_key": f"MRSEG200/base-v1.2/{i}", "model": "MRS", "model_name": MODEL_NAME["MRS"],
            "software_version": "mrsegmentator 2.0.0 (commit 96585773261ce149e743aff5ccf65ee29522e335)",
            "checkpoint_task": "weights v1.2 base (Dataset050), 5-fold ensemble, 3d_fullres 1.5 mm",
            "native_id": i, "output_id": i, "native_name": name,
            "output_representation": f"integer value {i} in multilabel NIfTI (*_seg.nii.gz)",
            "label_status": "ANATOMICAL_OUTPUT", "counted_anatomical": "yes",
            "laterality": laterality(name), "structure_category": cat, "body_region": reg,
            "definition_or_scope_info": f"CLASS_CODES meaning '{o[1]}'" + ("; paper: jejunum and ileum" if name == "small_bowel" else "")
                                        + ("; paper: vertebrae combined into one spine class" if name == "spine" else ""),
            "definition_evidence_level": "D2 (paper)" if name in ("small_bowel", "spine", "portal_vein_and_splenic_vein") else "D1 (name only)",
            "source_primary": f"{rel(p('MRS_DS'))} :: labels[\"{name}\"]={i} (L{find_line('MRS_DS', rf'\"{re.escape(name)}\"\s*:')})",
            "source_secondary": f"{rel(p('MRS_CODES_ORIG'))} L{o[2]}; {rel(p('MRS_MAPPINGS'))} channels",
            "snomed_existing": f"{c[0]} {c[1]} (contributed c0298e4e; original {o[0]} {o[1]})",
            "snomed_source": f"{SRC['MRS_CODES_CONTRIB']} L{c[2]} (draft PR FaranakAk/MRSegmentator#1)",
            "snomed_qualification": quals.get(name, {}).get("qualification", "")
                                    + ("; laterality not encoded in code (meaning text only)" if laterality(name) != laterality("x") else ""),
        })
    return rows


def vibe_inventory() -> list[dict]:
    ds = load_json("VIBE_DS")
    lab = {v: k for k, v in ds["labels"].items()}
    check("VIBE-01", "VIBE dataset.json IDs are 0-73 (background 0, ignore 73)", sorted(lab) == list(range(0, 74))
          and lab[0] == "background" and lab[73] == "ignore")
    check("VIBE-02", "regions_class_order lists exactly the dataset.json label names", set(ds["regions_class_order"]) == set(lab.values()))
    readme = {}
    for i, ln in enumerate(lines("VIBE_README"), start=1):
        m = re.match(r"^\|(\d+)\|([^|]+)\|\s*$", ln.strip())
        if m:
            readme[int(m.group(1))] = (m.group(2).strip(), i)
    diffs = {k: (lab.get(k), v[0]) for k, v in readme.items() if lab.get(k) != v[0]}
    check("VIBE-03", "README label table vs dataset.json: only IDs 20 and 66 differ", set(diffs) == {20, 66}, str(diffs))
    sn = {r["label_name"]: r for r in read_csv(p("VIBE_SNOMED"))}
    check("VIBE-04", "Contributed VIBE SNOMED table (1a053b84) has 72 rows keyed by every dataset.json name 1-72",
          len(sn) == 72 and all(lab[i] in sn for i in range(1, 73)))
    residual = {"subcutaneous_fat", "muscle_other", "inner_fat", "bone_other"}
    rows = []
    for i in range(1, 74):
        name = lab[i]
        s = sn.get(name, {})
        if name == "ignore":
            status, counted = "IGNORE_TRAINING_MARKER", "no"
        elif name == "rib (ct only)":
            status, counted = "CT_ONLY_NOT_MRI", "no"
        elif name in residual:
            status, counted = "RESIDUAL_TISSUE_OUTPUT", "yes"
        else:
            status, counted = "ANATOMICAL_OUTPUT", "yes"
        cat, reg, _ = categorize(name)
        rn = readme.get(i, ("", ""))
        rows.append({
            "native_key": f"VIBE/ID100-Dataset100/{i}", "model": "VIBE", "model_name": MODEL_NAME["VIBE"],
            "software_version": "VIBESegmentator d72826eddb5cc4ce3cd84195aeb5fd708941a3ce + TPTBox 1.1.0 (72c00d7e)",
            "checkpoint_task": "model ID 100 (Dataset100, nnUNetTrainerNoMirroring__nnUNetPlannerResEncL__3d_fullres, folds 0-2)",
            "native_id": i, "output_id": i if status != "IGNORE_TRAINING_MARKER" else "", "native_name": name,
            "output_representation": f"integer value {i} in multilabel NIfTI" if status != "IGNORE_TRAINING_MARKER" else "not an output class (nnU-Net ignore label)",
            "label_status": status, "counted_anatomical": counted,
            "laterality": laterality(name), "structure_category": cat, "body_region": reg,
            "definition_or_scope_info": "; ".join(x for x in [
                f"README name '{rn[0]}'" if rn[0] and rn[0] != name else "",
                f"contributed scope note: {s.get('scope_note')}" if s.get("scope_note") else "",
                "paper: intestine = colon + small bowel; duodenum separate" if name == "intestine" else "",
                "paper: vertebrae split into bodies and posterior elements" if name.startswith("vertebra_") else "",
                "paper: includes vessel wall and ascending aorta" if name == "aorta" else ""] if x),
            "definition_evidence_level": "D2 (paper)" if name in ("intestine", "vertebra_body", "vertebra_posterior_elements", "IVD") else
                                         ("D1 (paper)" if name == "aorta" else "D1 (name only)"),
            "source_primary": f"{rel(p('VIBE_DS'))} :: labels[\"{name}\"]={i} (L{find_line('VIBE_DS', rf'\"{re.escape(name)}\"\s*:\s*{i}\b')})",
            "source_secondary": f"{rel(p('VIBE_README'))} L{rn[1]}" if rn[1] else "",
            "snomed_existing": (f"{s.get('SegmentedPropertyTypeCodeSequence.CodeValue','')} {s.get('SegmentedPropertyTypeCodeSequence.CodeMeaning','')}"
                                + (f" | modifier {s.get('SegmentedPropertyTypeModifierCodeSequence.CodeMeaning')}" if s.get("SegmentedPropertyTypeModifierCodeSequence.CodeMeaning") else "")).strip(),
            "snomed_source": f"{SRC['VIBE_SNOMED']} (local commit 1a053b84; draft PR FaranakAk/VIBESegmentator#1)" if s else "",
            "snomed_qualification": "; ".join(x for x in [s.get("coverage_status", ""), s.get("open_questions", "")] if x),
        })
    return rows


def impact_inventory() -> list[dict]:
    app = load_json("IMP_APP")
    term = {int(k): v["name"] for k, v in app["terminology"].items()}
    lj_hf, lj_gh = load_json("IMP_LABELS_JSON_HF"), load_json("IMP_LABELS_JSON_GH")
    fine = {int(k): v for k, v in lj_hf["fine_map"]["labels"].items() if int(k) != 0}
    check("IMP-01", "HF labels.json and GitHub labels.json fine maps are identical",
          lj_hf["fine_map"]["labels"] == lj_gh["fine_map"]["labels"])
    py = p("IMP_LABELS_PY").read_text(encoding="utf-8")
    fine_py = ast.literal_eval(re.search(r"FINE_LABELS: dict\[int, str\] = (\{.*?\n\})", py, re.S).group(1))
    supp_names = ast.literal_eval(re.search(r"NOT_PREDICTED_FINE_LABELS = (\(.*?\))", py, re.S).group(1))
    check("IMP-02", "labels.py FINE_LABELS equals labels.json fine map (131 foreground)",
          {k: v for k, v in fine_py.items() if k} == fine and len(fine) == 131)
    supp = sorted(k for k, v in fine.items() if v in supp_names)
    yml = lines("IMP_PRED")
    i0 = find_line("IMP_PRED", r"ignore_classes:")
    ign = []
    for ln in yml[i0:]:
        m = re.match(r"^\s*-\s*(\d+)\s*$", ln)
        if not m:
            break
        ign.append(int(m.group(1)))
    check("IMP-03", "Suppressed IDs (labels.py) = Prediction.yml ignore_classes = [115,116,127,128,129]",
          supp == sorted(ign) == [115, 116, 127, 128, 129], f"labels.py {supp}; yml L{i0} {ign}")
    check("IMP-04", "app.json terminology = fine map minus suppressed (126 output labels)",
          term == {k: v for k, v in fine.items() if k not in supp} and len(term) == 126)
    rows = []
    for i in sorted(fine):
        name = fine[i]
        out = i in term
        cat, reg, _ = categorize(name)
        al = find_line("IMP_APP", rf'"name"\s*:\s*"{re.escape(name)}"')
        rows.append({
            "native_key": f"IMPACT/fine-3d-21c630b7/{i}", "model": "IMPACT", "model_name": MODEL_NAME["IMPACT"],
            "software_version": "konfai / konfai-apps / impact-seg-konfai 1.9.0; HF HCedric/IMPACTSeg@21c630b7987c70fac1bd5dd4613f5b3bab56a3d8",
            "checkpoint_task": "fine-3d (3D residual-encoder U-Net, 1.5x1.5x2 mm), 5-fold probability-mean ensemble (primary)",
            "native_id": i, "output_id": i if out else "", "native_name": name,
            "output_representation": f"integer value {i} in multilabel MHA (uint8)" if out else "defined in label space; suppressed at inference (never output)",
            "label_status": "ANATOMICAL_OUTPUT" if out else "DEFINED_NOT_OUTPUT", "counted_anatomical": "yes" if out else "no",
            "laterality": laterality(name), "structure_category": cat, "body_region": reg,
            "definition_or_scope_info": "convention impactseg_ct_formalism_v3 following CADS label definitions; no per-label definition published"
                                        + ("; whole heart represented only by chambers + myocardium" if name in ("myocardium",) or name.startswith("heart_") else ""),
            "definition_evidence_level": "D1 (name only; CADS convention)",
            "source_primary": f"{rel(p('IMP_APP'))} :: terminology[\"{i}\"].name (L{al})" if out else
                              f"{rel(p('IMP_LABELS_PY'))} FINE_LABELS[{i}]; NOT_PREDICTED_FINE_LABELS",
            "source_secondary": f"{rel(p('IMP_LABELS_JSON_HF'))} L{find_line('IMP_LABELS_JSON_HF', rf'\"{i}\"\s*:\s*\"{re.escape(name)}\"')}; {rel(p('IMP_LABELS_PY'))}",
            "snomed_existing": "", "snomed_source": "",
            "snomed_qualification": "no prior SNOMED mapping exists for IMPACT-Seg (app.json carries names and colours only)",
        })
    return rows


# ----------------------------------------------------------------- prior inventory reconciliation
def reconcile(inv: dict[str, list[dict]]) -> None:
    byname = {m: {r["native_name"]: r for r in inv[m]} for m in MODELS}
    bykey = {r["native_key"]: r for m in MODELS for r in inv[m]}
    prior = read_csv(p("PRIOR_CROSSWALK"))
    mism = [r["native_key"] for r in prior if not r["native_key"].startswith("BAMF")
            and (r["native_key"] not in bykey or bykey[r["native_key"]]["native_name"] != r["native_name"])]
    n_prior = sum(1 for r in prior if not r["native_key"].startswith("BAMF"))
    check("PRIOR-01", "C01 crosswalk registry (TS/MRS/VIBE, 162 labels): every key resolves with identical name",
          not mism and n_prior == 162, f"{n_prior} rows; mismatches {mism}")
    tsc = {r["native_key"]: r["ts_combined_id"] for r in prior if r["native_key"].startswith("TS218")}
    check("PRIOR-02", "C01 crosswalk TS combined IDs equal output IDs derived here",
          all(str(bykey[k]["output_id"]) == v for k, v in tsc.items()))
    i5 = read_csv(p("PRIOR_I5"))
    bad = [r["native_key"] for r in i5 if r["native_key"] not in bykey or bykey[r["native_key"]]["native_name"] != r["native_name"]
           or (r["active_status"] == "active") != (bykey[r["native_key"]]["label_status"] == "ANATOMICAL_OUTPUT")]
    check("PRIOR-03", "I5 IMPACT registry (131 rows): keys, names and active/suppressed status agree", not bad and len(i5) == 131, str(bad))
    ws3 = read_csv(p("PRIOR_WS3"))
    probs = []
    for r in ws3:
        names = [bykey.get(f"IMPACT/fine-3d-21c630b7/{r['impactseg_id']}", {}).get("native_name"),
                 bykey.get(r["ts_native_key"], {}).get("native_name"),
                 bykey.get(f"MRSEG200/base-v1.2/{r['mrseg_native_id']}", {}).get("native_name"),
                 bykey.get(f"VIBE/ID100-Dataset100/{r['vibe_native_id']}", {}).get("native_name")]
        if None in names or len({base_name(n) for n in names}) != 1 or len({laterality(n) for n in names}) != 1:
            probs.append((r["structure"], names))
    check("PRIOR-04", "WS3 crosswalk (12 structures): all four native IDs resolve to same-side labels of the named structure", not probs, str(probs))
    a14 = read_csv(p("PRIOR_A14"))
    a14_keys = {r["native_key"] for r in a14 if r["scope_set"] == "ORIGINAL_162"}
    check("PRIOR-05", "A1.4 S2rev1 per-label audit (162 labels) keys all resolve", a14_keys <= set(bykey) and len(a14_keys) == 162,
          f"{len(a14_keys)} keys; unresolved {sorted(a14_keys - set(bykey))[:5]}")
    coh = read_csv(p("PRIOR_COHORT"))
    col = {"TS": "TotalSegmentator MRI", "MRS": "MRSegmentator", "VIBE": "VIBESegmentator", "IMPACT": "IMPACT-Seg"}
    missing = []
    for r in coh:
        for m in MODELS:
            for n in [x.strip() for x in r[col[m]].split("+") if x.strip()]:
                if n not in byname[m]:
                    missing.append(f"{m}:{n}")
    check("PRIOR-06", "Cohort-design Step 3 label_comparison names resolve (informational; table is superseded)", not missing, ",".join(missing))


# ----------------------------------------------------------------- correspondence
VOCAB_TYPE = {"DIRECT", "DIRECT_SCOPE_DIFFERENCE", "UNION_TRANSFORM", "PARTIAL", "UNRESOLVED", "NON_EQUIVALENT", "SINGLE_MODEL"}
VOCAB_ELIG = {"DIRECTLY_COMPARABLE_CANDIDATE", "CONDITIONALLY_COMPARABLE", "PENDING_INVESTIGATION", "NOT_COMPARABLE", "NOT_APPLICABLE_SINGLE_MODEL"}


def summary_category(n: int, ctype: str, elig: str) -> str:
    if n == 1:
        return "UNIQUE_TO_ONE_MODEL"
    if ctype in ("PARTIAL", "NON_EQUIVALENT") or elig == "NOT_COMPARABLE":
        return "NON_EQUIVALENT_OR_PART_WHOLE"
    return {"DIRECTLY_COMPARABLE_CANDIDATE": "SHARED_DIRECTLY_COMPARABLE_CANDIDATE",
            "CONDITIONALLY_COMPARABLE": "SHARED_CONDITIONALLY_COMPARABLE",
            "PENDING_INVESTIGATION": "SHARED_UNRESOLVED"}.get(elig, "INVALID_VOCABULARY")


def build_correspondence(inv: dict[str, list[dict]]):
    byname = {m: {r["native_name"]: r for r in inv[m] if r["label_status"] != "IGNORE_TRAINING_MARKER"} for m in MODELS}
    spec = read_csv(CUR / "correspondence_spec.csv")
    findings = {r["finding_id"] for r in read_csv(CUR / "reusable_findings.csv")}
    questions = {r["question_id"] for r in read_csv(CUR / "open_questions.csv")}
    over = {(r["corr_id"], frozenset((r["model_a"], r["model_b"]))): r for r in read_csv(CUR / "pairwise_overrides.csv")}
    check("CORR-01", "correspondence_spec corr_id values are unique", len({r["corr_id"] for r in spec}) == len(spec))
    errors, rows, pairs = [], [], []
    for r in spec:
        if r["correspondence_type"] not in VOCAB_TYPE or r["comparison_eligibility"] not in VOCAB_ELIG:
            errors.append(f"{r['corr_id']}: vocabulary")
        for ref in filter(None, r["finding_ids"].split(";")):
            if ref not in findings:
                errors.append(f"{r['corr_id']}: unknown finding {ref}")
        for ref in filter(None, r["question_ids"].split(";")):
            if ref not in questions:
                errors.append(f"{r['corr_id']}: unknown question {ref}")
        sides = [("L", "left"), ("R", "right")] if r["sides"] == "LR" else [("", "")]
        for tag, side in sides:
            cid = f"{r['corr_id']}_{tag}" if tag else r["corr_id"]
            row = {"corr_id": cid, "base_corr_id": r["corr_id"], "structure": r["structure"] + (f" ({side})" if side else ""),
                   "side": side or ("left" if r["corr_id"].endswith("L") and r["corr_id"].startswith("C021") else
                                    "right" if r["corr_id"].startswith("C021R") else "none")}
            present = {}
            for m in MODELS:
                expr = r[m].replace("{s}", side).strip()
                names = [x.strip() for x in expr.split("+") if x.strip()]
                keys = []
                for n in names:
                    lab = byname[m].get(n)
                    if lab is None:
                        errors.append(f"{cid}: {m} label '{n}' not in inventory")
                        continue
                    if lab["counted_anatomical"] != "yes":
                        errors.append(f"{cid}: {m} label '{n}' is not an MRI anatomical output")
                    if side and laterality(n) not in (side, laterality("x")):
                        errors.append(f"{cid}: {m} label '{n}' has wrong side")
                    keys.append(lab["native_key"])
                row[f"{m}_native_labels"] = " + ".join(names)
                row[f"{m}_native_keys"] = " + ".join(keys)
                row[f"{m}_form"] = "" if not names else ("native label" if len(names) == 1 else f"union of {len(names)} native labels")
                if names:
                    present[m] = names
            n = len(present)
            row["n_models"] = n
            row["models_present"] = ";".join(present)
            row["models_without_counterpart"] = ";".join(m for m in MODELS if m not in present)
            for k in ("correspondence_type", "comparison_eligibility", "eligibility_conditions", "known_scope_differences",
                      "evidence_basis", "finding_ids", "question_ids", "notes"):
                row[k] = r[k]
            if n == 1 and r["correspondence_type"] != "SINGLE_MODEL":
                errors.append(f"{cid}: one model but type {r['correspondence_type']}")
            if n > 1 and r["correspondence_type"] == "SINGLE_MODEL":
                errors.append(f"{cid}: SINGLE_MODEL with {n} models")
            row["summary_category"] = summary_category(n, r["correspondence_type"], r["comparison_eligibility"])
            rows.append(row)
            for a, b in itertools.combinations(list(present), 2):
                ua, ub = len(present[a]) > 1, len(present[b]) > 1
                ptype = r["correspondence_type"]
                if ptype == "UNION_TRANSFORM" and not (ua or ub):
                    ptype = "DIRECT"
                pel = r["comparison_eligibility"]
                o = over.get((r["corr_id"], frozenset((a, b))))
                if o:
                    ptype, pel = o["pair_relationship"], o["pair_eligibility"]
                trans = "; ".join(f"{m}: union of {len(present[m])}" for m in (a, b) if len(present[m]) > 1) or "none (native labels)"
                pairs.append({"corr_id": cid, "structure": row["structure"], "model_a": a, "model_b": b,
                              "model_a_labels": " + ".join(present[a]), "model_b_labels": " + ".join(present[b]),
                              "transformation_required": trans, "pair_relationship": ptype, "pair_eligibility": pel,
                              "pair_specific_rationale": o["pair_specific_rationale"] if o and "pair_specific_rationale" in o else (o["rationale"] if o else "row-level classification"),
                              "question_ids": r["question_ids"]})
    used = {(o[0], frozenset(o[1])) for o in over}
    applied = {(p_["corr_id"].split("_")[0], frozenset((p_["model_a"], p_["model_b"]))) for p_ in pairs}
    unused = [k for k in over if k not in applied]
    check("CORR-02", "every correspondence member resolves to an MRI anatomical output label of the right side; vocabularies and references valid",
          not errors, "; ".join(errors[:20]))
    check("CORR-03", "every pairwise override applies to an existing model pair", not unused, str(unused))
    # coverage: every counted anatomical label appears in >=1 row
    appear = defaultdict(list)
    for row in rows:
        for m in MODELS:
            for k in filter(None, row[f"{m}_native_keys"].split(" + ")):
                appear[k].append(row)
    uncovered = [r["native_key"] for m in MODELS for r in inv[m] if r["counted_anatomical"] == "yes" and r["native_key"] not in appear]
    check("CORR-04", "every MRI anatomical output label of the four models appears in at least one correspondence row", not uncovered, ",".join(uncovered))
    # native disposition
    disp = []
    for m in MODELS:
        for r in inv[m]:
            rs = appear.get(r["native_key"], [])
            eq = [row for row in rs if row["summary_category"] != "NON_EQUIVALENT_OR_PART_WHOLE"]
            native_cp = sorted({mm for row in eq if row[f"{m}_form"] == "native label" for mm in row["models_present"].split(";") if mm != m})
            any_cp = sorted({mm for row in eq for mm in row["models_present"].split(";") if mm != m})
            if r["counted_anatomical"] != "yes":
                cat = "EXCLUDED_FROM_MRI_ANATOMICAL_COUNT"
            elif not any_cp and len(eq) < len(rs):
                cat = "ONLY_PART_WHOLE_OR_NON_EQUIVALENT_RELATION"
            elif not any_cp:
                cat = "UNIQUE_NO_COUNTERPART"
            elif native_cp:
                cat = "HAS_COUNTERPART_AT_NATIVE_GRANULARITY"
            else:
                cat = "COUNTERPART_ONLY_VIA_UNION"
            disp.append({"native_key": r["native_key"], "model": m, "native_name": r["native_name"], "label_status": r["label_status"],
                         "corr_ids": ";".join(x["corr_id"] for x in rs),
                         "summary_categories": ";".join(sorted({x["summary_category"] for x in rs})),
                         "counterpart_models_native_granularity": ";".join(native_cp),
                         "counterpart_models_any": ";".join(any_cp), "disposition": cat})
    return rows, pairs, disp


# ----------------------------------------------------------------- main
def main() -> int:
    for k in SRC:
        check(f"SRC-{k}", f"source file exists: {SRC[k]}", p(k).exists())
    inv = {"TS": ts_inventory(), "MRS": mrs_inventory(), "VIBE": vibe_inventory(), "IMPACT": impact_inventory()}
    for m in MODELS:
        names = Counter(r["native_name"] for r in inv[m])
        ids = Counter(str(r["native_id"]) + "|" + r["checkpoint_task"] for r in inv[m])
        keys = Counter(r["native_key"] for r in inv[m])
        check(f"DUP-{m}", f"{m}: no duplicate native names, IDs or keys",
              max(names.values()) == max(ids.values()) == max(keys.values()) == 1,
              str([n for n, c in names.items() if c > 1]))
        check(f"TRACE-{m}", f"{m}: every label has a primary source with a resolved line number",
              all(re.search(r"\(L\d+\)|FINE_LABELS", r["source_primary"]) for r in inv[m]))
    counts = {m: {"labels_in_source": len(inv[m]),
                  "anatomical_output_labels_counted": sum(r["counted_anatomical"] == "yes" for r in inv[m]),
                  "of_which_residual_tissue_classes": sum(r["label_status"] == "RESIDUAL_TISSUE_OUTPUT" for r in inv[m]),
                  "excluded": dict(Counter(r["label_status"] for r in inv[m] if r["counted_anatomical"] != "yes"))} for m in MODELS}
    expected = {"TS": 50, "MRS": 40, "VIBE": 71, "IMPACT": 126}
    check("COUNT-01", "verified anatomical output counts TS 50 / MRS 40 / VIBE 71 / IMPACT 126",
          {m: counts[m]["anatomical_output_labels_counted"] for m in MODELS} == expected, json.dumps(counts))
    reconcile(inv)

    # known discrepancies (documented, not silently resolved)
    discrepancy("DS01", "VIBE", "ID 20", "dataset.json vs README", "dataset.json/TPTBox name 'rib (ct only)'; README 'unused'",
                "excluded from MRI anatomical count (CT only); name kept from dataset.json", "resolved (D05; documented)")
    discrepancy("DS02", "VIBE", "ID 66", "dataset.json vs README", "dataset.json 'muscle_other'; README 'muscle'",
                "dataset.json name used (output definition)", "resolved (naming only)")
    discrepancy("DS03", "VIBE", "ID 73", "dataset.json", "'ignore' is a training label, never predicted", "excluded; documented", "resolved")
    discrepancy("DS04", "IMPACT", "IDs 115,116,127,128,129", "labels.py/labels.json vs app.json/Prediction.yml",
                "131 defined classes, 126 output; 5 suppressed", "126 counted; 5 listed as DEFINED_NOT_OUTPUT", "resolved (documented by authors)")
    discrepancy("DS05", "IMPACT", "all", "HF pinned 21c630b7 vs HEAD aa935610", "only app.json output key differs", "pinned used", "resolved")
    discrepancy("DS06", "TS", "all total_mr", "task IDs (850/851) vs combined output IDs (1-50)", "IDs differ for all 851 labels",
                "native_key keeps task ID; output_id holds combined ID", "resolved")
    discrepancy("DS07", "TS", "all total_mr", "pinned 2.18.0 total_mr (850/851) vs TotalSegmentator v3 total_mr (870-873)",
                "v3 retrains total_mr; label set not extracted here", "inventory applies to pinned v2 only", "OPEN (Q17 decision)")
    discrepancy("DS08", "MRS", "all", "mrsegmentator 2.0.0 hard-coded AlgorithmVersion '1.2.3' vs weights 1.2", "native DICOM writer metadata only",
                "weights version from version.json (1.2)", "resolved (A1.1 X7)")
    discrepancy("DS09", "MRS", "spine", "observation (F-03) vs paper (TS CT vertebrae combined)", "definition conflict D10a",
                "not resolved; correspondence conditional", "OPEN (Q04)")
    discrepancy("DS10", "TS", "iliac_artery_*, iliac_vena_*", "README TA2 'common iliac' vs observed course (F-02)",
                "documentation narrower than observed masks", "not resolved; see C018/C019", "OPEN (Q02)")
    discrepancy("DS11", "TS;MRS;VIBE;IMPACT", "vertebrae/spine", "cohort design Step 3 table vs TS README and F-03",
                "Step 3 table implies TS vertebrae comparable to VIBE body+posterior and IMPACT whole vertebrae", "superseded by C025-C027", "resolved here (flagged)")
    discrepancy("DS12", "MRS", "all", "upstream evaluation mappings.py vs total_mr", "author mapping uses TS-MRI dataset v1 IDs (56 classes), not total_mr output IDs",
                "used as name-level author evidence only", "resolved (documented)")

    rows, pairs, disp = build_correspondence(inv)
    # findings path check
    fnd = read_csv(CUR / "reusable_findings.csv")
    badp = [f"{r['finding_id']}:{s}" for r in fnd for s in r["source_paths"].split(";") if s and not s.startswith("http") and not (ROOT / s).exists()]
    check("FIND-01", "every local source path cited in reusable_findings.csv exists", not badp, ",".join(badp))
    qs = read_csv(CUR / "open_questions.csv")
    corr_ids = {r["base_corr_id"] for r in rows}
    badq = [f"{q['question_id']}:{c}" for q in qs for c in q["corr_ids"].split(";") if c and c != "all TS rows" and c not in corr_ids]
    check("QUES-01", "every corr_id cited in open_questions.csv exists", not badq, ",".join(badq))

    # ---------------- write outputs
    inv_fields = ["native_key", "model", "model_name", "software_version", "checkpoint_task", "native_id", "output_id", "native_name",
                  "output_representation", "label_status", "counted_anatomical", "laterality", "structure_category", "body_region",
                  "definition_or_scope_info", "definition_evidence_level", "source_primary", "source_secondary",
                  "snomed_existing", "snomed_source", "snomed_qualification"]
    dmap = {d["native_key"]: d for d in disp}
    for m in MODELS:
        for r in inv[m]:
            r["corr_ids"] = dmap[r["native_key"]]["corr_ids"]
            r["cross_model_disposition"] = dmap[r["native_key"]]["disposition"]
        write_csv(AC / "inventories" / f"{m.lower()}_native_labels.csv", inv[m], inv_fields + ["corr_ids", "cross_model_disposition"])
    unified = [r for m in MODELS for r in inv[m]]
    write_csv(AC / "inventories" / "unified_native_label_inventory.csv", unified, inv_fields + ["corr_ids", "cross_model_disposition"])
    bg = [{"model": m, "class": "background (0)", "status": "present in all output maps; excluded from counts"} for m in MODELS]
    bg += [{"model": r["model"], "class": f"{r['native_name']} ({r['native_id']})", "status": r["label_status"]} for r in unified if r["counted_anatomical"] != "yes"]
    bg += [{"model": "IMPACT", "class": "mask_coarse 11 classes (subcutaneous_tissue ... brain)", "status": "training/coarse-network label map; not output by fine-3d"},
           {"model": "MRS", "class": "body_comp task (--body_comp)", "status": "optional separate output; not in intended configuration"},
           {"model": "TS", "class": "other MR tasks (body_mr, vertebrae_mr, tissue_types_mr, ...)", "status": "optional separate tasks; not in intended configuration"},
           {"model": "TS", "class": "TS-MRI training dataset labels beyond the 50 outputs", "status": "training labels; not outputs"}]
    write_csv(AC / "inventories" / "non_anatomical_and_excluded_classes.csv", bg)

    corr_fields = ["corr_id", "base_corr_id", "structure", "side", "n_models", "models_present", "models_without_counterpart", "summary_category",
                   "correspondence_type", "comparison_eligibility"] + \
                  [f"{m}_{x}" for m in MODELS for x in ("native_labels", "form", "native_keys")] + \
                  ["eligibility_conditions", "known_scope_differences", "evidence_basis", "finding_ids", "question_ids", "notes"]
    write_csv(AC / "correspondence" / "preliminary_correspondence.csv", rows, corr_fields)
    write_csv(AC / "correspondence" / "pairwise_relationships.csv", pairs)
    write_csv(AC / "correspondence" / "native_label_disposition.csv", disp)
    write_csv(AC / "findings" / "reusable_anatomical_findings.csv", fnd)
    write_csv(AC / "questions" / "unresolved_questions_and_evidence_gaps.csv", qs)
    write_csv(AC / "questions" / "source_discrepancies.csv", DISCREPANCIES)

    src_rows = []
    for k, v in SRC.items():
        fp = p(k)
        src_rows.append({"source_id": k, "path": v, "bytes": fp.stat().st_size if fp.exists() else "",
                         "sha256_current_identity": sha256(fp) if fp.exists() else "MISSING"})
    write_csv(AC / "sources" / "source_files.csv", src_rows)

    # summary statistics
    base_rows = defaultdict(list)
    for r in rows:
        base_rows[r["base_corr_id"]].append(r)
    summ = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verified_counts": counts,
        "correspondence_rows_expanded": len(rows), "correspondence_rows_base": len(base_rows),
        "rows_by_n_models": dict(sorted(Counter(r["n_models"] for r in rows).items())),
        "rows_by_summary_category": dict(Counter(r["summary_category"] for r in rows)),
        "rows_by_type": dict(Counter(r["correspondence_type"] for r in rows)),
        "pairs_by_eligibility": dict(Counter(p_["pair_eligibility"] for p_ in pairs)),
        "pairs_by_model_pair_and_eligibility": {f"{a}-{b}": dict(Counter(p_["pair_eligibility"] for p_ in pairs if {p_['model_a'], p_['model_b']} == {a, b}))
                                                for a, b in itertools.combinations(MODELS, 2)},
        "native_disposition": {m: dict(Counter(d["disposition"] for d in disp if d["model"] == m)) for m in MODELS},
        "all_four_directly_comparable_rows": [r["corr_id"] for r in rows if r["n_models"] == 4 and r["summary_category"] == "SHARED_DIRECTLY_COMPARABLE_CANDIDATE"],
        "checks_total": len(CHECKS), "checks_failed": sum(c["result"] == "FAIL" for c in CHECKS),
    }
    (AC / "validation").mkdir(exist_ok=True)
    write_csv(AC / "validation" / "validation_checks.csv", CHECKS)
    (AC / "validation" / "summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    print(json.dumps({k: summ[k] for k in ("verified_counts", "rows_by_n_models", "rows_by_summary_category", "pairs_by_eligibility", "native_disposition", "checks_total", "checks_failed")}, indent=1))
    for c in CHECKS:
        if c["result"] == "FAIL":
            print("FAIL", c["check_id"], c["description"], "::", c["detail"][:500])
    return 1 if summ["checks_failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
