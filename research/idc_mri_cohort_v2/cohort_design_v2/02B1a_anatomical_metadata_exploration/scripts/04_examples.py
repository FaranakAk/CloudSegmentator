"""Systematic illustrative examples. Every category has a written selection rule; within a category, series are
ordered by SHA-256 of 'step2b1a|' + SeriesInstanceUID and taken one per collection first, up to 5 (no manual picking)."""
import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *

df = load()
ci = collections().set_index("collection_id")
ext = pd.read_parquet(SUP / "physical_extent_regular_human_series.parquet").set_index("SeriesInstanceUID")
ann = pd.read_csv(SUP / "annotated_mr_series_anatomy.csv").set_index("SeriesInstanceUID")
df["h"] = [hashlib.sha256(("step2b1a|" + u).encode()).hexdigest() for u in df.SeriesInstanceUID]
df["bs"], df["sd"] = [[relation(a, b) for a, b in zip(df[x], df[y])] for x, y in (("b_grp", "s_grp"), ("s_grp", "d_grp"))]
df["sn"], df["dn"] = df.study_desc.map(norm), df.series_desc.map(norm)
df["tl"] = df.tumor_locations.map(lambda t: tuple(groups(t)))
df["ag"] = df.SeriesInstanceUID.map(ann.ann_groups).fillna("")
organ = {"BREAST", "PROSTATE", "KIDNEY", "LIVER", "BLADDER", "PANCREAS", "UTERUS", "RECTUM", "OVARY", "CERVIX", "BRAIN"}
hum = df.species == "Human"
anyg = df.b_grp.map(bool) | df.s_grp.map(bool) | df.d_grp.map(bool)
tl_rel = [relation(a, tuple(set(b) | set(c))) for a, b, c in zip(df.tl, df.b_grp, df.s_grp)]
mis = r"greast|bresast|\bbreas\b|\bbrea\b|\bbreat\b|billiary|cholangopanc|myometr.*x|breamr"
CAT = [
 ("multi-region description", "human; StudyDescription mentions two or more coarse groups", hum & (df.s_grp.map(len) >= 2) & ~df.s_grp.map(lambda g: "whole body" in g),
  "The request covered several regions", "Which of them this individual series covers"),
 ("whole body", "human; whole-body term in BodyPartExamined or StudyDescription", hum & (df.b_grp.map(lambda g: "whole body" in g) | df.s_grp.map(lambda g: "whole body" in g)),
  "The examination was described as whole body (or cadaver)", "Whether this series is one station, one region or a composed volume"),
 ("organ-specific BodyPartExamined", "human; BodyPartExamined is a single organ", hum & df.bpe.isin(organ), "The organ of interest recorded for the series", "The field of view, which usually includes neighbouring anatomy"),
 ("non-human", "species is Mouse or Canine", df.species.isin(["Mouse", "Canine"]), "Reported region of an animal", "Any correspondence with human anatomy or scale"),
 ("phantom or synthetic", "IDC species contains 'Phantom'", df.species.fillna("").str.contains("Phantom"), "The object is a phantom or simulation", "Patient anatomy"),
 ("ambiguous 'thoracic' or 'cervical'", "human; 'thoracic' or 'cervical' in a description without the word spine", hum & ((df.sn + " | " + df.dn).str.contains(r"\bthoracic\b|\bcervical\b")) & ~((df.sn + " " + df.dn).str.contains("spine|spinal")),
  "A thoracic or cervical site", "Whether spine, chest wall, thorax or uterine cervix is meant"),
 ("unspecified limb", "human; BodyPartExamined EXTREMITY", hum & (df.bpe == "EXTREMITY"), "Some limb, according to the tag", "Which limb or segment; in ea1141 the studies are breast exams"),
 ("conflict: BodyPartExamined vs StudyDescription", "no overlap between the mentioned groups", df.bs == "no overlap", "The two fields disagree", "Which field is right (only image or annotation evidence can decide)"),
 ("conflict: StudyDescription vs SeriesDescription", "no overlap between the mentioned groups", df.sd == "no overlap", "The series may differ from the study request", "Which one describes the imaged region"),
 ("field contradicted by annotation", "annotated structure and BodyPartExamined have no overlap", [bool(a) and relation(b, tuple(a.split(" + "))) == "no overlap" for a, b in zip(df.ag, df.b_grp)],
  "A segmentation of another region references this series", "Extent of coverage; many segmentations are automatic"),
 ("reported region differs from tumour location", "human; single known IDC tumour location group has no overlap with BodyPartExamined and StudyDescription", hum & df.tl.map(len).eq(1) & pd.Series([r == "no overlap" for r in tl_rel], index=df.index),
  "A region other than the primary tumour site was reported", "Why (for example staging or metastasis search)"),
 ("BodyPartExamined missing, StudyDescription informative", "BodyPartExamined empty; StudyDescription has an anatomical word", df.bpe.isna() & df.s_grp.map(bool), "Region requested for the study", "Region covered by the series"),
 ("no anatomical word in any field", "no recognised anatomical word in the three fields", ~anyg, "Only collection context suggests the region", "Any region, at series level"),
 ("BodyPartExamined not anatomical", "BodyPartExamined is UNKNOWN or OTHER", df.bpe.isin(["UNKNOWN", "OTHER"]), "Nothing from this field", "The region; other fields may tell"),
 ("acquisition-only SeriesDescription", "human; SeriesDescription has acquisition terms only, StudyDescription has an anatomical word", hum & (df.d_type == "acquisition or processing terms only") & df.s_grp.map(bool), "Sequence and plane", "Anatomy of the series itself"),
 ("non-English description", "Dutch, Polish, Portuguese, French or transliterated Russian term", (df.sn + " " + df.dn).map(lambda t: any(rx.search(t) for _, rx in LANG)), "A region, after translation", "Correct reading without the language lexicon"),
 ("misspelled anatomical term", "known misspelling in a description", (df.sn + " " + df.dn).str.contains(mis), "Probable intended region", "Nothing more than the correctly spelled term would"),
 ("derived or cropped volume", "SeriesDescription contains 'crop', 'subtract', 'ADC', 'MIP' or 'mask'", hum & df.dn.str.contains(r"crop|subtract|\badc\b|\bmip\b|\bmask\b"), "The series is processed from another series", "Full coverage of the source acquisition"),
]
rows = []
for name, rule, m, yes, no in CAT:
    x = df[pd.Series(list(m), index=df.index).astype(bool)].sort_values("h"); tot, nc = len(x), x.collection_id.nunique()
    first = x.drop_duplicates("collection_id"); pick = pd.concat([first, x.drop(first.index)]).head(5)
    for r in pick.itertuples():
        e = ext.loc[r.SeriesInstanceUID] if r.SeriesInstanceUID in ext.index else None
        rows.append({"category": name, "selection_rule": rule, "n_series_meeting_rule": tot, "n_collections_meeting_rule": nc, "collection_id": r.collection_id, "PatientID": r.PatientID, "StudyInstanceUID": r.StudyInstanceUID,
            "SeriesInstanceUID": r.SeriesInstanceUID, "species": r.species, "idc_tumor_locations": r.tumor_locations, "BodyPartExamined": r.BodyPartExamined, "StudyDescription": r.StudyDescription, "SeriesDescription": r.SeriesDescription,
            "mentions_BodyPartExamined": join(r.b_grp), "mentions_StudyDescription": join(r.s_grp), "mentions_SeriesDescription": join(r.d_grp), "instance_count": r.instanceCount,
            "extent_SI_mm": None if e is None else e.SI, "extent_LR_mm": None if e is None else e.LR, "extent_AP_mm": None if e is None else e.AP, "annotated_anatomy_group": r.ag,
            "metadata_suggest": yes, "metadata_do_not_establish": no})
    print(f"{name}: {tot} series, {nc} collections, {len(pick)} examples")
save(pd.DataFrame(rows), OUT / "anatomical_metadata_examples.csv")
