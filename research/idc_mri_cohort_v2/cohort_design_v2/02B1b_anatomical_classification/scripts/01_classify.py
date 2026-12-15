"""Apply the rules to all 127,798 series and write the provisional parquet.

Run: .venvs/cohortchar-idc25/Scripts/python.exe -I scripts/01_classify.py [output.parquet]
Reads (never writes): Step 2A parquet, Step 2B.1a collection context and annotation table.
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classifier import Classifier, ROOT
import duckdb
import numpy as np
import pandas as pd

UP = ROOT.parent
A = UP / "02B1a_anatomical_metadata_exploration"
PARQUET = UP / "02A_population_inventory" / "idc_mri_population.parquet"
PARQUET_SHA256 = "329c2a2c1f0515ed0ff192225d51dfb81c3a23c159d7af8e10c536dbe8df410b"
OUTFILE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "idc_mri_anatomical_classification_provisional.parquet"
KEY = ["collection_id", "BodyPartExamined", "StudyDescription", "SeriesDescription"]


def geometry(df):
    """Approximate physical grid extent of regularly spaced series (as in Step 2B.1a)."""
    num = lambda s: pd.to_numeric(s, errors="coerce")
    ok = (df.regularly_spaced_3d_volume == True) & df.ImageOrientationPatient.map(lambda v: hasattr(v, "__len__") and not isinstance(v, str) and len(v) == 6) & (df.instanceCount > 1)
    r = df[ok]
    o = np.array([list(map(float, v)) for v in r.ImageOrientationPatient]); rd, cd = o[:, :3], o[:, 3:]; nn = np.cross(rd, cd)
    L = np.c_[num(r.Columns) * num(r.PixelSpacing_col_mm), num(r.Rows) * num(r.PixelSpacing_row_mm), r.instanceCount * num(r.slice_spacing_mm)]
    g = pd.DataFrame({f"grid_extent_{a}_mm": np.abs(rd[:, i]) * L[:, 0] + np.abs(cd[:, i]) * L[:, 1] + np.abs(nn[:, i]) * L[:, 2] for i, a in enumerate(["LR", "AP", "SI"])}, index=r.index)
    g["grid_plane"] = np.array(["sagittal", "coronal", "axial"])[np.abs(nn).argmax(1)]
    bad = g[[c for c in g if c.endswith("_mm")]].isna().any(axis=1)
    g.loc[bad, :] = None
    return g.reindex(df.index).round(1)


def plausibility(row, cfg):
    """Flags only. Minimum sizes are tested in the image plane, because a thin slab is normal across it."""
    lr, ap, si, plane = row.grid_extent_LR_mm, row.grid_extent_AP_mm, row.grid_extent_SI_mm, row.grid_plane
    if row.object_type not in cfg["applies_to"]:
        return "not assessed: object type"
    if si is None or si != si:
        return "not assessed: no regular 3D grid"
    f = []
    inplane = {"sagittal": (ap, si), "coronal": (lr, si), "axial": (lr, ap)}[plane]
    if plane == "axial" and si < cfg["thin_slab_si_mm"]: f.append("thin_slab")
    if min(inplane) < cfg["small_inplane_mm"]: f.append("small_inplane")
    if max(lr, ap, si) > cfg["very_large_mm"]: f.append("very_large")
    regs = row.inferred_regions.split("; ") if row.inferred_regions else []
    if len(regs) == 1 and regs[0] in cfg["region"]:
        t = cfg["region"][regs[0]]; n = regs[0]
        if lr > t.get("max_lr", 1e9): f.append(f"{n}_wider_than_expected")
        if plane == "axial" and lr > t.get("max_lr_axial", 1e9): f.append(f"{n}_axial_wider_than_expected")
        if si > t.get("max_si", 1e9): f.append(f"{n}_longer_than_expected")
        if plane != "sagittal" and lr < t.get("min_lr", 0): f.append(f"{n}_narrower_than_expected")
    return "; ".join(f) if f else "none"


def main():
    assert hashlib.sha256(PARQUET.read_bytes()).hexdigest() == PARQUET_SHA256, "Step 2A parquet changed"
    df = duckdb.sql(f"""SELECT collection_id, PatientID, StudyInstanceUID, SeriesInstanceUID, BodyPartExamined, StudyDescription, SeriesDescription,
        instanceCount, regularly_spaced_3d_volume, ImageOrientationPatient, slice_spacing_mm, PixelSpacing_row_mm, PixelSpacing_col_mm, "Rows", "Columns"
        FROM read_parquet('{PARQUET.as_posix()}', file_row_number=true) ORDER BY file_row_number""").df()
    for c in KEY[1:]:
        df[c] = df[c].astype(object).where(df[c].notna(), None)
    ctx = pd.read_csv(A / "collection_anatomical_context.csv").set_index("collection_id")
    C = Classifier()
    cache, rows = {}, []
    for k in df[KEY].itertuples(index=False, name=None):
        if k not in cache:
            cache[k] = C.classify(k[0], ctx.species[k[0]], *k[1:])
        rows.append(cache[k])
    res = pd.DataFrame(rows, index=df.index)
    out = pd.concat([df[["collection_id", "PatientID", "StudyInstanceUID", "SeriesInstanceUID", "BodyPartExamined", "StudyDescription", "SeriesDescription"]], res], axis=1)
    # caution across series of one study: exam-level evidence, while a sibling series names another region
    named = out[out.decision_rule.isin(["D10", "D11", "D12"])].groupby("StudyInstanceUID").inferred_regions.agg(lambda s: set("; ".join(s).split("; ")))
    mixed = [d in ("D20", "D21", "D22", "D23", "D30", "D31", "D32") and bool(named.get(u, set()) - set(i.split("; "))) for d, u, i in zip(out.decision_rule, out.StudyInstanceUID, out.inferred_regions)]
    out.loc[mixed, "cautions"] = out.cautions[mixed].map(lambda v: "; ".join(filter(None, [v, "W_MIXED_STUDY"])))
    out.loc[mixed, "applied_rules"] = out.applied_rules[mixed] + " | W_MIXED_STUDY"
    # clinical context: collection level, never used to infer a region
    out["clinical_target_collection"] = out.collection_id.map(ctx.idc_tumor_locations); out["cancer_types_collection"] = out.collection_id.map(ctx.idc_cancer_types)
    g = geometry(df); out = pd.concat([out, g], axis=1)
    cfg = C.dec["geometry"]
    out["geometry_flags"] = [plausibility(r, cfg) for r in out[["object_type", "inferred_regions", *g.columns]].itertuples(index=False)]
    # existing annotations: supporting information only, not used by any rule, not independent validation
    an = pd.read_csv(A / "supporting" / "annotated_mr_series_anatomy.csv").set_index("SeriesInstanceUID")
    grp = out.SeriesInstanceUID.map(an.ann_groups).map(lambda v: "; ".join(C.regs({x.strip().replace(" ", "_").replace("limb_unspecified", "limb_unspecified") for x in v.split("+")})) if isinstance(v, str) else "")
    out["annotation_structure_regions"] = grp
    out["annotation_types"] = out.SeriesInstanceUID.map(an.ann_types).fillna("")
    def rel(a, i, st):
        if not a: return ""
        if st != "inferred": return "region not inferred"
        return "shares a region" if set(a.split("; ")) & set(i.split("; ")) else "no shared region"
    out["annotation_relation"] = [rel(a, i, s) for a, i, s in zip(out.annotation_structure_regions, out.inferred_regions, out.classification_status)]
    out["verified_anatomical_coverage"] = "unknown"
    for r in C.region_order:
        out[f"region_{r}"] = out.inferred_regions.map(lambda v, r=r: r in v.split("; "))
    out["classification_version"] = C.dec["version"]
    assert len(out) == 127798 and out.SeriesInstanceUID.is_unique
    out.to_parquet(OUTFILE, index=False)
    print(OUTFILE.name, out.shape, "distinct inputs", len(cache))
    print(out.classification_status.value_counts().to_string())


if __name__ == "__main__":
    main()
