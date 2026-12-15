"""Tests of the rules and of the provisional output.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I tests/test_classification.py
Expected values follow from the written rules. Passing shows that the rules work as documented,
not that the inferred anatomy is correct.
"""
import csv
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
from classifier import Classifier
import duckdb
import pandas as pd

C = Classifier()
KINDS = ("protocol", "mask", "constant_tag", "disambiguation", "object_type", "caution", "collection_term", "exam_scope_tag", "coded_exam")
V02 = ROOT.parent / "02B1c_interpretation_audit" / "classification_v0.2_snapshot" / "idc_mri_anatomical_classification_provisional.parquet"
OUT = ROOT / "idc_mri_anatomical_classification_provisional.parquet"
STEP2A = ROOT.parent / "02A_population_inventory" / "idc_mri_population.parquet"
STEP2A_SHA = "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b"


def run(c, tag=None, study=None, series=None, species="Human"):
    return C.classify(c, species, tag, study, series)


class Rules(unittest.TestCase):
    def check(self, r, regions, rule, **kw):
        self.assertEqual((r["inferred_regions"], r["decision_rule"]), (regions, rule))
        for k, v in kw.items():
            self.assertEqual(r[k], v, k)

    # normal
    def test_agreement(self): self.check(run("duke_breast_cancer_mri", "BREAST", "MRI BREAST BILATERAL W/WO", "ax dyn"), "breast", "D20", metadata_override=False)
    def test_tag_only(self): self.check(run("qin_sarcoma", "THIGH", "Orthro-Sarcoma^Bone tumor", "DCE"), "lower_limb", "D30", inferred_imaging_focus="thigh")
    def test_series_level_text(self): self.check(run("cptac_ccrcc", "ABDOMEN", "MRI ABDOMEN", "CORONAL FISP KIDNEYS"), "abdomen", "D10", inferred_imaging_focus="kidney", inferred_imaging_focus_source="SeriesDescription")
    def test_other_languages(self):
        self.check(run("cptac_ucec", "PELVIS", "MIEDNICA"), "pelvis", "D20"); self.check(run("tcga_cesc", "CERVIX", "RESSONANCIA MAGNETICA DE ABDOME INFERIOR"), "pelvis", "D32")
    def test_organ_exam_claims_region_but_not_coverage(self):
        r = run("prostatex", "PROSTATE", "MR prostaat kanker detectie", "t2_tse_tra"); self.check(r, "pelvis", "D20", inferred_imaging_focus="prostate")
    # ambiguous
    def test_thoracic_settled_by_tag(self): self.check(run("cmb_lca", "TSPINE", "MRI THORACIC W/WO", "SAG T1"), "spine", "D20", inferred_imaging_focus="thoracic_spine")
    def test_thoracic_settled_in_same_field(self): self.check(run("cmb_mml", None, "SPINE^THORACIC"), "spine", "D32")
    def test_thoracic_alone_unresolved(self): self.check(run("cmb_lca", None, "MRI THORACIC W/WO"), "", "U3_ambiguous_term", candidate_regions="spine; chest")
    def test_cervical_needs_context(self):
        self.check(run("cmb_lca", None, "CERVICAL"), "", "U3_ambiguous_term"); self.check(run("icdc_glioma", "HEAD", "CERVICAL", species="Canine"), "spine", "D32", metadata_override=True)
    def test_demoted_tag_cannot_settle_ambiguity(self): self.assertEqual(run("tcga_cesc", "CERVIX", "CERVICAL")["decision_rule"], "U3_ambiguous_term")
    # conflicting
    def test_conflict_stays_unresolved(self): self.check(run("cmb_brca", "BRAIN", "MRI_Abdomen", "T2 TRA NAV"), "", "U2_tag_study_conflict", candidate_regions="head; abdomen", field_conflicts="BodyPartExamined~StudyDescription:disjoint")
    def test_same_conflict_settled_by_series_text(self): self.check(run("cmb_brca", "BRAIN", "MRI_Abdomen", "MRCP rad"), "abdomen", "D10", overridden_fields="BodyPartExamined")
    def test_series_text_over_study(self): self.check(run("tcga_prad", "PROSTATE", "MRI PELVIS W+WO CONT", "C+ SS COR ABD"), "abdomen", "D12", metadata_override=True)
    def test_breast_chest_asymmetry(self):
        self.check(run("cmb_brca", "CHEST", "MRI_BREAST"), "breast", "D22"); self.check(run("cmb_brca", "BREAST", "MR_Chest"), "", "U2_tag_study_conflict")
    def test_focus_difference_is_visible(self): self.assertEqual(run("cmb_mml", "CSPINE", "MRI_T_Spine")["inferred_imaging_focus_source"], "BodyPartExamined and StudyDescription differ")
    # multi-region
    def test_study_mention_is_not_series_coverage(self): self.check(run("eay131", None, "MRI_Abdomen_Pelvis", "T2W_SPAIR"), "", "U1_multi_region_study", candidate_regions="abdomen; pelvis")
    def test_series_names_both(self): self.check(run("eay131", None, "MRI_Abdomen_Pelvis", "SAG_LAVA_XV_ABDPELV"), "abdomen; pelvis", "D10")
    def test_partial_overlap(self): self.check(run("cmb_crc", "ABDOMEN", "MR_AbdPelvis", "T2 ax"), "abdomen", "D21", possible_additional_regions="pelvis")
    def test_hip_is_a_junction(self): self.check(run("eay131", "PELVIS", "MRI_HIPS_W_WO_CONT"), "pelvis; lower_limb", "D23", inferred_imaging_focus="hip")
    def test_multi_region_basis(self):
        self.assertEqual(run("eay131", None, "MRI_Abdomen_Pelvis", "SAG_LAVA_XV_ABDPELV")["multi_region_basis"], "explicitly_named")
        self.assertEqual(run("cmb_lca", "HEADNECK", "mri_headneck")["multi_region_basis"], "explicitly_named")
        for a in (("PELVIS", "MRI_HIPS_W_WO_CONT"), ("HIP", "MR_Pelvis"), (None, "MRI_L_Hip"), ("CHEST", "MR_BRACHIAL_PLEXUS"), (None, None, "HIP/THIGH AX T1")): self.assertEqual(run("eay131", *a)["multi_region_basis"], "junction_structure", a)
        self.assertEqual(run("cmb_crc", "ABDOMEN", "MRI ABDOMEN")["multi_region_basis"], "")
    def test_demoted_tag_focus_is_preserved(self):
        r = run("tcga_kirc", "KIDNEY", "MR ABDOMEN W/WO CONTRAST", "Ax T1"); self.assertEqual((r["reported_focus_tag"], r["inferred_imaging_focus"], r["reported_focus_not_adopted"], r["tag_demoted_as_constant"]), ("kidney", "", "kidney", True))
        r = run("prostatex", "PROSTATE", "MR prostaat"); self.assertEqual((r["reported_focus_tag"], r["reported_focus_not_adopted"], r["tag_demoted_as_constant"]), ("prostate", "", False))
    def test_whole_body_gives_no_region(self): self.check(run("cmb_mml", "WHOLEBODY", "MRI_WholeBody", "AXIAL T2 STN 3"), "", "U4_whole_body_station")
    def test_whole_body_station_named(self): self.check(run("cmb_mml", "WHOLEBODY", "MRI_WholeBody", "SAGITTAL T1 (SPINE LOWER)"), "spine", "D11")
    # collection-only
    def test_protocol(self): self.check(run("ispy2", None, "ISPY2_MRI_T0", "ISPY2: AX VIBE"), "breast", "D40", evidence_type="collection_protocol")
    def test_no_inheritance_from_tumour_location(self):
        for c in ("acrin_nsclc_fdg_pet", "tcga_kirp", "cptac_pda", "eay131", "cmb_brca"):
            self.check(run(c, None, "Outside Read or Comparison MRI", "AX T1"), "", "U5_no_evidence")
    def test_no_inheritance_for_animals(self): self.check(run("pdmr_bl0293_f563", None, "NCI PDMR Tumor Characterization", "Treated", "Mouse"), "", "U5_no_evidence")
    # misleading metadata
    def test_trial_tspine(self): self.check(run("ispy2", "TSPINE", "ISPY2_MRI_T0"), "breast", "D40", overridden_fields="BodyPartExamined", reported_regions_tag="spine")
    def test_tspine_kept_elsewhere(self): self.check(run("cmb_mml", "TSPINE", "MRI_tspine"), "spine", "D20")
    def test_sarcoma_protocol_name(self): self.check(run("qin_sarcoma", "SHOULDER", "Orthro-Sarcoma^Newest Sarcoma Hip", "DCE"), "upper_limb", "D30", overridden_fields="StudyDescription")
    def test_constant_tag_yields(self): self.check(run("tcga_kirc", "KIDNEY", "MRI PELVIS wo&w"), "pelvis", "D32", overridden_fields="BodyPartExamined")
    def test_constant_tag_is_labelled(self): self.check(run("tcga_kirc", "KIDNEY", "Outside Read"), "abdomen", "D31", evidence_type="constant_tag_only", inferred_imaging_focus="")
    def test_pelvic_coil(self): self.assertEqual(run("ispy1", "BREAST", "MR BREAST", "PELVIC,Sag,3D,SPGR")["inferred_regions"], "breast")
    # post-audit refinements (version 0.3)
    def test_jb_is_read_only_in_two_named_exams(self):
        self.check(run("cptac_ccrcc", None, "MR JB", "Resp- Ax DWI B=200"), "abdomen", "D32", evidence_type="study_text_only", collection_rules="T-CCRCC-JB", reported_regions_study="", inferred_imaging_focus="")
        self.check(run("cptac_pda", None, "MR - JB I PRZ. Z", "Screen Save"), "abdomen", "D32", collection_rules="T-PDA-JB")
        for a in (("cptac_ucec", None, "MR JB"), ("cmb_crc", None, "MR JB"), ("cptac_pda", None, "MR JB"), ("cptac_ccrcc", None, "MR - JB I PRZ. Z"), ("cptac_ccrcc", None, "MR JB KNEE2"), ("cptac_ccrcc", None, None, "MR JB"), ("cptac_ccrcc", None, "JB")):
            self.assertNotIn("abdomen", run(*a)["inferred_regions"], a)
    def test_jb_yields_to_series_text(self): self.check(run("cptac_ccrcc", None, "MR JB", "COR PELVIS"), "pelvis", "D11", collection_rules="")
    def test_scope_tag_gives_candidates_only(self):
        for s in ("ABDOMEN_PELVIS_AUTO_BH", "ABDOMEN_PELVIS__NEWPERITONEUM__SEE_NOTE"):
            self.check(run("eay131", "ABDOMENPELVIS", s, "COR_T2_haste_bh"), "", "U1_multi_region_study", candidate_regions="abdomen; pelvis", reported_regions_tag="abdomen; pelvis", collection_rules="S-EAY131-ABDOMENPELVIS", classification_status="unresolved")
            self.check(run("eay131", "ABDOMENPELVIS", s, "t2_haste_tra_mbh_PELVIS"), "pelvis", "D10", collection_rules="")
            self.check(run("eay131", "ABDOMENPELVIS", s, "SAG_LAVA_XV_ABDPELV"), "abdomen; pelvis", "D10", multi_region_basis="explicitly_named")
    def test_scope_rule_is_limited(self):
        self.check(run("covid_19_ny_sbu", "ABDOMENPELVIS", "MRI ABD WO IV CONT", "COR T2"), "abdomen", "D21", possible_additional_regions="pelvis")
        self.check(run("eay131", "ABDOMENPELVIS", "MRI_Abdomen", "COR T2"), "abdomen", "D21"); self.check(run("cmb_lca", "HEADNECK", "mri_headneck", "AX T1"), "head; neck", "D20")
    def test_coded_exams_never_use_the_tag(self):
        for s in ("PJN", None, "TRICKS MRA", "Maximum_Intensity_Projection"):
            self.check(run("tcga_kirc", "KIDNEY", "pe/6516", s), "", "U6_undocumented_exam_code", candidate_regions="abdomen; pelvis", evidence_type="none", tag_demoted_as_constant=True, reported_focus_tag="kidney", inferred_imaging_focus="")
        self.check(run("tcga_lihc", "LIVER", "he/37280", "Ax Flair"), "", "U6_undocumented_exam_code", candidate_regions="head; abdomen")
    def test_coded_exam_blocks_every_fallback(self):
        ev = C.usable("tcga_kirc", "KIDNEY", "pe/6516", "PJN")
        for tag in (ev[0]["BodyPartExamined"], C.read_tag("KIDNEY")):                # also if the tag were not demoted (D30)
            for c in ("tcga_kirc", "ispy2"):                                          # also if a protocol existed (D40)
                r = C.decide(c, {**ev[0], "BodyPartExamined": tag}, ev[1], ev[3]); self.assertEqual((r[0], r[2]), (frozenset(), "U6_undocumented_exam_code"))
    def test_coded_exam_rule_is_limited(self):
        self.check(run("tcga_kirc", "KIDNEY", "pe/6516", "pelvis scout"), "pelvis", "D11"); self.check(run("tcga_kirc", "KIDNEY", "ab/5589", "localizer"), "abdomen", "D31")
        self.check(run("tcga_kirc", "KIDNEY", "he/37280", "Ax Flair"), "abdomen", "D31"); self.check(run("tcga_lihc", "LIVER", "pe/6516", "PJN"), "abdomen", "D31"); self.check(run("tcga_kirc", "KIDNEY", "pe/65160", "PJN"), "abdomen", "D31")
    # objects
    def test_phantoms(self):
        self.check(run("gbm_dsc_mri_dro", "PHANTOM", "GBM DSC DRO b0", species="Computational Phantom"), "", "D00", classification_status="not_applicable")
        self.assertEqual(run("mri_dir", None, "Porcine Phantom", species="x")["object_type"], "physical_phantom"); self.assertEqual(run("mri_dir", None, "MRI HEAD WITHOUT CON", species="x")["object_type"], "synthetic")
    def test_unknown_tag_value_stops(self):
        with self.assertRaises(ValueError): run("cmb_lca", "NEWVALUE")


class Substrings(unittest.TestCase):
    """Texts that contain anatomical letters but do not name anatomy."""
    NONE = ["t2_spinecho_tra", "T2 FAST SPIN ECHO", "SPC tra", "t1_space", "HEAD COIL", "CTLMID", "breathhold", "BREATH HOLD", "free breathing", "abduction view", "cropped", "opp phase", "T1 T2 ax", "chemical shift", "shipment", "swarm", "alarm", "legacy", "earlier",
            "linear", "year 1", "handheld", "footer", "headroom view", "rectal coil", "t1_vibe_dorsal", "spectroscopy", "uterus removed", "Tsplit", "lspgr", "relativity", "organ dose", "protocol", "endocoil", "ISPY2_MRI_T0", "6667 acrin", "MR JB", ""]
    def test_no_false_region(self):
        for s in self.NONE:
            with self.subTest(s): self.assertEqual((sorted(C.read_text(s).regions), C.read_text(s).ambiguous), ([], []))
    PAIRS = {"gallbladder": [], "Dyn_106_liver_only_no_kidneys": ["abdomen"], "adrenal": ["abdomen"], "MRI NECK SPINE W/O DYE": ["spine"], "COR HEAD MRCP": ["abdomen"], "Sag_STIR_C1_T6": ["spine"], "MR_Skull_MidThigh": [], "cervical cancer": ["pelvis"],
             "K9 SPINE": ["spine"], "GREAST": ["breast"], "BRAIN/SPINE": ["head", "spine"], "IRM Extremites Gauche Epaule": ["upper_limb"], "MRI LOWER EXTREMITY": ["lower_limb"], "Avanto RoutineHead": ["head"], "SSFSE (BILIARY TREE)": ["abdomen"]}
    def test_expected_region(self):
        for s, e in self.PAIRS.items():
            with self.subTest(s): self.assertEqual(sorted(C.read_text(s).regions), sorted(e))
    def test_liver_only_focus(self): self.assertEqual(run("eay131", None, "MRI ABDOMEN", "Dyn_106_liver_only_no_kidneys")["inferred_imaging_focus"], "liver")


class Config(unittest.TestCase):
    def test_references(self):
        R, T = set(C.region_order), set(C.target_order)
        for t in C.terms:
            self.assertLessEqual(set(t.get("regions", [])), R)
            if "target" in t:
                self.assertIn(t["target"], T)
                if t["regions"]: self.assertEqual(set(t["regions"]) , set(t["regions"]) & C.target_regions[t["target"]])
            for r, g in t.get("options", []): self.assertIn(r, R); self.assertTrue(not g or g in T)
        for v in C.terms_cfg["body_part_examined"].values(): self.assertLessEqual(set(v), set(C.term))
        ids = [r["id"] for k in KINDS for r in C.coll[k]]
        self.assertEqual(len(ids), len(set(ids)))
    def test_snomed_codes_in_annex_L(self):
        with open(ROOT.parent / "02B1a_anatomical_metadata_exploration/reference/dicom_ps3_16_annex_L_body_part_terms.csv", encoding="utf-8") as f: codes = {r["snomed_ct"] for r in csv.DictReader(f)}
        for c in [r["snomed"] for r in C.tax["region"]] + [v[2] for v in C.tax["target"].values()]:
            if c: self.assertIn(c, codes)
    def test_protocol_never_rests_on_disease_only(self):
        ctx = pd.read_csv(ROOT.parent / "02B1a_anatomical_metadata_exploration/collection_anatomical_context.csv").set_index("collection_id").documentation_level
        for c in C.protocol: self.assertNotEqual(ctx[c], "disease or tumour organ only", c)


class Output(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = pd.read_parquet(OUT)
        cls.p = duckdb.sql(f"SELECT collection_id, PatientID, StudyInstanceUID, SeriesInstanceUID, BodyPartExamined, StudyDescription, SeriesDescription FROM read_parquet('{STEP2A.as_posix()}', file_row_number=true) ORDER BY file_row_number").df()
    def test_step2a_unchanged(self): self.assertEqual(hashlib.sha256(STEP2A.read_bytes()).hexdigest(), STEP2A_SHA)
    def test_population_preserved(self):
        self.assertEqual(len(self.o), 127798); self.assertTrue(self.o.SeriesInstanceUID.is_unique)
        for c in self.p.columns: self.assertTrue((self.o[c].fillna("\0") == self.p[c].fillna("\0")).all(), c)
    def test_status_is_consistent(self):
        o = self.o; inf = o.classification_status == "inferred"
        self.assertTrue(((o.inferred_regions != "") == inf).all()); self.assertTrue(((o.evidence_type != "none") == inf).all())
        self.assertTrue(((o.unresolved_reason != "") == (o.classification_status == "unresolved")).all()); self.assertTrue((o.verified_anatomical_coverage == "unknown").all())
    def test_multi_region_basis_is_complete(self): self.assertTrue(((self.o.multi_region_basis != "") == (self.o.n_inferred_regions > 1)).all())
    def test_reported_focus_is_never_lost(self):
        for k in ("tag", "study", "series"):
            for a, b, c in set(zip(self.o[f"reported_focus_{k}"], self.o.inferred_imaging_focus, self.o.reported_focus_not_adopted)): self.assertLessEqual(set(filter(None, a.split("; "))), set(b.split("; ")) | set(c.split("; ")))
    def test_every_rule_id_is_documented(self):
        known = set(C.dec["decision"]) | set(C.dec["unresolved"]) | set(C.dec["caution"]) | {"O-SPECIES"} | {r["id"] for k in KINDS for r in C.coll[k]} | {f"{f}:{t}" for f in ("TAG", "STUDY", "SERIES") for t in C.term}
        used = {x for v in self.o.applied_rules.unique() for x in v.split(" | ")}; self.assertEqual(used - known, set())
        self.assertTrue(all(a.split(" | ")[-1 - a.endswith("W_MIXED_STUDY")] == r for a, r in set(zip(self.o.applied_rules, self.o.decision_rule))))
    def test_every_collection_rule_is_used(self):
        used = {x for v in self.o.applied_rules.unique() for x in v.split(" | ")}
        for k in KINDS:
            for r in C.coll[k]: self.assertIn(r["id"], used)
    def test_constant_tags_are_constant(self):
        for c in C.constant: self.assertEqual(self.p[self.p.collection_id == c].BodyPartExamined.replace("", None).dropna().nunique(), 1, c)
    def test_only_the_98_planned_series_differ_from_v02(self):
        self.assertEqual(hashlib.sha256(V02.read_bytes()).hexdigest(), "eeb65675f41cbe2e5caa7d6f46b55450690f4e7b4233b67445c264e81378845d")
        v = pd.read_parquet(V02); self.assertEqual(list(v.columns), list(self.o.columns)); self.assertTrue((v.SeriesInstanceUID == self.o.SeriesInstanceUID).all())
        diff = pd.Series(False, index=v.index)
        for c in v.columns.drop("classification_version"): diff |= ~((v[c] == self.o[c]) | (v[c].isna() & self.o[c].isna())).fillna(False).astype(bool)
        rule = self.o.collection_rules.str.contains(r"(?:^|; )[TSX]-"); self.assertTrue((diff == rule).all())
        self.assertEqual(self.o[rule].collection_rules.str.extract(r"([TSX]-[A-Z0-9-]+)")[0].value_counts().to_dict(), {"S-EAY131-ABDOMENPELVIS": 38, "X-KIRC-PE6516": 22, "T-PDA-JB": 21, "T-CCRCC-JB": 16, "X-LIHC-HE37280": 1})
    def test_rerun_is_identical(self):
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / "again.parquet"; subprocess.run([sys.executable, "-I", str(ROOT / "scripts/01_classify.py"), str(q)], check=True, capture_output=True)
            self.assertEqual(hashlib.sha256(q.read_bytes()).hexdigest(), hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main(verbosity=1)
