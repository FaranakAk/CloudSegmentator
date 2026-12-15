"""Anatomical context of the 72 MRI collections: measured metadata + documented context (hand-read sources).

DOC entries were written after reading the official IDC collection descriptions (collections_index,
idc-index-data 25.1.1; all 72) and, where marked T:<slug>, the TCIA collection page (17 pages).
They describe what the source states. 'not stated' means no imaged region or coverage was found in the text read.
doc_level: P = imaging protocol or coverage described; R = imaged region/organ named for the MRI; D = only disease or organ of the tumour.
relation (clinical target vs imaged region, as suggested by metadata; not verified on images):
  A organ/region target, same region reported;  B organ target, field of view of the surrounding region reported;
  C several regions, some unrelated to the primary tumour site;  D reported region differs from primary tumour site;
  E target is a systemic, varied or multi-site disease;  N not a patient anatomy question (phantom or synthetic).
  M mouse or animal model: tumour origin site differs from or does not describe the imaged region.
usefulness of context for anatomy: high / partial / low
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *

ISPY = "Trial and visit names (ISPY2_MRI_T0-T3) in StudyDescription; series prefixed 'ISPY2:' / 'ACRIN-6698:'; 'VOLSER' = derived volume; 'uni-lateral cropped' / 'bi-lateral' state derived coverage"
CMB = "Standard-of-care exams; StudyDescription usually names the region (MRI_brain, MRI_tspine); underscore style"
PD = "One generic StudyDescription ('NCI PDMR Tumor Characterization'); no anatomy in either description"
CP = "Clinical exam names, partly Polish (miednica = pelvis, jamy brzusznej / brzuch = abdomen); varied sites"
TC = "Retrospective clinical exams from several sites; region usually in StudyDescription"
VS = "Time-point codes (_t1of3) before free text; 'IAMS' = internal auditory meatus; many 'External Images for PACS'"
DOC = {  # collection: (doc_level, documented anatomy / protocol, page, relation, usefulness, naming convention)
"acrin_6698": ("P", "Breast DWI and DCE; axial, prone, dedicated breast coil, full bilateral coverage; derived DCE packages are single-breast ipsilateral crops", "T:acrin-6698", "A", "high", ISPY),
"acrin_contralateral_breast_mr": ("R", "Breast MRI of both breasts in unilateral cancer (ACRIN 6667); coverage per series not stated", "T:acrin-contralateral-breast-mr", "A", "high", "Trial number and side in descriptions (6667, CONTRA, BILAT/ATTN LEFT); BR / MRM abbreviations; site code 66671F"),
"acrin_nsclc_fdg_pet": ("D", "PET/CT trial in lung cancer; role or region of the MR series not stated", "T:acrin-nsclc-fdg-pet", "D", "low", "StudyDescription names BRAIN although the tumour location is Lung"),
"advanced_mri_breast_lesions": ("R", "Breast MRI sessions, standard DCE and T2 protocol, 1.5T; coverage not stated", "", "A", "high", "One breast StudyDescription; series names are sequence names"),
"breast_mri_nact_pilot": ("R", "Serial breast DCE MRI during neoadjuvant chemotherapy; coverage not stated", "", "A", "high", "Derived series named by arithmetic on series numbers, e.g. (13643/3/1)+(13643/3/1)"),
"cc_tumor_heterogeneity": ("D", "Serial functional imaging of cervical cancer; coverage not stated", "T:cc-tumor-heterogeneity", "B", "high", "Visit codes MR1/MR2/MR3 only"),
"cmb_aml": ("D", "Not stated", "", "D", "low", CMB), "cmb_brca": ("D", "Not stated", "", "C", "low", CMB + "; 'MR_Skull_MidThigh'"),
"cmb_crc": ("D", "Not stated", "", "C", "low", CMB), "cmb_gec": ("D", "Not stated", "", "C", "low", CMB + "; StudyDescription whole body, BodyPartExamined ABDOMEN"),
"cmb_lca": ("D", "Not stated", "", "C", "low", CMB), "cmb_mel": ("D", "Not stated", "", "E", "low", CMB), "cmb_mml": ("D", "Not stated", "", "E", "low", CMB + "; spine levels"),
"cmb_ov": ("D", "Not stated", "", "B", "partial", CMB), "cmb_pca": ("D", "Not stated", "", "C", "partial", CMB),
"covid_19_ny_sbu": ("R", "Description names chest radiographs, chest CT and brain MRI; the MR metadata name only abdomen", "T:covid-19-ny-sbu", "D", "low", "Region named in StudyDescription"),
"cptac_ccrcc": ("D", "Not stated", "", "B", "partial", CP), "cptac_cm": ("D", "Not stated", "", "D", "low", CP), "cptac_luad": ("D", "Not stated", "", "D", "low", CP),
"cptac_pda": ("D", "Not stated", "", "B", "partial", CP), "cptac_sar": ("D", "Not stated; tumour sites listed for the collection only, not per patient", "", "C", "low", CP), "cptac_ucec": ("D", "Not stated", "", "B", "partial", CP),
"duke_breast_cancer_mri": ("R", "Breast DCE MRI; coverage not stated in the description", "", "A", "high", "Breast in StudyDescription; sequence names in SeriesDescription"),
"ea1141": ("R", "Abbreviated breast MRI screening; coverage not stated", "", "A", "high", "Vendor exam codes (BREAST^LESION); BodyPartExamined EXTREMITY or CHEST in some breast studies"),
"eay131": ("D", "Not stated; about 45 cancer types", "", "E", "low", "Exam names with underscores; region usually named (MR_ABDOMEN_...); some codes ('4', 'MR')"),
"gbm_dsc_mri_dro": ("R", "Digital reference object of brain tumour perfusion; simulated", "", "N", "high", "Simulation parameters in both descriptions; BodyPartExamined PHANTOM"),
"icdc_glioma": ("R", "Canine brain radiology", "", "C", "partial", "Veterinary terms: DORSAL = imaging plane, not dorsal spine; head, spine and neck exams"),
"ispy1": ("P", "Unilateral sagittal acquisition over the symptomatic breast, 16-18 cm field of view; some sites bilateral", "T:ispy1", "A", "high", "Site billing names; BR, RT/LT; 'HUP5 PROTOCOLS^NECK' and coil names 'CTLMID', 'PELVIC' are not anatomy"),
"ispy2": ("P", "Axial, prone, dedicated breast coil, full bilateral coverage; derived DCE packages are single-breast ipsilateral crops", "T:ispy2", "A", "high", ISPY),
"mouse_astrocytoma": ("D", "Genetically engineered mouse models of astrocytoma; region not stated", "", "A", "high", "Model group codes ('Group-487 Cells')"),
"mouse_mammary": ("D", "Mouse breast cancer; IDC tumour location is 'Abdomen' without explanation", "T:mouse-mammary", "M", "partial", "BodyPartExamined ABDOMEN, StudyDescription mammary"),
"mri_dir": ("P", "Porcine phantom (head and neck set-up) and synthetic human head-neck MRI", "T:mri-dir", "N", "partial", "Two object types in one collection; StudyDescription separates them"),
"nlm_visible_human_project": ("R", "Cadavers, whole body in several stations", "", "A", "high", "SeriesDescription names the station (head, thorax, legs)"),
"pdmr_292921_168_r": ("D", "Mouse xenograft (pancreatic origin); imaged region not stated", "", "M", "low", PD), "pdmr_425362_245_t": ("D", "Mouse xenograft (melanoma); imaged region not stated", "", "M", "low", PD),
"pdmr_521955_158_r4": ("D", "Mouse xenograft (pancreatic origin); imaged region not stated", "", "M", "low", PD), "pdmr_833975_119_r": ("D", "Mouse xenograft (pancreatic origin); imaged region not stated", "", "M", "low", PD),
"pdmr_997537_175_t": ("D", "Mouse xenograft (colon origin); imaged region not stated", "", "M", "low", PD), "pdmr_bl0293_f563": ("D", "Mouse xenograft (bladder origin); imaged region not stated", "", "M", "low", PD),
"pdmr_texture_analysis": ("D", "T2w MRI of 18 xenograft models; human origin sites (arm, bladder, liver ...) are not the imaged mouse region", "T:pdmr-texture-analysis", "M", "low", PD),
"prostate_3t": ("R", "Transversal T2w prostate MRI with pelvic phased-array coil", "", "B", "high", "Dutch exam name with institutional code"),
"prostate_diagnosis": ("R", "Prostate MRI with endorectal and phased-array coils, 1.5T", "", "B", "high", "Prostate in StudyDescription"),
"prostate_fused_mri_pathology": ("R", "3T prostate MRI", "", "B", "high", "Prostate in StudyDescription"),
"prostate_mri": ("R", "Prostate MRI with endorectal and phased-array coils, 3T", "", "B", "high", "Prostate in StudyDescription"),
"prostate_mri_us_biopsy": ("P", "T2w 14 x 14 cm field of view; DWI over a pelvic window; endorectal coil in a subset", "T:prostate-mri-us-biopsy", "B", "high", "BodyPartExamined PELVIS, PROSTATE, ABDOMEN or TSPINE for similar exams; 'MR ABD IMAGE IMPORT' = import label"),
"prostatex": ("P", "Prostate mpMRI at 3T without endorectal coil", "T:prostatex", "B", "high", "Dutch exam names ('MR prostaat kanker detectie') with institutional codes; perfusion split into one series per time point"),
"pseudo_phi_dicom_data": ("D", "De-identification test data with inserted synthetic identifiers; region not stated", "", "E", "low", "Too few series (10) to show a convention"),
"qin_breast": ("R", "Longitudinal PET/CT and quantitative breast MRI; coverage not stated", "", "A", "high", "Breast in StudyDescription"),
"qin_breast_02": ("R", "Multi-parametric breast MRI, research protocol; coverage not stated", "", "A", "high", "StudyDescription is a numeric code (2065_126240); no anatomy in any field"),
"qin_breast_dce_mri": ("R", "Breast DCE MRI at four visits; coverage not stated", "", "A", "high", "Breast in StudyDescription; one series per time point"),
"qin_prostate_repeatability": ("R", "Multiparametric prostate MRI, test-retest", "", "B", "high", "'PCAMPMRI' = prostate cancer mpMRI"),
"qin_sarcoma": ("P", "Sagittal DCE covering the entire tumour, 24-26 cm field of view; site per patient not stated", "T:qin-sarcoma", "C", "low", "Scanner protocol name 'Sarcoma Hip' reused for other sites; BodyPartExamined carries the specific site"),
"remind": ("R", "Pre- and intra-operative brain MRI", "", "A", "high", "Only 'Preop' / 'Intraop'; STEALTH = neuronavigation protocol"),
"rider_breast_mri": ("R", "Breast DWI, same-session repeat", "", "A", "high", "'coffee break exam - t+0 mins'"),
"rider_phantom_mri": ("P", "Gel tubes in a head coil", "T:rider-phantom-mri", "N", "high", "No anatomy; BodyPartExamined PHANTOM"),
"soft_tissue_sarcoma": ("P", "Sarcoma of the extremities; non-uniform protocols, mostly T1 axial", "T:soft-tissue-sarcoma", "C", "partial", "French and English; 'PET CT with registered MR' hides the region in half of the series"),
"tcga_blca": ("D", "Not stated", "", "B", "partial", TC + "; Portuguese"), "tcga_brca": ("D", "Not stated", "", "A", "high", TC), "tcga_cesc": ("D", "Not stated", "", "B", "partial", TC + "; Portuguese, transliterated Russian (malyi taz = lesser pelvis)"),
"tcga_kich": ("D", "Not stated", "", "B", "partial", TC), "tcga_kirc": ("D", "Not stated", "", "B", "partial", TC + "; codes such as 'pe/6516', 'ab/5589'"), "tcga_kirp": ("D", "Not stated", "", "B", "partial", TC),
"tcga_lihc": ("D", "Not stated", "", "B", "partial", TC), "tcga_ov": ("D", "Not stated", "", "B", "partial", TC), "tcga_prad": ("D", "Not stated", "", "B", "partial", TC), "tcga_read": ("D", "Not stated", "", "B", "partial", TC),
"tcga_sarc": ("D", "Not stated", "", "C", "low", TC), "tcga_ucec": ("D", "Not stated", "", "B", "partial", TC),
"upenn_gbm": ("R", "Brain mpMRI of glioblastoma", "T:upenn-gbm", "A", "high", "Brain named in most StudyDescriptions; BodyPartExamined HEADNECK, HEAD, BRAIN, CSPINE, OTHER, UNKNOWN or missing"),
"varepop_apollo": ("D", "Not stated", "", "C", "low", "Clinical exam names; region usually in StudyDescription"),
"vestibular_schwannoma_mc_rc": ("R", "Routine clinical T1 and T2 MRI of vestibular schwannoma from 10 sites; varied protocols", "T:vestibular-schwannoma-mc-rc", "B", "high", VS),
"vestibular_schwannoma_seg": ("R", "ceT1 and high-resolution T2 for Gamma Knife treatment of vestibular schwannoma", "", "B", "high", "'Avanto RoutineImage Guidance'; no anatomy in either description"),
}
LEVEL = {"P": "protocol or coverage described", "R": "imaged organ or region named", "D": "disease or tumour organ only"}
REL = {"A": "target and reported region agree", "B": "organ target; surrounding region reported or likely in the field of view", "C": "several reported regions, some beyond the primary tumour site",
       "D": "reported region differs from the primary tumour site", "E": "systemic, varied or multi-site target", "N": "phantom or synthetic data", "M": "animal model; tumour origin does not describe the imaged region"}

df = load(); ci = collections().set_index("collection_id")
assert set(DOC) == set(df.collection_id), set(DOC) ^ set(df.collection_id)
rows = []
top = lambda s, k: "; ".join(f"{a} ({n})" for a, n in s.value_counts().head(k).items())
for c, g in df.groupby("collection_id"):
    n = len(g); r = ci.loc[c]; d = DOC[c]
    anyg = [tuple(x for x in GROUP_ORDER if x in set(a) | set(b) | set(e)) for a, b, e in zip(g.b_grp, g.s_grp, g.d_grp)]
    has = [x for x in anyg if x]; vc = pd.Series([join(x) for x in has], dtype=object).value_counts()
    all_groups = pd.Series([y for x in anyg for y in x], dtype=object).value_counts()
    b = g.b_grp.map(bool).sum(); s = g.s_grp.map(bool).sum(); q = g.d_grp.map(bool).sum()
    rows.append({"collection_id": c, "n_series": n, "n_patients": g.patient_key.nunique(), "species": r.species, "idc_cancer_types": r.cancer_types, "idc_tumor_locations": r.tumor_locations,
        "documentation_level": LEVEL[d[0]], "documented_imaged_anatomy_or_protocol": d[1],
        "source": "IDC collections_index description (v25)" + (f"; https://www.cancerimagingarchive.net/collection/{d[2][2:]}/" if d[2] else ""),
        "pct_BodyPartExamined_present": pct(g.bpe.notna().sum(), n, 1), "BodyPartExamined_values": top(g.bpe.dropna(), 99),
        "pct_series_with_anatomical_word_BodyPartExamined": pct(b, n, 1), "pct_series_with_anatomical_word_StudyDescription": pct(s, n, 1), "pct_series_with_anatomical_word_SeriesDescription": pct(q, n, 1),
        "pct_series_with_anatomical_word_in_any_field": pct(len(has), n, 1), "mention_groups_over_all_fields": "; ".join(f"{a} ({k})" for a, k in all_groups.items()),
        "n_mention_groups": len(all_groups), "largest_mention_combination": vc.index[0] if len(vc) else "", "pct_of_series_with_mention_in_largest_combination": pct(vc.iloc[0], len(has), 1) if len(vc) else None,
        "n_distinct_StudyDescription": g.study_desc.nunique(), "n_distinct_SeriesDescription": g.series_desc.nunique(), "top_StudyDescriptions": top(g.study_desc.dropna(), 3), "top_SeriesDescriptions": top(g.series_desc.dropna(), 3),
        "tumour_location_vs_reported_region": REL[d[3]], "usefulness_of_collection_context_for_region": d[4], "naming_conventions": d[5]})
o = pd.DataFrame(rows).sort_values("n_series", ascending=False); assert o.n_series.sum() == len(df) and len(o) == 72
save(o, OUT / "collection_anatomical_context.csv")
for k in ["documentation_level", "tumour_location_vs_reported_region", "usefulness_of_collection_context_for_region"]:
    print(o.groupby(k).agg(n_collections=("n_series", "size"), n_series=("n_series", "sum")).to_string())
print(o[o.pct_series_with_anatomical_word_in_any_field < 50][["collection_id", "n_series", "pct_series_with_anatomical_word_in_any_field"]].to_string())
print("collections with >=3 groups", (o.n_mention_groups >= 3).sum())
