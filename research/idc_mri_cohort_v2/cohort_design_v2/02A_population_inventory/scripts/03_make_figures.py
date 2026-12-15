"""Step 2A-3: figures (PNG 300 dpi + SVG) from the Step 2A tables.

Every figure is drawn from a CSV/parquet produced by scripts 01-02 (its table view).
Palette: validated categorical slots 1-4 (#257de0, #f47230, #00b894, #f2a600; light mode),
single-hue blue ramp for magnitude, neutral grey for "no record".
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import FIGURES, GEOMETRY_CHECKS, POPULATION_PARQUET, STEP_DIR, SUPPORTING

C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
GREY, INK, INK2, GRID, AXIS = "#b8b8b8", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUES = LinearSegmentedColormap.from_list("blue", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
SOURCE = "Source: NCI Imaging Data Commons v25 (idc-index-data 25.1.1); Modality = 'MR', all series."

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 8, "svg.fonttype": "none",
})


def save(fig, name: str, note: str = "") -> None:
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())  # inches
    y = (bb.y0 - 0.08) / fig.get_figheight()
    x = bb.x0 / fig.get_figwidth()
    fig.text(x, y, (note + "\n" if note else "") + SOURCE, fontsize=6.5, color=INK2,
             ha="left", va="top", transform=fig.transFigure)
    for ext in ("png", "svg"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote figures/" + name)


def fig_collections(cs: pd.DataFrame) -> None:
    d = cs.sort_values("n_series")
    fig, ax = plt.subplots(figsize=(7.2, 11.5))
    col = np.where(d.ts_mri_v2_source_collection, C2, C1)
    ax.barh(d.collection_id, d.n_series, color=col, height=0.72, edgecolor="white", linewidth=0.4)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 1e5)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=6.3, length=0)
    for y, (n, p) in enumerate(zip(d.n_series, d.pct_series)):
        ax.text(n * 1.12, y, f"{n:,} ({p:.1f}%)" if p >= 0.1 else f"{n:,}", va="center", fontsize=5.6, color=INK2)
    ax.set_xlabel("MRI series (log scale)")
    ax.set_title(f"MRI series per IDC collection (72 collections, {cs.n_series.sum():,} series)", loc="left")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C1, label="Other collections"),
                       Patch(color=C2, label="Named TS-MRI v2 source collection (18: 15 documented, 3 inferred mappings)")],
              loc="lower right")
    save(fig, "fig01_series_per_collection",
         "Orange marks collection-level provenance only (descriptive; not individual training exposure, not an eligibility criterion).")


def fig_concentration(cs: pd.DataFrame) -> None:
    d = cs.sort_values("n_series", ascending=False).reset_index(drop=True)
    r = np.arange(1, len(d) + 1)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for col, c, lab in [("n_series", C1, "Series"), ("n_patients", C2, "Patients"), ("size_GB", C3, "Storage")]:
        cum = 100 * d[col].cumsum() / d[col].sum()
        ax.plot(r, cum, color=c, lw=2, drawstyle="steps-post", label=lab)
    for k in (3, 8):
        v = 100 * d.n_series[:k].sum() / d.n_series.sum()
        ax.plot([k], [v], "o", ms=5, color=C1, mec="white", mew=1.5)
        ax.annotate(f"top {k}: {v:.0f}% of series", (k, v), xytext=(k + 4, v - 9), fontsize=7.5, color=INK,
                    arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.8))
    ax.set_xlim(0, 73); ax.set_ylim(0, 102)
    ax.legend(loc="lower right")
    ax.set_xlabel("Collections ranked by number of MRI series"); ax.set_ylabel("Cumulative share (%)")
    ax.set_title("Cumulative share of MRI series, patients and storage by collection rank", loc="left")
    save(fig, "fig02_collection_concentration", "Collections ordered by series count; patients = distinct (collection_id, PatientID).")


def fig_hierarchy(con) -> None:
    sp = con.execute("SELECT COUNT(*) n FROM pop GROUP BY collection_id, PatientID").df().n
    stp = con.execute("SELECT COUNT(DISTINCT StudyInstanceUID) n FROM pop GROUP BY collection_id, PatientID").df().n
    sst = con.execute("SELECT COUNT(*) n FROM pop GROUP BY StudyInstanceUID").df().n
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3))
    for ax, v, lab, unit in [(axes[0], sp, "Series per patient", "patients"),
                             (axes[1], stp, "Studies per patient", "patients"),
                             (axes[2], sst, "Series per study", "studies")]:
        bins = np.arange(0.5, v.max() + 1.5, 1) if v.max() <= 30 else np.unique(np.round(np.logspace(0, np.log10(v.max() + 1), 40)) ) - 0.5
        ax.hist(v, bins=bins, color=C1, edgecolor="white", linewidth=0.4)
        if v.max() > 30:
            ax.set_xscale("log")
        ax.set_yscale("log")
        med, p95 = np.median(v), np.quantile(v, 0.95)
        for x, t in [(med, f"median {med:g}"), (p95, f"p95 {p95:g}")]:
            ax.axvline(x, color=INK2, lw=0.9, ls="--")
            ax.text(x, ax.get_ylim()[1] * 0.6, " " + t, fontsize=7, color=INK, rotation=90, va="top")
        ax.set_title(f"{lab} (n = {len(v):,} {unit}; max {v.max()})", loc="left", fontsize=8.5)
        ax.set_xlabel(lab); ax.set_ylabel(f"{unit.capitalize()} (log scale)")
    fig.suptitle("Patient–study–series hierarchy of the IDC MRI population", x=0.01, ha="left",
                 fontweight="bold", color=INK, fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "fig03_hierarchy_distributions", "Patient = (collection_id, PatientID); PatientID is not globally unique (89 IDs recur across two collections).")


def fig_sop(sop: pd.DataFrame) -> None:
    d = sop.sort_values("n_series")
    fig, ax = plt.subplots(figsize=(6.4, 2.2))
    ax.barh(d.sop_class_name, d.n_series, color=C1, height=0.55)
    ax.set_xscale("log"); ax.set_xlim(100, 1e6); ax.grid(axis="y", visible=False)
    for y, (n, p, pt) in enumerate(zip(d.n_series, d.pct_series, d.n_patients)):
        ax.text(n * 1.15, y, f"{n:,} series ({p:.2f}%) · {pt:,} patients", va="center", fontsize=7.5, color=INK)
    ax.set_xlabel("MRI series (log scale)")
    ax.set_title("MRI series by DICOM SOP class", loc="left")
    save(fig, "fig04_sop_class", "SOP class as reported per series in the index (one value per series). Enhanced MR is not reported for any series;\n"
         "instance-level absence was not verified.")


def fig_completeness(av: pd.DataFrame) -> None:
    order = [a for a in av.attribute if a not in ("SeriesInstanceUID", "analysis_result_id")]
    d = av.set_index("attribute").loc[order[::-1]]
    n = d.n_population.iloc[0]
    a = 100 * d.n_available / n
    e = 100 * (d.n_record_value_null + d.n_record_value_empty) / n
    r = 100 * d.n_no_index_record / n
    fig, ax = plt.subplots(figsize=(7.4, 10.5))
    y = np.arange(len(d))
    ax.barh(y, a, color=C1, height=0.7, label="Value available", edgecolor="white", linewidth=0.5)
    ax.barh(y, e, left=a, color=C4, height=0.7, label="Record present, value NULL or empty", edgecolor="white", linewidth=0.5)
    ax.barh(y, r, left=a + e, color=GREY, height=0.7, label="No record in source table", edgecolor="white", linewidth=0.5)
    labels = [f"{i}  [{t.replace('volume_geometry_index', 'vg').replace('contrast_index', 'contrast').replace('mr_index', 'mr')}]"
              for i, t in zip(d.index, d.source_table)]
    ax.set_yticks(y, labels, fontsize=6.6); ax.tick_params(axis="y", length=0)
    for yy, v in zip(y, a):
        ax.text(101, yy, f"{v:.1f}%", va="center", fontsize=6, color=INK2)
    ax.set_xlim(0, 108); ax.set_xlabel("% of 127,798 MRI series"); ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.035), ncol=3, fontsize=7)
    ax.set_title("Metadata availability per attribute (completeness, not reliability)", loc="left", pad=22)
    save(fig, "fig05_metadata_availability",
         "Missing contrast metadata is not evidence of non-contrast imaging. Empty = '' string, empty array or NaN. "
         "[source table]: index unless marked mr / vg / contrast.")


def fig_completeness_by_collection(cs: pd.DataFrame) -> None:
    by = pd.read_csv(SUPPORTING / "metadata_availability_by_collection.csv")
    attrs = ["BodyPartExamined", "SeriesDescription", "PatientAge", "PatientSex", "Manufacturer",
             "MagneticFieldStrength", "MRAcquisitionType", "SliceThickness", "PixelSpacing_row_mm",
             "ScanningSequence", "SequenceVariant", "SequenceName", "EchoTime", "RepetitionTime",
             "InversionTime", "FlipAngle", "NumberOfTemporalPositions", "DiffusionBValue",
             "ContrastBolusAgent", "ReceiveCoilName", "regularly_spaced_3d_volume",
             "ImageOrientationPatient", "slice_spacing_mm", "obliquity_degrees"]
    cols = cs.sort_values("n_series", ascending=False).collection_id.tolist()
    m = by[by.attribute.isin(attrs)].pivot(index="attribute", columns="collection_id", values="pct_available").loc[attrs, cols]
    fig, ax = plt.subplots(figsize=(13, 6.2))
    im = ax.imshow(m.values, aspect="auto", cmap=BLUES, vmin=0, vmax=100, interpolation="nearest")
    ax.set_yticks(range(len(attrs)), attrs, fontsize=7)
    ts = set(cs[cs.ts_mri_v2_source_collection].collection_id)
    ax.set_xticks(range(len(cols)), [("● " if c in ts else "") + c for c in cols], rotation=90, fontsize=5.6)
    ax.grid(False); ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.015, pad=0.01); cb.set_label("% of collection's MRI series with value", color=INK2)
    cb.outline.set_visible(False)
    ax.set_title("Metadata availability by collection (collections ordered by series count)", loc="left")
    save(fig, "fig06_metadata_availability_by_collection",
         "● = named TS-MRI v2 source collection (descriptive only). Completeness is not correctness (e.g. MagneticFieldStrength 15000: unit unverified).")


def fig_geometry(gs: pd.DataFrame) -> None:
    st = gs[gs.section == "assessment_status"].set_index("category").n_series
    order = [("record: all checks pass (regularly_spaced_3d_volume TRUE)", "All checks pass", C1),
             ("record: >=1 check failed (regularly_spaced_3d_volume FALSE)", "≥1 check failed", C2),
             ("record: indeterminate (regularly_spaced_3d_volume NULL)", "Indeterminate (NULL)", C4),
             ("no geometry record: MR Image Storage", "No record: MR Image Storage", "#8a8a8a"),
             ("no geometry record: Raw Data Storage", "No record: Raw Data Storage", GREY),
             ("no geometry record: Secondary Capture Image Storage", "No record: Secondary Capture", "#d6d6d6")]
    tot = sum(st[k] for k, _, _ in order)
    fig = plt.figure(figsize=(12, 5.0))
    ax1 = fig.add_axes([0.04, 0.72, 0.92, 0.11])
    left = 0
    for k, lab, c in order:
        v = st[k]
        ax1.barh(0, v, left=left, color=c, edgecolor="white", linewidth=1.5, height=0.8)
        left += v
    ax1.set_xlim(0, tot); ax1.axis("off")
    ax1.set_title("A  Geometry assessment status of all MRI series (volume_geometry_index)", loc="left")
    from matplotlib.patches import Patch
    ax1.legend(handles=[Patch(color=c, label=f"{lab}: {st[k]:,} ({100*st[k]/tot:.1f}%)") for k, lab, c in order],
               loc="upper left", bbox_to_anchor=(0, -0.05), ncol=3, fontsize=7.2)
    ax2 = fig.add_axes([0.15, 0.08, 0.25, 0.40])
    ch = gs[(gs.section == "check_result") & gs.category.str.endswith("= FALSE")].copy()
    ch["check"] = ch.category.str.replace(" = FALSE", "", regex=False)
    ch = ch[ch.check != "regularly_spaced_3d_volume"].sort_values("n_series")
    ax2.barh(ch.check, ch.n_series, color=C2, height=0.6)
    for y, (n, p) in enumerate(zip(ch.n_series, ch.pct_of_geometry_records)):
        ax2.text(n + 300, y, f"{n:,} ({p:.1f}%)", va="center", fontsize=6.8, color=INK)
    ax2.set_xlim(0, 30000); ax2.grid(axis="y", visible=False); ax2.tick_params(axis="y", labelsize=7, length=0)
    ax2.set_xlabel("Series with check = FALSE (% of 125,219 records)")
    ax2.set_title("B  Individual check failures", loc="left", fontsize=9)
    ax3 = fig.add_axes([0.74, 0.08, 0.22, 0.40])
    combos = pd.read_csv(SUPPORTING / "geometry_failure_combinations.csv").head(8).iloc[::-1]
    abbrev = {"single_orientation": "orient", "orthogonal_orientation": "ortho", "unique_slice_positions": "uniq-pos",
              "consistent_in_plane_row": "inplane-row", "consistent_in_plane_col": "inplane-col",
              "consistent_pixel_spacing": "pix-spacing", "consistent_image_dimensions": "dims",
              "uniform_slice_spacing": "uniform-spacing"}
    lab = [" + ".join(abbrev[x.strip()] for x in s.split("+")) for s in combos.failed_checks]
    ax3.barh(range(len(combos)), combos.n_series, color=C2, height=0.6)
    ax3.set_yticks(range(len(combos)), lab, fontsize=6.3); ax3.tick_params(axis="y", length=0)
    for y, (n, p) in enumerate(zip(combos.n_series, combos.pct_of_failed)):
        ax3.text(n + 200, y, f"{n:,} ({p:.1f}%)", va="center", fontsize=6.5, color=INK)
    ax3.set_xlim(0, 21000); ax3.grid(axis="y", visible=False)
    ax3.set_xlabel("Series (% of 27,234 failing)")
    ax3.set_title("C  Most frequent failure combinations", loc="left", fontsize=9)
    save(fig, "fig07_geometry_status_and_failures",
         "A failed check means the series is not a regularly spaced single 3D volume as stored; it does not by itself make the series unusable. "
         "Indeterminate: 742 of 743 are single-instance series.")


def fig_geometry_by_collection(cs: pd.DataFrame) -> None:
    g = pd.read_csv(SUPPORTING / "geometry_by_collection.csv")
    g = g.sort_values("n_series", ascending=True)
    parts = [("n_pass", "All checks pass", C1), ("n_fail", "≥1 check failed", C2),
             ("n_indeterminate", "Indeterminate", C4), ("n_no_record", "No geometry record", GREY)]
    fig, ax = plt.subplots(figsize=(7.2, 11.5))
    left = np.zeros(len(g))
    for col, lab, c in parts:
        v = 100 * g[col] / g.n_series
        ax.barh(g.collection_id, v, left=left, color=c, label=lab, height=0.75, edgecolor="white", linewidth=0.4)
        left += v
    ax.set_xlim(0, 100); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", labelsize=6.3, length=0)
    for y, n in enumerate(g.n_series):
        ax.text(101, y, f"{n:,}", va="center", fontsize=5.6, color=INK2)
    ax.set_xlabel("% of collection's MRI series")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.03), ncol=4, fontsize=7)
    ax.set_title("Geometry assessment outcome by collection (ordered by series count; n at right)", loc="left", pad=20)
    save(fig, "fig08_geometry_by_collection")


def fig_obliquity(con) -> None:
    d = con.execute("""SELECT obliquity_degrees o, regularly_spaced_3d_volume r FROM pop
                       WHERE has_volume_geometry_record AND regularly_spaced_3d_volume IS NOT NULL""").df()
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    bins = np.arange(0, 46, 1)
    for r, c, lab in [(True, C1, "All checks pass"), (False, C2, "≥1 check failed")]:
        v = d[d.r == r].o
        nz = v[v > 0]
        ax.hist(nz, bins=bins, histtype="step", lw=2, color=c,
                label=f"{lab}: {len(v):,} series, {100*(v == 0).mean():.0f}% exactly 0° (not shown)")
    ax.set_yscale("log"); ax.set_xlabel("obliquity_degrees (angle of slice normal to nearest cardinal axis)")
    ax.set_ylabel("Series (log scale)"); ax.legend(loc="upper right", fontsize=7)
    ax.set_title("Obliquity of MRI series with geometry records (> 0° only)", loc="left")
    save(fig, "fig09_obliquity", "For failing series obliquity is reported from IDC's computation; its meaning is uncertain when orientation is not single. "
         "Not an acquisition-plane classification.")


def main() -> None:
    FIGURES.mkdir(exist_ok=True)
    cs = pd.read_csv(STEP_DIR / "collection_summary.csv")
    sop = pd.read_csv(STEP_DIR / "sop_class_summary.csv")
    av = pd.read_csv(STEP_DIR / "metadata_availability.csv")
    gs = pd.read_csv(STEP_DIR / "geometry_summary.csv")
    con = duckdb.connect()
    con.execute(f"CREATE VIEW pop AS SELECT * FROM read_parquet('{POPULATION_PARQUET.as_posix()}')")
    fig_collections(cs); fig_concentration(cs); fig_hierarchy(con); fig_sop(sop)
    fig_completeness(av); fig_completeness_by_collection(cs); fig_geometry(gs)
    fig_geometry_by_collection(cs); fig_obliquity(con)


if __name__ == "__main__":
    main()
