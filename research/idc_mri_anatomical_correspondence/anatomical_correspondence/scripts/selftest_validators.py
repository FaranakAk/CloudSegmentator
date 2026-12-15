"""Negative tests: the correspondence validators must fail on corrupted curation input.

Copies ../curation to a temporary folder, injects one defect per test, re-runs the
correspondence builder against it and asserts that the expected check fails.
Writes nothing inside anatomical_correspondence/ except validation/selftest_results.csv.
"""
import csv
import importlib.util
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bc", HERE / "build_correspondence.py")
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)

INV = {"TS": bc.ts_inventory(), "MRS": bc.mrs_inventory(), "VIBE": bc.vibe_inventory(), "IMPACT": bc.impact_inventory()}


def run_with(mutator, expect_fail: str) -> dict:
    tmp = Path(tempfile.mkdtemp())
    try:
        cur = tmp / "curation"
        shutil.copytree(bc.CUR, cur)
        mutator(cur)
        bc.CUR = cur
        bc.CHECKS.clear()
        bc.build_correspondence(INV)
        res = {c["check_id"]: c["result"] for c in bc.CHECKS}
        return {"expected_failing_check": expect_fail, "observed": res.get(expect_fail), "test_passed": res.get(expect_fail) == "FAIL"}
    finally:
        bc.CUR = HERE.parent / "curation"
        shutil.rmtree(tmp, ignore_errors=True)


def edit_spec(cur, fn):
    f = cur / "correspondence_spec.csv"
    rows = list(csv.DictReader(f.open(encoding="utf-8")))
    rows = fn(rows)
    with f.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def unknown_label(rows):
    rows[0]["MRS"] = "splen"; return rows


def wrong_side(rows):
    for r in rows:
        if r["corr_id"] == "C002":
            r["MRS"] = "left_kidney"
    return rows


def drop_row(rows):
    return [r for r in rows if r["corr_id"] != "C044"]


def bad_vocab(rows):
    rows[0]["comparison_eligibility"] = "MAYBE"; return rows


def dup_id(rows):
    rows[1]["corr_id"] = rows[0]["corr_id"]; return rows


def ct_only_member(rows):
    rows[0]["VIBE"] = "rib (ct only)"; return rows


TESTS = [("unknown native label", unknown_label, "CORR-02"), ("wrong laterality", wrong_side, "CORR-02"),
         ("label left uncovered", drop_row, "CORR-04"), ("invalid vocabulary", bad_vocab, "CORR-02"),
         ("duplicate corr_id", dup_id, "CORR-01"), ("CT-only label used on MRI", ct_only_member, "CORR-02")]

out = []
for name, fn, chk in TESTS:
    r = run_with(lambda cur, fn=fn: edit_spec(cur, fn), chk)
    r["test"] = name
    out.append(r)
    print(name, r)
with (HERE.parent / "validation" / "selftest_results.csv").open("w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["test", "expected_failing_check", "observed", "test_passed"])
    w.writeheader(); w.writerows(out)
sys.exit(0 if all(r["test_passed"] for r in out) else 1)
