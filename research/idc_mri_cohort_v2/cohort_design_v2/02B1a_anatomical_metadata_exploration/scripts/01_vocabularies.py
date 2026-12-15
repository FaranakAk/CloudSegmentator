"""Vocabularies of BodyPartExamined, StudyDescription and SeriesDescription (original values kept)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *

df = load(); N = len(df)
dicom = pd.read_csv(REF / "dicom_ps3_16_annex_L_body_part_terms.csv")
terms = {}
for r in dicom.itertuples():
    if isinstance(r.body_part_examined, str):
        terms.setdefault(r.body_part_examined, (r.table, r.code_meaning, r.snomed_ct))


def vocab(col):
    g = df.assign(v=df[col].fillna("<NULL or empty>")).groupby("v")
    o = g.agg(n_series=("v", "size"), n_studies=("StudyInstanceUID", "nunique"), n_patients=("patient_key", "nunique"),
              n_collections=("collection_id", "nunique")).reset_index()
    o.insert(2, "pct_of_all_series", (100 * o.n_series / N).round(4))
    top = df.assign(v=df[col].fillna("<NULL or empty>")).groupby(["v", "collection_id"]).size().reset_index(name="n")
    top = top.sort_values(["v", "n", "collection_id"], ascending=[True, False, True])
    tot = top.groupby("v").n.transform("sum")
    top["t"] = top.collection_id + " (" + top.n.astype(str) + ")"
    o = o.merge(top.groupby("v").t.apply(lambda s: "; ".join(s.head(5)) + (f"; +{len(s)-5} more" if len(s) > 5 else "")).rename("collections").reset_index(), on="v")
    o = o.merge((top.groupby("v").n.max() / top.groupby("v").n.sum() * 100).round(1).rename("pct_in_largest_collection").reset_index(), on="v")
    return o.sort_values(["n_series", "v"], ascending=[False, True]).reset_index(drop=True)


GRAN = {"BREAST": "organ", "PROSTATE": "organ", "KIDNEY": "organ", "LIVER": "organ", "BLADDER": "organ", "PANCREAS": "organ",
        "UTERUS": "organ", "RECTUM": "organ", "OVARY": "organ", "BRAIN": "organ", "EAR": "organ", "CERVIX": "organ", "ABDOMEN": "region",
        "PELVIS": "region", "HEAD": "region", "CHEST": "region", "SKULL": "bone or joint", "EXTREMITY": "unspecific limb",
        "LOWERLIMB": "region", "THIGH": "limb segment", "CALF": "limb segment", "SHOULDER": "bone or joint", "KNEE": "bone or joint",
        "ELBOW": "bone or joint", "HIP": "bone or joint", "FEMUR": "bone or joint", "ANKLE": "bone or joint", "HEADNECK": "combined regions",
        "ABDOMENPELVIS": "combined regions", "TSPINE": "spine level", "CSPINE": "spine level", "LSPINE": "spine level", "SPINE": "spine (no level)",
        "TLSPINE": "spine, several levels", "LSSPINE": "spine, several levels", "WHOLEBODY": "whole body", "IAC": "sub-organ structure",
        "OPTICCANAL": "sub-organ structure", "PHANTOM": "not anatomical", "UNKNOWN": "not anatomical", "OTHER": "not anatomical"}
b = vocab("bpe").rename(columns={"v": "BodyPartExamined"})
b["pct_of_nonmissing"] = [None if v.startswith("<") else pct(n, int(df.bpe.notna().sum()), 3) for v, n in zip(b.BodyPartExamined, b.n_series)]
b["level_of_detail"] = b.BodyPartExamined.map(GRAN).fillna("missing")
b["dicom_annex_L_term"] = b.BodyPartExamined.map(lambda v: v in terms)
b["dicom_annex_L_meaning"] = b.BodyPartExamined.map(lambda v: terms[v][1] if v in terms else "")
b["dicom_annex_L_snomed_ct"] = b.BodyPartExamined.map(lambda v: terms[v][2] if v in terms else "")
b["mention_groups_for_comparison"] = b.BodyPartExamined.map(lambda v: "" if v.startswith("<") else join(groups(v)))
# value may have been merged from other raw strings by IDC's curation (see report section 2.1)
cur = pd.read_csv(REF / "idc_bodypart_curation_map.csv").groupby("curated_value").raw_value.apply("; ".join)
b["raw_strings_idc_maps_to_this_value"] = b.BodyPartExamined.map(cur).fillna("")
save(b, OUT / "body_part_vocabulary.csv")


def describe(o, name):
    null = o.v.str.startswith("<NULL")
    o["content_type"] = [("missing" if n else content_type(v)) for v, n in zip(o.v, null)]
    o["anatomical_terms"] = [("" if n else "; ".join(concepts(v))) for v, n in zip(o.v, null)]
    o["mention_groups_for_comparison"] = [("" if n else join(groups(v))) for v, n in zip(o.v, null)]
    o["n_mention_groups"] = [0 if n else len(groups(v)) for v, n in zip(o.v, null)]
    o["laterality_terms"] = [("" if n else "; ".join(k for k, rx in LAT if rx.search(norm(v)))) for v, n in zip(o.v, null)]
    o["non_english"] = [("" if n else "; ".join(k for k, rx in LANG if rx.search(norm(v)))) for v, n in zip(o.v, null)]
    o["normalised_text"] = ["" if n else norm(v) for v, n in zip(o.v, null)]
    return o.rename(columns={"v": name})


s = describe(vocab("study_desc"), "StudyDescription"); save(s, OUT / "study_description_vocabulary.csv")
d = describe(vocab("series_desc"), "SeriesDescription"); save(d, OUT / "series_description_vocabulary.csv")

# raw-value sizes and content types, by distinct value and by series
rows = []
for name, o in [("StudyDescription", s), ("SeriesDescription", d)]:
    for t, g in o.groupby("content_type"):
        rows.append({"field": name, "content_type": t, "n_distinct_values": 0 if t == "missing" else len(g),
                     "pct_distinct_values": None if t == "missing" else pct(len(g), int((o.content_type != "missing").sum())),
                     "n_series": int(g.n_series.sum()), "pct_series": pct(g.n_series.sum(), N)})
save(pd.DataFrame(rows), SUP / "description_content_types.csv")
# spelling and formatting variants: distinct raw values that collapse to one normalised string
rows = []
for name, o in [("StudyDescription", s), ("SeriesDescription", d)]:
    o = o[o.content_type != "missing"]
    v = o.groupby("normalised_text").agg(n_variants=(name, "size"), n_series=("n_series", "sum"), variants=(name, lambda x: " | ".join(x.head(8)))).reset_index()
    v = v[v.n_variants > 1].sort_values(["n_variants", "n_series", "normalised_text"], ascending=[False, False, True]); v.insert(0, "field", name); rows.append(v)
    print(name, "distinct", len(o), "normalised", o.normalised_text.nunique(), "hapax values", (o.n_series == 1).sum(),
          "single-collection values", (o.n_collections == 1).sum())
save(pd.concat(rows), SUP / "description_formatting_variants.csv")
# term frequencies
rows = []
for c, g, p, note in LEXICON:
    r = {"term_concept": c, "mention_group": g}
    for f, o, col in [("BodyPartExamined", b[b.level_of_detail != "missing"], "BodyPartExamined"), ("StudyDescription", s, "StudyDescription"), ("SeriesDescription", d, "SeriesDescription")]:
        h = o[[c in concepts(v) and not v.startswith("<NULL") for v in o[col]]]
        r[f"{f}_distinct_values"], r[f"{f}_series"] = len(h), int(h.n_series.sum())
    r["pattern"], r["note"] = p, note
    rows.append(r)
save(pd.DataFrame(rows), SUP / "anatomical_term_frequencies.csv")
