"""Verify the IDC MRI Anatomy Explorer v1.0.0 source package (standard library only; nothing is modified).

    python -I -B tools/verify_package.py                  # a fresh checkout, before building
    python -I -B tools/verify_package.py --after-build    # after build/build.py (and optionally the browser test)
    python -I -B tools/verify_package.py --write-manifest # maintainers only: rewrite package_manifest.sha256

Checks:
  MAN-01  every file matches package_manifest.sha256 and no unlisted file is present. Generated outputs that
          .gitignore keeps out of Git are allowed. With --after-build, the files that the build and the browser
          test rewrite on every run (build manifest, browser results, screenshots) are reported, not failed;
  APP-01  app/index.html, app/assets/app.js and app/assets/styles.css are byte-identical to the v1.0.0 release;
  INP-01  the 17 build inputs in ../idc_mri_cohort_v2/cohort_design_v2/ match the SHA-256 the release recorded
          (the three parquet files are reported as missing until route 2 has rebuilt them);
  OUT-01  with --after-build: explorer_data.json.gz and the standalone HTML equal the v1.0.0 release hashes;
  WH-01   excluded material is absent (review archives, rollback copies, archived validation runs, ZIP files);
  PRIV-01 no absolute user paths, e-mail addresses or hosted-preview links in text files.
"""
import argparse, hashlib, re, sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
COHORT = PKG.parent / "idc_mri_cohort_v2"
MANIFEST = PKG / "package_manifest.sha256"

APP = {  # v1.0.0 release; any change here changes the standalone hash
    "app/index.html": "07667711aa133809473d94cc823cd924b961ce4dc20873776d80047d34f4244f",
    "app/assets/app.js": "948c07ef16b81aba7238d6105d09aa84a002302c1fa76ba111df8a77f9569ba1",
    "app/assets/styles.css": "67feba883c35192be0337f9955ccb6a057b1d6f00a468dd338d1fe4b46fa96a1",
}
OUTPUTS = {  # v1.0.0 release
    "app/data/explorer_data.json.gz": "c9683d7c80dd98fa5d0bc108b6f57aa21c0cc1c4aae6923719438845e8a9202d",
    "standalone/idc_mri_anatomy_explorer_standalone.html": "c18ea88986a62628aaec0f19a088d89ca52885389ef4465c7466b402d59f3ee6",
}
INPUTS = {  # the 17 build inputs and their SHA-256 in the v1.0.0 release (relative to ../idc_mri_cohort_v2/)
    "cohort_design_v2/02B1b_anatomical_classification/idc_mri_anatomical_classification_provisional.parquet":
        "1e9b23356d86ff3087b1eb36fdbaa6df32ae88463b7f56996c9efeaab97e4713",
    "cohort_design_v2/02A_population_inventory/idc_mri_population.parquet":
        "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b",
    "cohort_design_v2/03_integrated_characterization/idc_mri_integrated_characterization.parquet":
        "42ee48b9e3733293c25f574792c80584658c1d30ec9a9f2338ce2a7ec78537bd",
    "cohort_design_v2/05_cohort_selection/lock/cohort_lock.json":
        "66d7a24027030da5ca2c21c210dcd6f0418d103973ac474dc5b8733fab2336dd",
    "cohort_design_v2/05_cohort_selection/lock/cohort_lock_manifest.csv":
        "f5b70cbc6c483e85469e95827cf57e068d7f0828fc0c6c02ec95bf94a03833ad",
    "cohort_design_v2/05_cohort_selection/lock/rejected_and_superseded.csv":
        "3b57598dcb4be5dc70ddf3b604162a655e08d691cf4e86c62531cfaa943f03f8",
    "cohort_design_v2/05_cohort_selection/selection/replacement_log.csv":
        "7b48f55bb9a2693896c7e361454fa2a086237651bea3acac53d827e9b4849975",
    "cohort_design_v2/05_cohort_selection/visual_qc/consolidation/final_volumes.csv":
        "6ba8fcc2d2405a01f87de7006c4468d7fea16fb502bb6b1405e0e2d2251b58ff",
    "cohort_design_v2/05_cohort_selection/visual_qc/researcher_visual_qc_decisions_round1.csv":
        "42632013e8bd8879d373645382dcf26c1371af5cd16f895bbd058323e73a3448",
    "cohort_design_v2/05_cohort_selection/visual_qc/researcher_visual_qc_decisions_round2.csv":
        "c4feba4c3835679699461310b942acfb9f7b9f9711e89d240b0ac41fcbcf2c41",
    "cohort_design_v2/05_cohort_selection/selection/initial_selection_manifest.csv":
        "3edd1ba15b149dcc2af5d4569bebafef464afa885088161bb7d58b8881939769",
    "cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_volumes_initial.csv":
        "de06c75a56d0eb6484ba1004f904138977d806bb91238a2ecb6fbaba662e37f9",
    "cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_volumes_replacement_round1.csv":
        "06d9cd121a734c05c9dd742de748a0a25ff7505bc4a02f1cb7d22cd56aa8e7e1",
    "cohort_design_v2/05_cohort_selection/technical_qc/technical_qc_volumes_replacement_round2.csv":
        "a1061e818e55324efb3691a667ca30a121057a6d991a9c0d9a1c6f3445b78ea7",
    "cohort_design_v2/02A_population_inventory/provenance/extraction_provenance.json":
        "faa3151a6f8bd112d1210a4bb4ca666f5cd900fc901c974d163d4bce7b796d7a",
    "cohort_design_v2/02B1b_anatomical_classification/tables/decision_rules.csv":
        "805c70fb9cea7424b5e7026c625463105f8beb901e1f8d64f5c4e4dfa1d6a5d6",
    "cohort_design_v2/02B1b_anatomical_classification/config/collection_rules.toml":
        "e0f483defc768e63e58fcb23d11f81f2dd3dd612dfab9b23bca60fbb5cf6d06a",
}
KEEP_SHOTS = {"02_pelvis_axial_T2_desktop.png", "04b_MR064_QC.png", "05_MR052_QC.png",
              "07b_share_dialog_artifact_frame.png", "12_MR023_in_filters_no_notice.png",
              "12b_MR064_outside_filters_notice.png"}
REWRITTEN = {"app/data/build_manifest.json", "validation/browser_results.json"} | {f"validation/screenshots/{s}" for s in KEEP_SHOTS}
EXCLUDED = ["review", "standalone/rollback", "validation/archive_task2"]
RESULTS = []


def check(cid, ok, detail):
    RESULTS.append((cid, ok))
    print("%-8s %s  %s" % (cid, "PASS" if ok else "FAIL", detail))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def generated(rel):
    """Outputs that .gitignore keeps out of Git."""
    return (rel in OUTPUTS or rel.startswith("standalone/") or "__pycache__/" in rel
            or (rel.startswith("validation/screenshots/") and rel.split("/")[-1] not in KEEP_SHOTS))


def files():
    return sorted(p for p in PKG.rglob("*") if p.is_file() and p != MANIFEST and ".git" not in p.parts)


def write_manifest():
    rows = [p for p in files() if not generated(p.relative_to(PKG).as_posix())]
    MANIFEST.write_bytes("".join("%s  %s\r\n" % (sha(p), p.relative_to(PKG).as_posix()) for p in rows).encode("utf-8"))
    print("wrote", MANIFEST, len(rows), "files")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--after-build", action="store_true")
    ap.add_argument("--write-manifest", action="store_true")
    a = ap.parse_args()
    if a.write_manifest:
        write_manifest()
        return 0

    rec = dict(reversed(l.split("  ", 1)) for l in MANIFEST.read_text(encoding="utf-8").splitlines() if l)
    have = {p.relative_to(PKG).as_posix(): p for p in files()}
    changed = [r for r, h in rec.items() if r in have and sha(have[r]) != h]
    missing = [r for r in rec if r not in have]
    extra = sorted(r for r in set(have) - set(rec) if not generated(r))
    expected_change = [r for r in changed if a.after_build and r in REWRITTEN]
    bad = [r for r in changed if r not in expected_change]
    check("MAN-01", not bad and not missing and not extra,
          "%d listed files (changed: %s; missing: %s; unlisted: %s)" % (len(rec), bad or "none", missing or "none", extra or "none"))
    if expected_change:
        print("         rewritten by the build or the browser test, as expected: %s" % ", ".join(expected_change))

    d = [r for r, h in APP.items() if not (PKG / r).exists() or sha(PKG / r) != h]
    check("APP-01", not d, "application HTML, CSS and JavaScript byte-identical to v1.0.0 (different: %s)" % (d or "none"))

    bad_in, absent = [], []
    for rel, h in INPUTS.items():
        p = COHORT / rel
        if not p.exists():
            absent.append(rel.split("/")[-1])
        elif sha(p) != h:
            bad_in.append(rel)
    parquets_only = all(x.endswith(".parquet") for x in absent)
    check("INP-01", not bad_in and (not absent or (parquets_only and not a.after_build)),
          "%d inputs in ../idc_mri_cohort_v2 (differ: %s; not present yet: %s)" % (len(INPUTS), bad_in or "none",
                                                                                  (absent or "none") if not absent or not parquets_only else "%s (rebuild them by route 2)" % absent))

    if a.after_build:
        d = {r: (sha(PKG / r) if (PKG / r).exists() else None) for r in OUTPUTS}
        check("OUT-01", all(d[r] == h for r, h in OUTPUTS.items()),
              "built outputs equal v1.0.0 (%s)" % "; ".join("%s %s" % (r.split("/")[-1], "match" if d[r] == h else "DIFFERENT %s" % d[r]) for r, h in OUTPUTS.items()))

    present = [e for e in EXCLUDED if (PKG / e).exists()] + [r for r in have if r.lower().endswith(".zip")]
    check("WH-01", not present, "excluded material absent (present: %s)" % (present or "none"))

    pat = re.compile(r"[A-Za-z]:\\\\?Users\\\\?|/Users/[a-z]|/home/[a-z]|[\w.+-]+@(?!users\.noreply)[\w-]+\.(?:com|org|edu|net)|claude\.ai/(?:artifact|public)|claude\.site")
    hits = []
    for r, p in have.items():
        if p.suffix.lower() in {".md", ".json", ".py", ".mjs", ".js", ".html", ".css", ".bat", ".txt", ".sha256"} or p.name.startswith(".git"):
            for m in pat.finditer(p.read_text(encoding="utf-8", errors="replace")):
                hits.append("%s: %s" % (r, m.group(0)))
    check("PRIV-01", not hits, "no user paths, e-mail addresses or hosted-preview links (found: %s)" % (hits[:5] or "none"))

    fails = sum(not ok for _, ok in RESULTS)
    print("%d PASS, %d FAIL" % (len(RESULTS) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
