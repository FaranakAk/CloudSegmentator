"""Figures (PNG and SVG) from the tables and the series-level file. Palette validated in Step 2A."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib.colors import LinearSegmentedColormap
from _common import *
C1, C2, C3, C4, GREY, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#f2a600", "#b8b8b8", "#191919", "#666666", "#e7e7e7"
BL = LinearSegmentedColormap.from_list("b", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c2c2c2", "xtick.color": INK2, "ytick.color": INK, "legend.frameon": False, "svg.fonttype": "none", "svg.hashsalt": "s3"})
SRC = "IDC v25 (idc-index-data 25.1.1), human MR series. Patient ids are collection-scoped."
def save(f, n, note):
    f.text(0.01, 0.005, note + " " + SRC, fontsize=6.8, color=INK2, va="bottom", wrap=True)
    for e in ("png", "svg"): f.savefig(STEP / f"figures/{n}.{e}", dpi=200, metadata={"Date": None} if e == "svg" else {"Software": None})
    plt.close(f)
o = pd.read_parquet(OUT); D = {"Abdomen": "dom_abdomen", "Pelvis, non-prostate": "dom_pelvis_nonprostate", "Chest": "dom_chest", "Unresolved, relevant": "dom_unresolved_relevant"}
# 1 composition
part = {"Conventional, one regular volume": o.conventional_regular, "Conventional, several volumes suspected": o.conventional_splittable, "Conventional, other or uncertain geometry": o.conventional_anatomical_image & ~o.conventional_regular & ~o.conventional_splittable, "Diffusion and ADC": o.is_diffusion & ~o.conventional_anatomical_image}
part["Localizer, subtraction, projection, other"] = ~sum(part.values()).astype(bool)
f, ax = plt.subplots(figsize=(8.4, 3.8)); f.subplots_adjust(left=.235, right=.97, top=.72, bottom=.2)
for y, (n, c) in enumerate(D.items()):
    x = 0; g = o[c]
    for (lab, m), col in zip(part.items(), (C1, C3, C4, C2, GREY)):
        w = 100 * (g & m).sum() / g.sum(); ax.barh(y, w, left=x, color=col, height=.62, edgecolor="white", linewidth=1.5, label=lab if y == 0 else None)
        if w >= 5: ax.text(x + w / 2, y, f"{(g & m).sum():,}", ha="center", va="center", fontsize=7.5, color="white" if col == C1 else INK)
        x += w
ax.set_yticks(range(4), [f"{n}\n{o[c].sum():,} series, {o[o[c]].patient_key.nunique()} patient ids" for n, c in D.items()], fontsize=7.8); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel("% of series (numbers are series)", color=INK2)
ax.legend(ncol=2, loc="lower left", bbox_to_anchor=(-.3, 1.0), fontsize=7.6); f.text(.01, .94, "What the primary-population series contain", fontsize=10.5, fontweight="bold")
save(f, "fig01_series_composition", "Names decide image content; geometry from IDC checks.")
# 2 weighting x plane, patients
W, PL = ["T1", "T2", "T2/T1", "PD", "unknown"], ["axial", "coronal", "sagittal", "oblique", "unknown"]; f, axs = plt.subplots(1, 3, figsize=(9.6, 3.4)); f.subplots_adjust(left=.115, right=.99, top=.8, bottom=.2, wspace=.28)
for ax, (n, c) in zip(axs, {"Abdomen": "dom_abdomen", "Pelvis, non-prostate": "dom_pelvis_nonprostate", "Spine": "dom_spine"}.items()):
    g = o[o[c] & o.conventional_regular]; M = np.array([[g[g.weighting.eq(w) & g.acquisition_plane.eq(p)].patient_key.nunique() for p in PL] for w in W]); ax.imshow(M, cmap=BL, vmin=0, vmax=g.patient_key.nunique(), aspect="auto")
    for i in range(5):
        for j in range(5): ax.text(j, i, M[i, j] or "–", ha="center", va="center", fontsize=8, color="white" if M[i, j] > .5 * g.patient_key.nunique() else INK)
    ax.set_xticks(range(5), PL, fontsize=7); ax.set_yticks(range(5), ["T1", "T2", "T2/T1 (bSSFP)", "PD", "unknown"] if ax is axs[0] else [""] * 5, fontsize=7.6); ax.set_title(f"{n} ({g.patient_key.nunique()} patient ids)", loc="left", fontsize=8.6); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
f.text(.01, .94, "Patients with at least one conventional regular series, by weighting and plane", fontsize=10.5, fontweight="bold"); save(f, "fig02_weighting_by_plane", "A patient can appear in several cells. Oblique: more than 20° from the nearest axis.")
# 3 collections
f, axs = plt.subplots(1, 2, figsize=(8.6, 4.5)); f.subplots_adjust(left=.17, right=.98, top=.84, bottom=.15, wspace=.55)
for ax, (n, c) in zip(axs, list(D.items())[:2]):
    g = o[o[c] & o.conventional_regular].groupby("collection_id").agg(p=("patient_key", "nunique"), s=("training_source_collection", "first")).sort_values(["p"]).tail(14)
    b = ax.barh(g.index, g.p, color=[C2 if s else C1 for s in g.s], height=.66); ax.bar_label(b, fontsize=7.5, padding=2, color=INK); ax.tick_params(axis="y", labelsize=7.4, length=0); ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True); ax.set_xlabel("Patient ids", color=INK2); ax.set_title(n, loc="left")
f.legend([plt.Rectangle((0, 0), 1, 1, color=C2), plt.Rectangle((0, 0), 1, 1, color=C1)], ["TotalSegmentator MRI v2 source collection", "Other collection"], ncol=2, loc="upper left", bbox_to_anchor=(.005, .945), fontsize=7.8)
f.text(.01, .955, "Who provides the usable patients", fontsize=10.5, fontweight="bold"); save(f, "fig03_collections_and_training_sources", "Conventional regular series; 14 largest collections. Source collection does not mean the series was used in training.")
# 4 resolution
f, axs = plt.subplots(1, 4, figsize=(9.4, 3.3), sharey=True, sharex=True); f.subplots_adjust(left=.065, right=.99, top=.76, bottom=.2, wspace=.08)
for ax, (n, c) in zip(axs, {"Abdomen": "dom_abdomen", "Pelvis, non-prostate": "dom_pelvis_nonprostate", "Pelvis, prostate focus": "dom_pelvis_prostate", "Spine": "dom_spine"}.items()):
    g = o[o[c] & o.conventional_regular & o.slice_spacing_mm.notna()]; g = g.drop_duplicates(["StudyInstanceUID", "in_plane_mm", "slice_spacing_mm", "acquisition_type"])
    for t, col in (("2D", C1), ("3D", C2)): q = g[g.acquisition_type.eq(t)]; ax.scatter(q.in_plane_mm, q.slice_spacing_mm, s=7, color=col, alpha=.35, lw=0, label=f"{t} acquisition")
    ax.plot([.2, 14], [.2, 14], color=GREY, lw=.8, ls="--"); ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(.25, 3.2); ax.set_ylim(.6, 16); ax.set_xticks([.3, .5, 1, 2, 3], ["0.3", "0.5", "1", "2", "3"], fontsize=7.4); ax.set_yticks([1, 2, 3, 5, 10], ["1", "2", "3", "5", "10"]); ax.minorticks_off()
    for x, y, m, l in ((1.5, 1.5, "s", "TotalSegmentator and MRSegmentator grid"), (1.406, 3, "^", "VIBESegmentator grid"), (1.5, 2, "D", "IMPACT-Seg grid")): ax.scatter(x, y, marker=m, s=34, facecolor="white", edgecolor=INK, lw=1.1, zorder=5, label=l)
    ax.grid(color=GRID, lw=.5); ax.set_axisbelow(True); ax.set_title(n, loc="left", fontsize=8.8); ax.set_xlabel("In-plane pixel (mm)", color=INK2)
axs[0].set_ylabel("Slice spacing (mm)", color=INK2); h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, ncol=5, loc="upper left", bbox_to_anchor=(.005, .925), fontsize=7.2, columnspacing=1.2, handletextpad=.3)
f.text(.01, .945, "Resolution: most series are much coarser through-plane than in-plane", fontsize=10.5, fontweight="bold"); save(f, "fig04_resolution", "One point per study and distinct resolution. Dashed line: equal spacing. VIBESegmentator and IMPACT-Seg grids assume axial orientation.")
