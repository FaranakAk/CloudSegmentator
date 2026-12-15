"""Verify the frozen design and the cohort lock. Reads only; downloads nothing; writes nothing.

  python -I -B tools/verify_lock.py                   records only: lock record, freeze manifest, manifest consistency
  python -I -B tools/verify_lock.py --data <root>     also every DICOM file and NIfTI of the 64 locked volumes,
                                                      expected at <root>/data/raw/idc_cohort_v2/<SeriesInstanceUID>/ and
                                                      <root>/data/derived/idc_cohort_v2/nifti/ (default root: this folder)
Package tooling added for the collaborator package; not part of the locked records."""
import sys, csv, json, hashlib, argparse; from pathlib import Path; from collections import Counter
PKG = Path(__file__).resolve().parents[1]; CD = PKG / "cohort_design_v2"; S5, D4 = CD / "05_cohort_selection", CD / "04_cohort_design"
LOCK_SHA256 = "66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(); read = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
ap = argparse.ArgumentParser(); ap.add_argument("--data", nargs="?", const=str(PKG), default=None); a = ap.parse_args(); fail = []
def ok(name, cond, detail=""): print(("PASS " if cond else "FAIL ") + name + (f"  ({detail})" if detail else "")); cond or fail.append(name)

ok("lock record SHA-256", sha(S5 / "lock/cohort_lock.json") == LOCK_SHA256)
L = json.loads((S5 / "lock/cohort_lock.json").read_text(encoding="utf-8"))
bad = [f for f, h in L["records"].items() if sha(S5 / f) != h]; ok(f"{len(L['records'])} locked records match the lock", not bad, "; ".join(bad))
fm = read(D4 / "protocol/freeze_manifest.csv"); bad = [r["file"] for r in fm if sha(D4 / r["file"]) != r["sha256"]]; ok(f"{len(fm)} frozen design files match the freeze manifest", not bad, "; ".join(bad))
ok("lock copies of the protocol equal the frozen originals", sha(S5 / "lock/selection_and_qc_protocol.md") == sha(D4 / "protocol/selection_and_qc_protocol.md") and sha(S5 / "lock/protocol.toml") == sha(D4 / "config/protocol.toml"))
M = read(S5 / "lock/cohort_lock_manifest.csv"); act = read(S5 / "selection/active_cohort_manifest.csv")
pairs = Counter(m["pair_code"] for m in M if m["pair_code"])
ok("64 volumes, 44 patients, 64 unique series, 20 two-member pairs", len(M) == 64 and len({m["PatientID"] for m in M}) == 44 and len({m["SeriesInstanceUID"] for m in M}) == 64 and len(pairs) == 20 and set(pairs.values()) == {2})
ok("lock manifest equals the active manifest", [(m["volume_code"], m["SeriesInstanceUID"]) for m in M] == [(m["volume_code"], m["SeriesInstanceUID"]) for m in act])
ok("all locked volumes passed technical and visual QC", all(m["technical_qc"] == "pass" and m["visual_qc"] == "accepted" for m in M))
rej = {r["SeriesInstanceUID"] for r in read(S5 / "lock/rejected_and_superseded.csv")}; ok("no rejected series in the lock", not rej & {m["SeriesInstanceUID"] for m in M}, f"{len(rej)} rejected")

if a.data:
    root = Path(a.data); nd = nn = 0; missing = []
    for m in M:
        d = root / "data/raw/idc_cohort_v2" / m["SeriesInstanceUID"]; files = sorted(p for p in d.rglob("*") if p.is_file()) if d.exists() else []
        if not files: missing.append(m["volume_code"]); continue
        files.sort(key=lambda p: p.relative_to(root).as_posix())
        nd += len(files) == int(m["dicom_files"]) and hashlib.sha256("\n".join(sha(p) for p in files).encode()).hexdigest() == m["dicom_series_sha256"]
        n = root / m["nifti_file"]; nn += n.exists() and sha(n) == m["nifti_sha256"]
    ok(f"DICOM series hashes ({nd}/64)", nd == 64, f"missing: {' '.join(missing)}" if missing else "")
    ok(f"NIfTI hashes ({nn}/64)", nn == 64, "NIfTI bytes can differ with other library versions; compare pixel_sha256 from 02_convert_and_check.py" if nn < 64 else "")
print("ALL CHECKS PASSED" if not fail else f"{len(fail)} CHECK(S) FAILED"); sys.exit(1 if fail else 0)
