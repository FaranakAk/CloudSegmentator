"""Step 2B.1a figures (PNG 300 dpi + SVG), drawn only from the CSV tables written by scripts 01-04."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import OUT, SUP, FIG, GROUP_ORDER, pct
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#f2a600"
GREY, INK, INK2, GRID, AXIS = "#b8b8b8", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUES = LinearSegmentedColormap.from_list("blue", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
SOURCE = "Source: NCI Imaging Data Commons v25 (idc-index-data 25.1.1); 127,798 MR series, 72 collections (Step 2A population)."
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 8, "svg.fonttype": "none", "svg.hashsalt": "step2b1a"})
N = 127798


def save(fig, name, note=""):
    fig.canvas.draw()
    bb = fig.get_tightbbox(fig.canvas.get_renderer())
    fig.text(bb.x0 / fig.get_figwidth(), (bb.y0 - 0.08) / fig.get_figheight(), (note + "\n" if note else "") + SOURCE, fontsize=6.5, color=INK2, ha="left", va="top")
    for e in ("png", "svg"):
        fig.savefig(FIG / f"{name}.{e}", dpi=300, bbox_inches="tight", facecolor="white", metadata={"Date": None} if e == "svg" else None)
    plt.close(fig); print("wrote figures/" + name)


# 1. BodyPartExamined values
b = pd.read_csv(OUT / "body_part_vocabulary.csv", keep_default_na=False).sort_values("n_series")
kind = {"organ": C1, "region": C3, "combined regions": C3, "whole body": C3, "not anatomical": GREY, "missing": GREY}
fig, ax = plt.subplots(figsize=(7, 8.2)); y = np.arange(len(b))
col = [kind.get(k, C2) for k in b.level_of_detail]
ax.hlines(y, 0.7, b.n_series, color=GRID, lw=1.2); ax.scatter(b.n_series, y, c=col, s=34, zorder=3)
for i, (n, p, c) in enumerate(zip(b.n_series, b.pct_of_all_series, b.n_collections)):
    ax.text(n * 1.28, i, f"{n:,}" + (f" ({p:.1f}%)" if p >= 0.1 else "") + f"  |  {c}", va="center", fontsize=6.3, color=INK2)
ax.set_xscale("log"); ax.set_xlim(0.7, 1.2e6); ax.set_xticks([1, 10, 100, 1000, 10000, 100000], ["1", "10", "100", "1,000", "10,000", "100,000"]); ax.set_yticks(y, [v.replace("<NULL or empty>", "(missing)") for v in b.BodyPartExamined], fontsize=7); ax.set_ylim(-1, len(b)); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0)
ax.set_xlabel("MR series (log scale);  label: series (share of all series)  |  collections"); ax.set_title("BodyPartExamined values in IDC MRI: 41 values at mixed levels of detail", loc="left")
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=c, label=l) for c, l in [(C1, "organ"), (C3, "region, combined or whole body"), (C2, "bone, joint, limb segment, spine level, small structure"), (GREY, "missing or not anatomical")]], loc="lower right")
save(fig, "fig01_bodypart_values", "Values are those in the IDC index, which are curated from the original DICOM tag. A value is the reported region, not verified coverage.")

# 2. where anatomical words are found
v = pd.read_csv(SUP / "description_content_types.csv"); ab = b.set_index("BodyPartExamined").n_series
na = int(b[b.BodyPartExamined.isin(["OTHER", "UNKNOWN"])].n_series.sum()); ms = int(b[b.level_of_detail == "missing"].n_series.sum())
T = ["anatomical term", "acquisition or processing terms only", "no recognised term", "missing"]; cols = [C1, C4, C2, GREY]
D = {"BodyPartExamined": [N - na - ms, 0, na, ms]}
for f in ["StudyDescription", "SeriesDescription"]:
    x = v[v.field == f].set_index("content_type").n_series; D[f] = [int(x.get(t, 0)) for t in T]
fig, (ax, a2) = plt.subplots(2, 1, figsize=(7.2, 5.6), height_ratios=[1, 1.75], gridspec_kw={"hspace": 0.62})
for i, (f, n) in enumerate(list(D.items())[::-1]):
    assert sum(n) == N; left = 0
    for t, k, c in zip(T, n, cols):
        p = 100 * k / N; ax.barh(i, p, left=left, color=c, height=0.56, edgecolor="white", lw=1.5)
        if p > 6: ax.text(left + p / 2, i, f"{p:.1f}%", ha="center", va="center", fontsize=7.5, color="white" if c in (C1, C2) else INK)
        left += p
ax.set_yticks(range(3), list(D)[::-1]); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0); ax.set_xlabel("% of MR series")
ax.set_title("What each field contains", loc="left", pad=24); ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(cols, ["recognised anatomical term", "acquisition or processing words only", "nothing recognised*", "missing"])], ncol=4, loc="lower left", bbox_to_anchor=(-0.02, 0.97), fontsize=7.2, columnspacing=1.1, handlelength=1.2)
k = pd.read_csv(SUP / "field_availability_combinations.csv"); k = k[k.basis == "explicit anatomical word"].sort_values("n_series")
F3 = ["BodyPartExamined", "StudyDescription", "SeriesDescription"]
lab = [" + ".join(f for f in F3 if r[f]) or "none of the three fields" for _, r in k.iterrows()]
a2.barh(range(len(k)), k.n_series, color=[C1 if l[0] != "n" else GREY for l in lab], height=0.6)
for i, (n, p, c) in enumerate(zip(k.n_series, k.pct_series, k.n_collections)): a2.text(n + 700, i, f"{n:,} ({'<0.1' if p < 0.05 else format(p, '.1f')}%), {c} collection{'s' if c > 1 else ''}", va="center", fontsize=7, color=INK2)
a2.set_yticks(range(len(k)), lab, fontsize=7.5); a2.set_xlim(0, 83000); a2.grid(axis="y", visible=False); a2.tick_params(axis="y", length=0); a2.xaxis.set_major_formatter(lambda x, _: f"{x:,.0f}"); a2.set_xlabel("MR series")
a2.set_title("Fields that contain a recognised anatomical term, in combination", loc="left")
save(fig, "fig02_where_anatomy_is_written", "*For BodyPartExamined: OTHER and UNKNOWN (21 series, not visible). Words were found with a regular-expression lexicon ('phantom' counts as a word).\nA recognised term describes the text, not the anatomy shown. Of the series with no recognised term in any field, 95% come from ispy2 and acrin_6698.")

# 3. BodyPartExamined group against StudyDescription group
x = pd.read_csv(SUP / "field_pair_group_crosstab.csv"); x = x[x.field_pair == "BodyPartExamined vs StudyDescription"]
ro = [g for g in GROUP_ORDER if g in set(x.A)] + sorted(set(x.A) - set(GROUP_ORDER)); top = [g for g in GROUP_ORDER if g in set(x.B)]; cnt = x.groupby("B").n_series.sum(); co = top + sorted([g for g in set(x.B) - set(GROUP_ORDER)], key=lambda g: -cnt[g])
M = x.pivot_table(index="A", columns="B", values="n_series", aggfunc="sum").reindex(index=ro, columns=co)
fig, ax = plt.subplots(figsize=(8.6, 5.6)); ax.grid(False)
ax.imshow(M, cmap=BLUES, norm=LogNorm(1, M.max().max()), aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        q = M.iat[i, j]
        if q == q:
            same = set(ro[i].split(" + ")) == set(co[j].split(" + "))
            ax.text(j, i, f"{int(q):,}", ha="center", va="center", fontsize=6.6, color="white" if q > 900 else INK, fontweight="bold" if same else "normal")
            if same: ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, ec=INK, lw=1.1))
ax.set_xticks(range(len(co)), co, rotation=40, ha="right", fontsize=7.5); ax.set_yticks(range(len(ro)), ro, fontsize=7.5); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
ax.set_xlabel("Region words in StudyDescription"); ax.set_ylabel("Region words in BodyPartExamined"); tot = int(x.n_series.sum())
ax.set_title(f"Agreement between BodyPartExamined and StudyDescription ({tot:,} comparable series)", loc="left")
save(fig, "fig03_bodypart_vs_studydescription", "Series counts, colour on a log scale. Outlined cells: both fields mention the same coarse groups. Groups are provisional and used only to compare fields.\nThe fields may share a source: agreement is not independent evidence that the region was imaged. Series in which a field has no recognised term are not shown.")

# 4. collections
c = pd.read_csv(OUT / "collection_anatomical_context.csv"); cc = ["BodyPartExamined", "StudyDescription", "SeriesDescription", "any_field"]
R = c.tumour_location_vs_reported_region; order = ["target and reported region agree", "organ target; surrounding region reported or likely in the field of view", "several reported regions, some beyond the primary tumour site", "reported region differs from the primary tumour site", "systemic, varied or multi-site target", "animal model; tumour origin does not describe the imaged region", "phantom or synthetic data"]
short = ["target = reported region", "organ target, wider region", "several regions", "region ≠ tumour site", "systemic / varied target", "animal model", "phantom / synthetic"]
c["o"] = R.map(order.index); c = c.sort_values(["o", "n_series"], ascending=[True, False]).reset_index(drop=True)
A = np.c_[[c[f"pct_series_with_anatomical_word_{f}" if f != "any_field" else "pct_series_with_anatomical_word_in_any_field"] for f in cc]].T
fig, ax = plt.subplots(figsize=(6.4, 12.2)); ax.grid(False); im = ax.imshow(A, cmap=BLUES, vmin=0, vmax=100, aspect="auto")
for i in range(A.shape[0]):
    for j in range(4): ax.text(j, i, f"{A[i, j]:.0f}", ha="center", va="center", fontsize=5.8, color="white" if A[i, j] > 45 else INK2)
ax.set_yticks(range(len(c)), [f"{a}  ({n:,})" for a, n in zip(c.collection_id, c.n_series)], fontsize=6); ax.set_xticks(range(4), ["BodyPart-\nExamined", "Study-\nDescription", "Series-\nDescription", "any of\nthe three"], fontsize=7.5); ax.xaxis.tick_top(); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
for o, g in c.groupby("o"):
    i0, i1 = g.index.min(), g.index.max()
    if i0: ax.axhline(i0 - .5, color="white", lw=4)
    ax.plot([3.62, 3.62], [i0 - .35, i1 + .35], color=INK2, lw=1, clip_on=False); ax.text(3.72, (i0 + i1) / 2, f"{short[o]}\n{len(g)} collections, {g.n_series.sum():,} series", va="center", fontsize=6.8, color=INK)
ax.set_title("Share of series (%) with a recognised anatomical term, by collection", loc="left", pad=12)
save(fig, "fig04_collection_context", "Number in brackets: MR series. Right: relation between the IDC tumour location and the region reported in the metadata\n(analyst judgement from documentation and metadata, not checked on images).")

# 5. physical extent
e = pd.read_csv(SUP / "physical_extent_by_bodypart.csv"); e = e[e.n_series >= 20].sort_values("SI_mm_median")
fig, axs = plt.subplots(1, 2, figsize=(8.4, 6), sharey=True, gridspec_kw={"wspace": 0.06}); y = np.arange(len(e))
for ax, k, t in zip(axs, ["SI", "LR"], ["Cranio-caudal grid extent", "Left-right grid extent"]):
    ax.hlines(y, e[f"{k}_mm_p05"], e[f"{k}_mm_p95"], color="#84b9f3", lw=2.2); ax.scatter(e[f"{k}_mm_median"], y, s=30, color=C1, zorder=3); ax.set_xlim(0, 560); ax.set_xlabel("mm (dot: median; bar: 5th to 95th percentile)"); ax.set_title(t, loc="left", fontsize=9); ax.grid(axis="y", visible=False)
axs[0].set_yticks(y, [f"{a.replace('<missing>', '(missing)')}  ({n:,})" for a, n in zip(e.BodyPartExamined, e.n_series)], fontsize=7.2); axs[0].tick_params(axis="y", length=0); axs[1].tick_params(axis="y", length=0)
fig.suptitle("Approximate physical grid extent by BodyPartExamined (human, regularly spaced series)", x=0.125, y=0.95, ha="left", fontsize=10, fontweight="bold", color=INK)
save(fig, "fig05_physical_extent_by_bodypart", "95,523 of 127,798 series; values with at least 20 series. Approximate size of the image grid, from orientation, pixel spacing, matrix and slice spacing.\nIt is not verified anatomical coverage. Bars pool planes and derived series.")

# 6. annotated anatomy against the metadata
a = pd.read_csv(SUP / "fields_vs_annotated_anatomy.csv", keep_default_na=False); S = {"same groups": (C1, "same group"), "broader": (C3, "wider or neighbouring group"), "field has no anatomical word": (GREY, "no recognised term in field"), "no overlap": (C2, "different group")}
a["r"] = a.relation.replace({"partial overlap": "broader", "different but adjacent or nested": "broader"}); keep = ["breast", "head", "pelvis", "abdomen"]; a = a[a.annotated_anatomy_group.isin(keep)]
fig, axs = plt.subplots(1, 3, figsize=(8.8, 2.9), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, f in zip(axs, F3):
    m = a[a.field == f].pivot_table(index="annotated_anatomy_group", columns="r", values="n_series", aggfunc="sum", fill_value=0).reindex(index=keep[::-1], columns=list(S), fill_value=0); t = m.sum(axis=1); left = np.zeros(4)
    for s, (cl, _) in S.items():
        p = 100 * m[s].to_numpy() / t.to_numpy(); ax.barh(range(4), p, left=left, color=cl, height=0.58, edgecolor="white", lw=1.2)
        for i, q in enumerate(p):
            if q >= 9: ax.text(left[i] + q / 2, i, f"{q:.0f}%", ha="center", va="center", fontsize=7, color=INK if cl in (GREY, C3) else "white")
        left += p
    ax.set_title(f, loc="left", fontsize=9); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75], ["0", "25", "50", "75"]); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0); ax.set_xlabel("% of annotated series")
axs[0].set_yticks(range(4), [f"{g}  ({int(t[g]):,})" for g in keep[::-1]]); axs[0].set_ylabel("Annotated structure")
fig.legend(handles=[Patch(color=v[0], label=v[1]) for v in S.values()], ncol=4, loc="upper left", bbox_to_anchor=(0.11, 1.06), fontsize=7.5)
fig.suptitle("Metadata compared with the structure annotated in the images", x=0.125, y=1.13, ha="left", fontsize=10, fontweight="bold", color=INK)
save(fig, "fig06_metadata_vs_annotated_anatomy", f"{int(t.sum()):,} MR series referenced by a DICOM SEG or RTSTRUCT whose named structure lies in one of four groups (not a random sample).\nMany annotations are automatic. An annotation shows that a structure is present, not that the whole region is covered.")
