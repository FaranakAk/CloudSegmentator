"""Combined QC table, review tables, response templates, AI-review package.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 06_review_material.py"""
import sys, zipfile; from pathlib import Path; from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
A = read(ACTIVE); qc, pq = {}, {}
for n in ("initial", "replacement_round1"):
    if (p := QC / f"technical_qc_volumes_{n}.csv").exists(): qc |= {r["volume_code"]: r for r in read(p)}; pq |= {r["pair_code"]: r for r in read(QC / f"technical_qc_pairs_{n}.csv")}
mod = {m: {r["volume_code"]: r for r in read(QC / f"model_input_{m}.csv")} for m in ("totalseg", "mrseg", "vibeseg", "impactseg")}; note = {r["volume_code"]: r for r in read(VIS / "montage_notes.csv")}
rows = [dict(volume_code=m["volume_code"], pair_code=m["pair_code"], sampling_row=m["sampling_row"]) | {k: v for k, v in qc[m["volume_code"]].items() if k != "volume_code"} | {f"input_{k}": v[m["volume_code"]]["status"] for k, v in mod.items()} | dict(model_notes="; ".join(v[m["volume_code"]]["note"] for v in mod.values() if v[m["volume_code"]]["note"])) for m in A]
assert len(rows) == 64 and all(r["status"] == "pass" and all(r[f"input_{k}"] == "pass" for k in mod) for r in rows); h = defaultdict(list); [h[r["pixel_sha256"]].append(r["volume_code"]) for r in rows]; assert all(len(v) == 1 for v in h.values()), "identical volumes"
assert all(sha256(PROJECT / r["nifti_file"]) == r["nifti_sha256"] for r in rows); write(QC / "technical_qc_active_cohort.csv", rows); pc = sorted({m["pair_code"] for m in A if m["pair_code"]}); assert len(pc) == 20 and all(pq[p]["status"] == "pass" for p in pc); write(QC / "technical_qc_active_pairs.csv", [pq[p] for p in pc])
ABD = ["liver", "spleen", "kidneys", "stomach", "pancreas", "gallbladder", "inferior_vena_cava", "adrenal_glands", "duodenum", "portal_splenic_vein", "aorta"]; PEL = ["urinary_bladder", "sacrum", "hip_bones", "femurs", "gluteal_muscles", "iliopsoas", "iliac_vessels"]; ST = ABD + PEL + ["bowel"]
A.sort(key=lambda m: m["volume_code"]); vol, air = [], []
for m in A:
    ab = m["sampling_row"].startswith("abd"); base = dict(volume_code=m["volume_code"], pair_code=m["pair_code"]); s = {x: "" for x in ST}
    vol.append(base | dict(intended_region="abdomen" if ab else "pelvis", intended_plane=m["acquisition_plane"], intended_weighting=m["weighting"], extra_attention=note[m["volume_code"]]["extra_attention"], observed_region="", dedicated_prostate_exam="", focus="") | {x: ("" if x == "bowel" or (x in ABD) == ab else "(optional)") for x in ST} | dict(artefact_level="", artefact_type="", reconstruction_problem="", decision="", reason="", reviewer="", review_date="", notes=""))
    air.append(base | dict(observed_region="", dedicated_prostate_exam="", focus="") | s | dict(artefact_level="", reconstruction_problem="", suggestion="", confidence="", notes=""))
for n, rw in (("review_volumes.csv", vol), ("ai_review/response_volumes.csv", air)): 
    if not (VIS / n).exists(): write(VIS / n, rw)  # never overwrite a filled table
two = {p: {m["weighting"]: m["volume_code"] for m in A if m["pair_code"] == p} for p in pc}; pr = [dict(pair_code=p, T1=two[p]["T1"], T2=two[p]["T2"], shared_structure_in_both="", shared_structure="", shift_between_T1_and_T2="") for p in pc]
for n, e in (("review_pairs.csv", dict(decision="", reason="", reviewer="", review_date="", notes="")), ("ai_review/response_pairs.csv", dict(suggestion="", confidence="", notes=""))):
    if not (VIS / n).exists(): write(VIS / n, [r | e for r in pr])
z = VIS / "ai_review_package.zip"
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
    for n in ("INSTRUCTIONS.md", "response_volumes.csv", "response_pairs.csv"): f.write(VIS / "ai_review" / n, f"ai_review_package/{n}")
    f.writestr("ai_review_package/ATTRIBUTION.txt", "Images are derived from public collections of the NCI Imaging Data Commons, release v25, licensed CC BY 3.0 or CC BY 4.0. They were rendered as slice sheets. The study team holds the full source list.\n")
    for p in sorted((VIS / "images").glob("*.jpg")): f.write(p, f"ai_review_package/images/{p.name.split('_')[0]}/{p.name}")
# nothing that identifies the source may be in the package
import re; ids = {m[k] for m in A + read(SEL / "initial_selection_manifest.csv") for k in ("PatientID", "collection_id", "StudyInstanceUID", "SeriesInstanceUID", "crdc_series_uuid") if len(m[k]) > 4}
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None; names = f.namelist()
    for n in names: b = f.read(n); assert not any(i in n or i.encode() in b for i in ids), n
src = defaultdict(set); [src[m["source_DOI"], m["license_short_name"]].add(m["collection_id"]) for m in A]; write(SEL / "source_licences.csv", [dict(source_DOI=k[0], licence=k[1], collections="; ".join(sorted(v))) for k, v in sorted(src.items())])
print(len(names), "files,", round(z.stat().st_size / 1e6, 1), "MB, SHA-256", sha256(z)); print({k[1] for k in src}, len(src), "sources")
