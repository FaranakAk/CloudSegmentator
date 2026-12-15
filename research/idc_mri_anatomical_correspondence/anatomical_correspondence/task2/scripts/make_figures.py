"""Meeting figures, generated only from refined/statistics_v2.json and refined/*.csv.

F1 native output coverage per model (output labels, split by v2 disposition; VIBE residual classes separate)
F2 comparison eligibility of the SELECTED multi-model comparison targets, by number of models present
F3 model-pair overlap on the selected comparison targets (direct / conditional counts) + UpSet of comparable-model sets
Palette validated with the dataviz validator (light mode); low-contrast slots carry direct value labels.
"""
import os, json, csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

T2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(T2, "figures")
os.makedirs(OUT, exist_ok=True)
S = json.load(open(os.path.join(T2, "refined", "statistics_v2.json"), encoding="utf-8"))
MODELS = ["TS", "MRS", "VIBE", "IMPACT"]
NAMES = {"TS": "TotalSegmentator 2.18.0\n(total_mr)", "MRS": "MRSegmentator 2.0.0\n(base v1.2)", "VIBE": "VIBESegmentator\n(d72826e, ID100)", "IMPACT": "IMPACT-Seg\n(fine-3d 21c630b7)"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT, "font.family": "DejaVu Sans"})


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)


def stacked_h(ax, labels, segs, colors, names):
    left = np.zeros(len(labels))
    xmax = float(np.sum(np.array(segs, float), axis=0).max())
    for vals, c, n in zip(segs, colors, names):
        vals = np.array(vals, float)
        bars = ax.barh(labels, vals, left=left, color=c, edgecolor="white", linewidth=2, height=0.62, label=n)
        for b, v, l in zip(bars, vals, left):
            if v > 0 and v / xmax >= 0.03:
                ax.text(l + v / 2, b.get_y() + b.get_height() / 2, "%d" % v, ha="center", va="center", fontsize=8, color=TXT)
        left += vals
    for i, t in enumerate(left):
        ax.text(t + 1.5, i, "%d" % t, va="center", fontsize=8.5, color=TXT, fontweight="bold")
    return left


def f1():
    d = S["native_label_disposition_v2"]
    cats = [("COMPARABLE_COUNTERPART", "#257de0", "Has a comparable counterpart (direct or conditional)"),
            ("COUNTERPART_PENDING_OR_NOT_COMPARABLE", "#f2a600", "Counterpart pending investigation"),
            ("RELATION_ONLY", "#6a4ce2", "Part-whole / non-equivalent relation only"),
            ("UNIQUE_NO_COUNTERPART", "#ee7fac", "Unique named structure (no counterpart)"),
            ("RESIDUAL_TISSUE_CLASS", "#a3a3a3", "Residual tissue class (VIBE)")]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    labs = [NAMES[m] for m in MODELS][::-1]
    stacked_h(ax, labs, [[d[m].get(k, 0) for m in MODELS][::-1] for k, _, _ in cats], [c for _, c, _ in cats], [n for _, _, n in cats])
    ax.set_xlabel("Native MRI output labels (count)")
    ax.set_xlim(0, max(S["native_output_labels"].values()) * 1.1)
    clean(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2, frameon=False, fontsize=7.5)
    ax.set_title("F1. Native output labels per model and their cross-model disposition (v2)", loc="left", fontsize=10, color=TXT)
    fig.text(0.01, 0.01, "Totals = output labels (TS 50, MRS 40, VIBE 71 = 67 named + 4 residual, IMPACT 126). Excludes defined-but-not-output classes "
             "(VIBE 2, IMPACT 5). Disposition uses the refined v2 mapping.", fontsize=6.5, color=TXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(OUT, "F1_native_output_coverage.png"), dpi=200); plt.close(fig)


def f2():
    rows = list(csv.DictReader(open(os.path.join(T2, "refined", "comparison_targets_v2.csv"), encoding="utf-8")))
    prim = [r for r in rows if r["counted_in_selected_comparison_targets"] == "Y"]
    cats = [("DIRECTLY_COMPARABLE_CANDIDATE", "#257de0", "Directly comparable candidate"),
            ("CONDITIONALLY_COMPARABLE", "#00b894", "Conditionally comparable"),
            ("PENDING_INVESTIGATION", "#f2a600", "Pending investigation")]
    groups = ["4", "3", "2"]
    fig, ax = plt.subplots(figsize=(8.6, 3.0))
    labs = ["Present in %s models" % g for g in groups][::-1]
    segs = [[sum(1 for r in prim if r["n_models"] == g and r["comparison_eligibility"] == k) for g in groups][::-1] for k, _, _ in cats]
    tot = stacked_h(ax, labs, segs, [c for _, c, _ in cats], [n for _, _, n in cats])
    assert int(sum(tot)) == S["selected_multi_model_comparison_targets"]
    ax.set_xlabel("Selected multi-model comparison targets (one row per side; not statistically independent)")
    ax.set_xlim(0, max(tot) * 1.12)
    clean(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.28), ncol=3, frameon=False, fontsize=7.5)
    ax.set_title("F2. Comparison eligibility of the %d selected multi-model comparison targets" % S["selected_multi_model_comparison_targets"], loc="left", fontsize=10, color=TXT)
    fig.text(0.01, 0.01, "Four-model, directly comparable = provisional primary core (%d). Iliac artery/vein (4 rows) are conditional for TS/MRS/IMPACT only. "
             "\nSubdivisions (lobes, small bowel/colon, cardiac chambers), relation rows and single-model labels are not counted." % len(S["primary_four_model_core"]), fontsize=6.5, color=TXT2)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.savefig(os.path.join(OUT, "F2_comparison_eligibility_selected_targets.png"), dpi=200); plt.close(fig)


def f3():
    P = S["pairwise_on_selected_targets"]
    fig = plt.figure(figsize=(10, 4.4))
    ax = fig.add_axes([0.05, 0.16, 0.36, 0.7])
    n = len(MODELS)
    M = np.full((n, n), np.nan)
    for k, v in P.items():
        a, b = k.split("-"); i, j = MODELS.index(a), MODELS.index(b)
        M[i, j] = M[j, i] = v["DIRECTLY_COMPARABLE_CANDIDATE"] + v["CONDITIONALLY_COMPARABLE"]
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#e8f1fc", "#257de0"])
    ax.imshow(M, cmap=cmap, vmin=0, vmax=np.nanmax(M))
    for k, v in P.items():
        a, b = k.split("-"); i, j = MODELS.index(a), MODELS.index(b)
        for (x, y) in ((i, j), (j, i)):
            ax.text(y, x, "%d\n(%d D + %d C)" % (M[x, y], v["DIRECTLY_COMPARABLE_CANDIDATE"], v["CONDITIONALLY_COMPARABLE"]), ha="center", va="center", fontsize=7.5, color=TXT)
    for i in range(n):
        ax.text(i, i, "-", ha="center", va="center", color=TXT2)
    ax.set_xticks(range(n)); ax.set_yticks(range(n)); ax.set_xticklabels(MODELS); ax.set_yticklabels(MODELS)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Pairwise comparable targets\n(D = direct, C = conditional)", fontsize=8.5, color=TXT)
    # UpSet
    ups = S["upset_comparable_model_sets_selected_targets"]
    sets = list(ups)
    axb = fig.add_axes([0.52, 0.42, 0.45, 0.44]); axm = fig.add_axes([0.52, 0.1, 0.45, 0.3])
    x = np.arange(len(sets))
    axb.bar(x, [ups[s] for s in sets], color="#257de0", width=0.55)
    for xi, s in zip(x, sets):
        axb.text(xi, ups[s] + 0.6, str(ups[s]), ha="center", fontsize=8, color=TXT)
    axb.set_xticks([]); axb.set_xlim(-0.5, len(sets) - 0.5)
    axb.set_ylabel("Targets", fontsize=8)
    for sp in ("top", "right"):
        axb.spines[sp].set_visible(False)
    axb.set_title("Comparable-model sets (UpSet; selected targets, direct + conditional)", fontsize=8.5, color=TXT)
    for xi, s in zip(x, sets):
        mem = s.split(";")
        ys = [n - 1 - MODELS.index(m) for m in mem]
        axm.scatter([xi] * n, range(n), s=30, color="#e0e0e0", zorder=1)
        axm.scatter([xi] * len(ys), ys, s=34, color=TXT, zorder=2)
        axm.plot([xi, xi], [min(ys), max(ys)], color=TXT, lw=1.5, zorder=2)
    axm.set_yticks(range(n)); axm.set_yticklabels(MODELS[::-1], fontsize=8)
    axm.set_xticks([]); axm.set_xlim(-0.5, len(sets) - 0.5); axm.set_ylim(-0.6, n - 0.4)
    for sp in axm.spines.values():
        sp.set_visible(False)
    fig.suptitle("F3. Model-pair overlap on the %d selected multi-model comparison targets" % S["selected_multi_model_comparison_targets"], x=0.01, ha="left", fontsize=10, color=TXT)
    fig.text(0.01, 0.01, "Counts from refined/pairwise_v2.csv restricted to primary targets; pending pairs excluded. Shared label lineage means overlap is not independent evidence of accuracy.", fontsize=6.5, color=TXT2)
    fig.savefig(os.path.join(OUT, "F3_model_pair_overlap_selected_targets.png"), dpi=200); plt.close(fig)


if __name__ == "__main__":
    f1(); f2(); f3(); print("figures written")
