"""One blinded AI-review batch for the round-2 replacements: their volumes and their new pairs.
Same instructions, categories and template layout as 07_ai_review_batches.py. Earlier batches are not changed.
Run: .venvs/cohortchar-idc25/Scripts/python.exe -I -B 10_round2_ai_batch.py"""
import sys, re, zipfile; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
OUT = VIS / "ai_review_batches"; B = "REPL_R2"; R2 = read(SEL / "replacement_round2.csv"); A = read(ACTIVE)
earlier = {r["batch"]: r["package_sha256"] for r in read(OUT / "batch_index.csv")}; assert all(sha256(OUT / f"packages/{b}.zip") == h for b, h in earlier.items())
img = {}; [img.setdefault(r["volume_code"] or r["pair_code"], []).append(r["file"]) for r in read(VIS / "image_index_replacement_round2.csv")]
vols = sorted(m["volume_code"] for m in R2); pairs = sorted({m["pair_code"] for m in R2 if m["pair_code"]}); tw = {p: {m["weighting"]: m["volume_code"] for m in R2 if m["pair_code"] == p} for p in pairs}
assert set(img) == set(vols) | set(pairs)
VCOLS = list(read(OUT / "templates/response_VOL_B1.csv")[0]); PCOLS = list(read(OUT / "templates/response_PAIR_B1.csv")[0]); names = lambda c: ";".join(Path(f).name for f in img[c])
tv, tp = OUT / "templates" / f"response_{B}_volumes.csv", OUT / "templates" / f"response_{B}_pairs.csv"
write(tv, [dict.fromkeys(VCOLS, "") | dict(volume_code=c, pair_code=next(m["pair_code"] for m in R2 if m["volume_code"] == c), sheets_provided=names(c)) for c in vols])
write(tp, [dict.fromkeys(PCOLS, "") | dict(pair_code=p, T1=tw[p]["T1"], T2=tw[p]["T2"], sheets_provided=names(p)) for p in pairs])
with zipfile.ZipFile(VIS / "ai_review_package.zip") as f: attribution = f.read("ai_review_package/ATTRIBUTION.txt")
z = OUT / "packages" / f"{B}.zip"
with zipfile.ZipFile(z, "w") as f:
    put = lambda n, d: f.writestr(zipfile.ZipInfo(f"{B}/{n}", (2026, 12, 15, 0, 0, 0)), d, zipfile.ZIP_DEFLATED)
    put("INSTRUCTIONS.md", (OUT / "INSTRUCTIONS.md").read_bytes()); put("ATTRIBUTION.txt", attribution); put(tv.name, tv.read_bytes()); put(tp.name, tp.read_bytes())
    for c in vols: [put(f"images/{c}/{Path(p).name}", (VIS / p).read_bytes()) for p in img[c]]
    for c in pairs: [put(f"images/{Path(p).name}", (VIS / p).read_bytes()) for p in img[c]]
ids = {m[k] for m in A + R2 + read(SEL / "initial_selection_manifest.csv") for k in ("PatientID", "collection_id", "StudyInstanceUID", "SeriesInstanceUID", "crdc_series_uuid", "source_DOI") if len(m[k]) > 4}
words = re.compile(rb"intended|sampling_row|provenance|training|collection_id|replacement|\bround\b", re.I)
with zipfile.ZipFile(z) as f:
    assert f.testzip() is None
    for n in f.namelist(): d = f.read(n); assert not any(x in n or x.encode() in d for x in ids), n; assert n.endswith(".jpg") or not words.search(d), n
    ns = sum(n.endswith(".jpg") for n in f.namelist())
row = dict(batch=B, kind="volumes+pairs", n_items=len(vols) + len(pairs), codes=" ".join(vols + pairs), n_sheets=ns, package=f"packages/{z.name}", package_bytes=z.stat().st_size, package_sha256=sha256(z), response_template=f"templates/{tv.name}; templates/{tp.name}", expected_response_file=f"responses/{tv.name}; responses/{tp.name}")
write(OUT / "batch_index_round2.csv", [row]); print(row)
