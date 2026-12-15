"""Tests of the blinded package and the comparison script. Synthetic answers are written to a temporary folder only.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I tests/test_package.py
"""
import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLIND, KEYDIR = ROOT / "blinded_reviewer_package", ROOT / "private_comparison_key"
read = lambda p: pd.read_csv(p, keep_default_na=False, encoding="utf-8-sig", dtype=str)
cases, key, uids = read(BLIND / "03_cases.csv"), read(KEYDIR / "comparison_key.csv"), read(KEYDIR / "case_series_uids.csv")
FIELDS = ["collection_id", "BodyPartExamined", "StudyDescription", "SeriesDescription"]
COLS = list(read(BLIND / "05_response_template.csv").columns)
run = lambda *x: subprocess.run([sys.executable, "-I", "-B", *map(str, x)], capture_output=True, text=True, encoding="utf-8")


def answers(**change):
    """Synthetic answers that repeat the classifier, with changes per case."""
    out = []
    for k in key.itertuples():
        v = dict(case_id=k.case_id, status="determined" if k.inferred_regions else "not_determinable", regions=k.inferred_regions, possible_regions="", multi_region_type="none", imaging_focus=k.inferred_imaging_focus, main_information="combination", fields_contradict="no", certainty="high", comment="a, b")
        out.append({**v, **change.get(k.case_id.replace("-", "_"), {})})
    return out


def compare(rows, *flags, wrap=False):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "in").mkdir()
        for i, part in enumerate((rows[:70], rows[70:])):
            with open(t / "in" / f"batch{i}.txt", "w", encoding="utf-8-sig", newline="") as f:
                if wrap: f.write("Here are the results:\n```csv\n")
                w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(part)
                if wrap: f.write("```\n")
        p = run(ROOT / "scripts" / "02_compare_assessments.py", "--input", t / "in", "--output", t / "out", *flags)
        return p, {x.name: x.read_text(encoding="utf-8") if x.suffix == ".md" else read(x) for x in (t / "out").glob("*")} if p.returncode == 0 else {}


class Blinding(unittest.TestCase):
    def test_files_and_columns(self):
        self.assertEqual(sorted(p.name for p in BLIND.iterdir()), ["00_opening_message.txt", "01_instructions.md", "02_taxonomy.md", "03_cases.csv", "04_collection_context.csv", "05_response_template.csv"])
        self.assertEqual(list(cases.columns), ["case_id", *FIELDS])

    def test_no_private_content(self):
        text = {p.name: p.read_text(encoding="utf-8-sig") for p in BLIND.iterdir()}
        names = set(key.sampling_category) | set(key.evidence_type) | set(key.decision_rule) | set(key.unresolved_reason) | set("; ".join(key.collection_rules).split("; ")) | {"inferred", "classifier", "override", "constant tag", "Claude"}
        for n, t in text.items():
            for w in names - {""}:
                if w in ("abdomen", "none"): continue                          # also a region id and a regular answer value
                self.assertIsNone(re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-])", t), f"{w} in {n}")
            self.assertIsNone(re.search(r"\b\d+(\.\d+){6,}\b", t), f"UID in {n}")
            for pid in set(uids.PatientID):
                if len(pid) > 5: self.assertNotIn(pid, t, n)

    def test_order_is_not_by_category(self):
        s = key.sampling_category.tolist()
        self.assertLess(sum(a == b for a, b in zip(s, s[1:])), 40)

    def test_collection_context(self):
        self.assertEqual(set(read(BLIND / "04_collection_context.csv").collection_id), set(cases.collection_id))


class Selection(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(len(cases), 150); self.assertTrue(cases.case_id.is_unique); self.assertFalse(cases[FIELDS].duplicated().any())

    def test_key_matches_package(self):
        self.assertTrue(cases[FIELDS].equals(key[FIELDS].replace("", "[missing]"))); self.assertEqual(list(cases.case_id), list(key.case_id))
        self.assertTrue(uids.SeriesInstanceUID.is_unique); self.assertEqual(uids.case_id.value_counts().to_dict(), key.set_index("case_id").n_series.astype(int).to_dict())
        self.assertTrue(set(key.representative_SeriesInstanceUID) <= set(uids.SeriesInstanceUID))

    def test_quotas(self):
        s = read(KEYDIR / "selection_summary.csv"); self.assertTrue((s.target == s.selected).all())

    def test_rerun_is_identical(self):
        with tempfile.TemporaryDirectory() as t:
            p = run(ROOT / "scripts" / "01_prepare_package.py", t); self.assertEqual(p.returncode, 0, p.stderr); self.assertEqual(p.stderr, "")
            new = [f for f in Path(t).rglob("*") if f.is_file()]; self.assertEqual(len(new), 7)
            for f in new: self.assertEqual(f.read_bytes(), (ROOT / f.relative_to(t)).read_bytes(), f.name)


class Comparison(unittest.TestCase):
    def test_identical_answers(self):
        p, o = compare(answers(), wrap=True); self.assertEqual(p.returncode, 0, p.stderr); self.assertEqual(len(o["disagreements_for_review.csv"]), 0)
        self.assertIn("not an accuracy estimate", o["comparison_report.md"])

    def test_each_outcome(self):
        one = lambda q: key[q].case_id.iloc[0]
        a, b = key[key.inferred_regions == "breast"].case_id.iloc[:2]; c, d = one(key.inferred_regions == ""), one(key.inferred_regions == "pelvis; lower_limb")
        e, f = one(key.inferred_regions == "abdomen"), one(key.inferred_regions == "limb_unspecified"); u1 = one(key.unresolved_reason.str.startswith("U1") & (key.candidate_regions == "abdomen; pelvis"))
        ch = {a: dict(regions="chest"), b: dict(status="not_determinable", regions="", possible_regions="breast; chest"), d: dict(regions="pelvis"), e: dict(regions="abdomen; pelvis"), f: dict(regions="lower_limb"), u1: dict(status="determined", regions="abdomen")}
        p, o = compare(answers(**{k.replace("-", "_"): v for k, v in ch.items()})); self.assertEqual(p.returncode, 0, p.stderr)
        m = o["case_comparison.csv"].set_index("case_id"); g = m.region_agreement
        self.assertEqual([g[x] for x in (a, b, d, e, f, u1)], ["different", "reviewer_undetermined", "reviewer_fewer", "reviewer_more", "detail_only", "reviewer_resolves"])
        self.assertEqual(m.classifier_region_called_possible[b], "True"); self.assertEqual(m.reviewer_region_among_candidates[u1], "True")
        self.assertEqual(len(o["disagreements_for_review.csv"]), 6); self.assertEqual(o["disagreements_for_review.csv"].case_id[0], a)

    def test_recurrent_pattern(self):
        t = key[key.collection_rules.str.contains("M-TRIAL-TSPINE")].case_id
        p, o = compare(answers(**{x.replace("-", "_"): dict(regions="spine") for x in t})); r = o["recurrent_disagreements.csv"]
        self.assertEqual(r[r.value == "M-TRIAL-TSPINE"].disagreements.tolist(), [str(len(t))])

    def test_invalid_answers_stop(self):
        for change, msg in ((dict(regions="thorax"), "unknown regions"), (dict(status="maybe"), "not allowed"), (dict(status="not_determinable", regions="head"), "with a region"), (dict(case_id="CASE-002"), "answered 2 times"), (dict(case_id="CASE-999"), "unknown case id")):
            p, _ = compare(answers(CASE_001=change)); self.assertNotEqual(p.returncode, 0); self.assertIn(msg, p.stderr)
        p, _ = compare(answers()[:-1]); self.assertIn("no answer", p.stderr)
        p, _ = compare(answers()[:-1], "--allow-missing"); self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
