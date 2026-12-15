"""How the metadata fields relate: availability, agreement, conflicts, recoverability, coverage signals.

'Agreement' below means that two texts mention the same coarse group. It is not evidence that the
region was imaged. Annotation anatomy (DICOM SEG / RTSTRUCT that reference an MR series) is the only
image-derived check available without opening images; it shows that a structure is present in the
series, not that the series covers the whole region, and many annotations are automatic.
"""
import itertools
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import *
import numpy as np

df = load(); N = len(df)
IDX = Path.home() / "AppData/Local/IDC/idc_index_data/25.1.1"
F = {"b": "BodyPartExamined", "s": "StudyDescription", "d": "SeriesDescription"}
P = list(itertools.combinations("bsd", 2))

# 1. availability (any text) and presence of an explicit anatomical word, as combinations of the three fields
rows = []
for basis, test in [("non-empty value", lambda c: df[F[c]].fillna("").astype(str).str.strip() != ""), ("explicit anatomical word", lambda c: df[c + "_grp"].map(bool))]:
    k = pd.DataFrame({F[c]: test(c) for c in "bsd"}); k["collection_id"], k["StudyInstanceUID"], k["patient_key"] = df.collection_id, df.StudyInstanceUID, df.patient_key
    o = k.groupby(list(F.values())).agg(n_series=("collection_id", "size"), n_studies=("StudyInstanceUID", "nunique"), n_patients=("patient_key", "nunique"),
                                        n_collections=("collection_id", "nunique")).reset_index()
    o.insert(0, "basis", basis); o["pct_series"] = [pct(n, N) for n in o.n_series]
    rows.append(o.sort_values("n_series", ascending=False))
save(pd.concat(rows), SUP / "field_availability_combinations.csv")

# 2. pairwise relations
for a, b in P:
    df[a + b] = [relation(x, y) for x, y in zip(df[a + "_grp"], df[b + "_grp"])]
rows, rowsc, rowsx = [], [], []
for a, b in P:
    pair = f"{F[a]} vs {F[b]}"
    comp = df[df[a + b] != "not comparable"]
    for r, n in df[a + b].value_counts().items():
        rows.append({"field_pair": pair, "relation": r, "n_series": n, "pct_of_all_series": pct(n, N),
                     "pct_of_comparable": None if r == "not comparable" else pct(n, len(comp)), "n_collections": df[df[a + b] == r].collection_id.nunique()})
    for (c, r), n in df.groupby(["collection_id", a + b]).size().items():
        rowsc.append({"field_pair": pair, "collection_id": c, "relation": r, "n_series": n, "pct_of_collection": pct(n, int((df.collection_id == c).sum()))})
    x = comp.assign(A=comp[a + "_grp"].map(join), B=comp[b + "_grp"].map(join))
    x = x.groupby(["A", "B", a + b]).agg(n_series=("A", "size"), n_collections=("collection_id", "nunique"),
        main_collections=("collection_id", lambda s: "; ".join(f"{k} ({v})" for k, v in s.value_counts().head(3).items()))).reset_index().rename(columns={a + b: "relation"})
    x.insert(0, "field_pair", pair); rowsx.append(x.sort_values("n_series", ascending=False))
save(pd.DataFrame(rows), SUP / "field_pair_relations.csv")
save(pd.DataFrame(rowsc), SUP / "field_pair_relations_by_collection.csv")
save(pd.concat(rowsx), SUP / "field_pair_group_crosstab.csv")

# 3. series without BodyPartExamined: where else is an anatomical word found? (first source that applies)
st_bpe = df[df.b_grp.map(bool)].groupby("StudyInstanceUID").size()
def source(r):
    if r.s_grp: return "1 StudyDescription"
    if r.d_grp: return "2 SeriesDescription only"
    if r.StudyInstanceUID in st_bpe.index: return "3 BodyPartExamined of another series in the same study"
    return "4 none of these; collection context only"
m = df[df.bpe.isna()].copy(); m["source"] = [source(r) for r in m.itertuples()]
o = m.groupby(["collection_id", "source"]).size().unstack(fill_value=0)
o.loc["ALL"] = o.sum(); o["n_missing_bpe"] = o.sum(axis=1)
tot = df.groupby("collection_id").size(); o["n_series_in_collection"] = [N if c == "ALL" else tot[c] for c in o.index]
o["pct_missing_bpe"] = (100 * o.n_missing_bpe / o.n_series_in_collection).round(2)
save(o.sort_values("n_missing_bpe", ascending=False).reset_index(), SUP / "missing_bodypart_alternative_sources.csv")

# 4. variation of BodyPartExamined inside a study
g = df[df.bpe.notna()].groupby(["collection_id", "StudyInstanceUID"]).agg(v=("bpe", lambda s: " | ".join(sorted(set(s)))), k=("bpe", "nunique"), n=("bpe", "size")).reset_index()
part = df.groupby("StudyInstanceUID").bpe.agg(lambda s: 0 < s.notna().sum() < len(s))
o = g[g.k > 1].groupby(["v", "collection_id"]).agg(n_studies=("k", "size"), n_series=("n", "sum")).reset_index().rename(columns={"v": "BodyPartExamined_values_in_study"})
save(o.sort_values(["n_studies", "n_series"], ascending=False), SUP / "within_study_bodypart_variation.csv")
print("studies", df.StudyInstanceUID.nunique(), "with any BPE", len(g), "with >1 BPE value", int((g.k > 1).sum()), "partly missing BPE", int(part.sum()))

# 5. anatomy recorded in annotations that reference MR series, compared with each field
seg = duckdb.sql(f"""select segmented_SeriesInstanceUID u, 'SEG' t, coalesce(AlgorithmType,'') alg, array_to_string(list_concat(coalesce(AnatomicRegion_CodeMeanings,[]), coalesce(SegmentedPropertyType_CodeMeanings,[])),'; ') a
   from '{(IDX / 'seg_index.parquet').as_posix()}'""").df()
rts = duckdb.sql(f"""select referenced_SeriesInstanceUID u, 'RTSTRUCT' t, '' alg, array_to_string(ROINames,'; ') a from '{(IDX / 'rtstruct_index.parquet').as_posix()}'""").df()
an = pd.concat([seg, rts]).merge(df[["SeriesInstanceUID", "collection_id"]], left_on="u", right_on="SeriesInstanceUID")
EXTRA = [("head", r"cochlea|skull|orbit|temporal lobe|parotid|submandib|sublingual"), ("pelvis", r"iliac|inguinal|pelvic|\but mrt2|ovary|uterus|prosta"), ("breast", r"breast|mammary"),
         ("abdomen", r"retroperit|kidney|liver|pancreas|adrenal|omentum|periton"), ("chest", r"\blung\b|mediastin")]
def agrp(a, c):
    t = norm(a); g = set(groups(a)) | {k for k, p in EXTRA if re.search(p, t)}
    return g
an["g"] = [agrp(a, c) for a, c in zip(an.a, an.collection_id)]
s = an.groupby("u").agg(ann_groups=("g", lambda x: tuple(k for k in GROUP_ORDER if any(k in y for y in x))), ann_types=("t", lambda x: "+".join(sorted(set(x)))),
                        ann_alg=("alg", lambda x: "; ".join(sorted({v for v in x if v}))), ann_text=("a", lambda x: " || ".join(sorted(set(x))[:6]))).reset_index()
ann = df.merge(s, left_on="SeriesInstanceUID", right_on="u")
print("MR series referenced by SEG or RTSTRUCT:", len(ann), "with decodable anatomy", int(ann.ann_groups.map(bool).sum()), "collections", ann.collection_id.nunique())
ann = ann[ann.ann_groups.map(bool)]
def rel_ann(a, b):   # annotation = structure present; field may be broader
    return "field has no anatomical word" if not a else relation(a, b)
rows = []
for c in "bsd":
    ann["r"] = [rel_ann(x, y) for x, y in zip(ann[c + "_grp"], ann.ann_groups)]
    x = ann.assign(fv=ann[F[c]].fillna("").replace("", "<missing>") if c == "b" else ann[c + "_grp"].map(lambda t: join(t) or "<no anatomical word>"), av=ann.ann_groups.map(join))
    x = x.groupby(["fv", "av", "r"]).agg(n_series=("fv", "size"), collections=("collection_id", lambda s: "; ".join(f"{k} ({v})" for k, v in s.value_counts().head(4).items())),
                                        annotation_types=("ann_types", lambda s: "; ".join(sorted(set(s)))), algorithm_types=("ann_alg", lambda s: "; ".join(sorted({v for v in s if v})))).reset_index()
    x.insert(0, "field", F[c]); x["pct_of_annotated_series"] = [pct(n, len(ann)) for n in x.n_series]
    rows.append(x.rename(columns={"fv": "field_value_or_groups", "av": "annotated_anatomy_group", "r": "relation"}).sort_values("n_series", ascending=False))
    print(F[c], ann.r.value_counts().to_dict())
save(pd.concat(rows), SUP / "fields_vs_annotated_anatomy.csv")
ann[["SeriesInstanceUID", "ann_groups", "ann_types", "ann_alg", "ann_text"]].assign(ann_groups=ann.ann_groups.map(join)).to_csv(SUP / "annotated_mr_series_anatomy.csv", index=False, lineterminator="\n")

# 6. approximate physical grid extent (not verified anatomical coverage) of regularly spaced series, by BodyPartExamined
def iop(v):
    try: x = [float(t) for t in (v if not isinstance(v, str) else re.findall(r"-?[\d.]+(?:e-?\d+)?", v))]
    except TypeError: return None
    return x if len(x) == 6 else None
def num(v):
    v = v if not isinstance(v, (list, tuple, np.ndarray)) else (v[0] if len(v) == 1 else np.nan)
    return pd.to_numeric(v, errors="coerce")
r = df[df.regular == True].copy()
r["o"] = r.iop.map(iop); r = r[r.o.notna()]
for c in ["slice_spacing_mm", "PixelSpacing_row_mm", "PixelSpacing_col_mm", "n_rows", "n_cols"]: r[c] = r[c].map(num)
o = np.array(r.o.tolist()); rd, cd = o[:, :3], o[:, 3:]; nn = np.cross(rd, cd)
L = np.c_[r.n_cols * r.PixelSpacing_col_mm, r.n_rows * r.PixelSpacing_row_mm, r.instanceCount * r.slice_spacing_mm]
for i, ax in enumerate(["LR", "AP", "SI"]): r[ax] = np.abs(rd[:, i]) * L[:, 0] + np.abs(cd[:, i]) * L[:, 1] + np.abs(nn[:, i]) * L[:, 2]
r["plane"] = np.array(["sagittal", "coronal", "axial"])[np.abs(nn).argmax(1)]
r = r[r[["LR", "AP", "SI"]].notna().all(axis=1) & (r.instanceCount > 1)]
hum = r[r.species == "Human"]
print("regular series", int((df.regular == True).sum()), "extent computed", len(r), "human", len(hum))
q = lambda p: (lambda s: round(s.quantile(p), 0))
def ext(x, by):
    return x.groupby(by).agg(n_series=("SI", "size"), n_collections=("collection_id", "nunique"), SI_mm_p05=("SI", q(.05)), SI_mm_p25=("SI", q(.25)), SI_mm_median=("SI", "median"), SI_mm_p75=("SI", q(.75)), SI_mm_p95=("SI", q(.95)),
                             LR_mm_p05=("LR", q(.05)), LR_mm_median=("LR", "median"), LR_mm_p95=("LR", q(.95)), AP_mm_median=("AP", "median"), pct_axial=("plane", lambda s: round(100 * (s == "axial").mean(), 1))).reset_index().round(1)
hum = hum.assign(BodyPartExamined=hum.bpe.fillna("<missing>"))
save(ext(hum, "BodyPartExamined").sort_values("n_series", ascending=False), SUP / "physical_extent_by_bodypart.csv")
save(ext(hum, ["BodyPartExamined", "plane"]).sort_values(["BodyPartExamined", "plane"]), SUP / "physical_extent_by_bodypart_and_plane.csv")
hum[["SeriesInstanceUID", "BodyPartExamined", "plane", "SI", "LR", "AP"]].round(1).to_parquet(SUP / "physical_extent_regular_human_series.parquet", index=False)

# 7. do acquisition terms carry anatomical information? (share of the most frequent mention group among series with a BPE or study group)
TOK = {"VIBRANT": r"vibrant", "VOLSER": r"volser", "FLAIR": r"flair", "MPRAGE": r"mprage|mp rage", "LAVA": r"lava", "STEALTH": r"stealth", "HASTE / SSFSE": r"haste|ssfse", "MRCP": r"mrcp",
       "in/opposed phase": r"\bopp|\bin out|dual ?e(?:cho)?\b", "breath hold (BH)": r"\bbh\b|breath", "DWI / ADC": r"dwi|adc|diff", "SPACE / SPC": r"space|\bspc\b", "CISS / ci3d": r"ciss|ci3d", "VIBE": r"vibe", "T1": r"\bt1", "T2": r"\bt2"}
df["n_"] = df.series_desc.map(norm); df["ref"] = [b or s for b, s in zip(df.b_grp, df.s_grp)]
rows = []
for k, p in TOK.items():
    x = df[df.n_.str.contains(p)]; y = x[x.ref.map(len) == 1]; vc = y.ref.map(lambda t: t[0]).value_counts()
    vcol = x.collection_id.value_counts()
    # each collection counts once per group, so that two large breast trials cannot dominate
    cg = y.assign(g=y.ref.map(lambda t: t[0])).groupby("collection_id").g.agg(lambda s: s.value_counts().index[0]).value_counts()
    rows.append({"token": k, "n_series": len(x), "n_collections": x.collection_id.nunique(), "pct_in_largest_collection": pct(vcol.iloc[0], len(x)), "n_with_single_reference_group": len(y),
                 "most_frequent_reference_group": vc.index[0], "pct_most_frequent_group": pct(vc.iloc[0], len(y)), "n_reference_groups": len(vc),
                 "collections_by_dominant_group": "; ".join(f"{a} ({b})" for a, b in cg.items()), "pattern": p})
save(pd.DataFrame(rows), SUP / "acquisition_term_specificity.csv")

# 8. number of distinct text combinations that a text-based method would have to interpret
rows = []
for k, c in {"BodyPartExamined + StudyDescription": ["BodyPartExamined", "StudyDescription"], "collection + BodyPartExamined + StudyDescription": ["collection_id", "BodyPartExamined", "StudyDescription"],
             "BodyPartExamined + StudyDescription + SeriesDescription": list(F.values()), "collection + all three fields": ["collection_id"] + list(F.values())}.items():
    rows.append({"combination": k, "n_distinct": len(df[c].fillna("").drop_duplicates()), "n_series": N})
save(pd.DataFrame(rows), SUP / "distinct_text_combinations.csv")
