"""Split the existing blinded AI-review material into batches: 8 x 8 volumes, 2 x 10 pairs.
Images are reused as they are; nothing is re-rendered. The original package is not changed.
Batch membership: codes sorted by SHA-256 of "visual QC batch|<code>", then cut in order. One fixed rule, no choice.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 07_ai_review_batches.py"""
import sys, re, zipfile, hashlib; from pathlib import Path; from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
OUT = VIS / "ai_review_batches"; ORIG = VIS / "ai_review_package.zip"; ORIG_SHA = "a1340e116d5737b4fa35711c8c0083e75cca2fb9063406a194250e13bdf82999"
assert sha256(ORIG) == ORIG_SHA, "original package changed"
A = read(ACTIVE); vols = sorted(m["volume_code"] for m in A); pairs = sorted({m["pair_code"] for m in A if m["pair_code"]}); assert len(vols) == 64 and len(pairs) == 20
pc = {m["volume_code"]: m["pair_code"] for m in A}; tw = {p: {m["weighting"]: m["volume_code"] for m in A if m["pair_code"] == p} for p in pairs}
img = {}; [img.setdefault(r["volume_code"] or r["pair_code"], []).append(r["file"]) for r in read(VIS / "image_index.csv")]
assert set(img) == set(vols) | set(pairs) and all((VIS / f).exists() for v in img.values() for f in v)
key = lambda c: hashlib.sha256(f"visual QC batch|{c}".encode()).hexdigest()
order = lambda cs, k: [sorted(cs, key=key)[i:i + k] for i in range(0, len(cs), k)]
with zipfile.ZipFile(ORIG) as f: attribution = f.read("ai_review_package/ATTRIBUTION.txt")
old = list(read(VIS / "ai_review/response_volumes.csv")[0]); st = old[old.index("focus") + 1:old.index("artefact_level")]; st[st.index("kidneys"):st.index("kidneys") + 1] = ["kidney_right", "kidney_left"]
VCOLS = ["volume_code", "pair_code", "sheets_provided", "sheets_inspected", "observed_region", "dedicated_prostate_exam", "focus"] + st + ["artefact_level", "reconstruction_problem", "suggestion", "confidence", "notes"]
PCOLS = ["pair_code", "T1", "T2", "sheets_provided", "sheets_inspected", "shared_structure_in_both", "shared_structure", "shift_between_T1_and_T2", "suggestion", "confidence", "notes"]
names = lambda c: ";".join(Path(f).name for f in img[c])
batches = [("VOL_B%d" % (n + 1), "volumes", b) for n, b in enumerate(order(vols, 8))] + [("PAIR_B%d" % (n + 1), "pairs", b) for n, b in enumerate(order(pairs, 10))]
ids = {m[k] for m in A + read(SEL / "initial_selection_manifest.csv") for k in ("PatientID", "collection_id", "StudyInstanceUID", "SeriesInstanceUID", "crdc_series_uuid", "source_DOI") if len(m[k]) > 4}
words = re.compile(rb"intended|sampling_row|provenance|training|collection_id|abd_|pel_|abdomen_ax|pelvis_ax", re.I)
index, seen = [], Counter()
for b, kind, codes in batches:
    codes = sorted(codes); t = OUT / "templates" / f"response_{b}.csv"
    rows = [dict.fromkeys(VCOLS, "") | dict(volume_code=c, pair_code=pc[c], sheets_provided=names(c)) for c in codes] if kind == "volumes" else [dict.fromkeys(PCOLS, "") | dict(pair_code=p, T1=tw[p]["T1"], T2=tw[p]["T2"], sheets_provided=names(p)) for p in codes]
    write(t, rows); z = OUT / "packages" / f"{b}.zip"; z.parent.mkdir(parents=True, exist_ok=True)
    put = lambda f, n, data: f.writestr(zipfile.ZipInfo(f"{b}/{n}", (2026, 12, 14, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(z, "w") as f:
        put(f, "INSTRUCTIONS.md", (OUT / "INSTRUCTIONS.md").read_bytes()); put(f, "ATTRIBUTION.txt", attribution); put(f, t.name, t.read_bytes())
        for c in codes:
            for p in img[c]: put(f, f"images/{c}/{Path(p).name}" if kind == "volumes" else f"images/{Path(p).name}", (VIS / p).read_bytes()); seen[p] += 1
    with zipfile.ZipFile(z) as f:  # nothing that identifies the source or the intended anatomy
        assert f.testzip() is None
        for n in f.namelist(): d = f.read(n); assert not any(x in n or x.encode() in d for x in ids), (b, n); assert n.endswith(".jpg") or not words.search(d), (b, n)
        nimg = sum(n.endswith(".jpg") for n in f.namelist())
    index.append(dict(batch=b, kind=kind, n_items=len(codes), codes=" ".join(codes), n_sheets=nimg, package=f"packages/{z.name}", package_bytes=z.stat().st_size, package_sha256=sha256(z), response_template=f"templates/{t.name}", expected_response_file=f"responses/response_{b}.csv"))
assert len(seen) == sum(map(len, img.values())) == 229 and set(seen.values()) == {1}, "every sheet exactly once"
assert sorted(c for r in index if r["kind"] == "volumes" for c in r["codes"].split()) == vols and sorted(c for r in index if r["kind"] == "pairs" for c in r["codes"].split()) == pairs
write(OUT / "batch_index.csv", index); (OUT / "responses").mkdir(exist_ok=True); assert sha256(ORIG) == ORIG_SHA
for r in index: print(r["batch"], r["n_items"], r["n_sheets"], round(r["package_bytes"] / 1e6, 1), "MB")
