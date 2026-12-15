"""Figures (PNG 300 dpi + SVG) drawn from the tables written by 02_summaries.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classifier import Classifier, ROOT
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Patch

C = Classifier(); T, FIG = ROOT / "tables", ROOT / "figures"
NAME = {r["id"]: r["name"].split(" (")[0] for r in C.tax["region"]}
BLUE, ORANGE, GREEN, AMBER = "#257de0", "#f47230", "#00b894", "#f2a600"
GREY, INK, INK2, GRID, AXIS = "#b8b8b8", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUES = LinearSegmentedColormap.from_list("blue", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
SOURCE = "Provisional rule-based classification, not checked on images. Source: NCI Imaging Data Commons v25, 127,798 MR series (Step 2A)."
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 8, "svg.fonttype": "none", "svg.hashsalt": "step2b1b"})
rd = lambda n: pd.read_csv(T / n, keep_default_na=False)


def save(fig, name, note=""):
    fig.canvas.draw(); bb = fig.get_tightbbox(fig.canvas.get_renderer())
    fig.text(bb.x0 / fig.get_figwidth(), (bb.y0 - 0.08) / fig.get_figheight(), (note + "\n" if note else "") + SOURCE, fontsize=6.5, color=INK2, ha="left", va="top")
    for e in ("png", "svg"): fig.savefig(FIG / f"{name}.{e}", dpi=300, bbox_inches="tight", facecolor="white", metadata={"Date": None} if e == "svg" else None)
    plt.close(fig); print(name)


# 1. method, with the number of series per outcome
d = rd("decision_rules.csv").set_index("decision_rule").n_series
n = lambda *k: f"{int(sum(d.get(x, 0) for x in k)):,}"
fig, ax = plt.subplots(figsize=(7.4, 5.6)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
def box(x, y, w, h, t, c="#ffffff", e=AXIS, b=False, fs=7.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.2", fc=c, ec=e, lw=0.9)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, color=INK, fontweight="bold" if b else None, linespacing=1.35)
arr = lambda a, b: ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.9))
for i, t in enumerate(["BodyPartExamined\nexact value table", "StudyDescription\nterm rules", "SeriesDescription\nterm rules"]): box(2 + 33 * i, 88, 30, 9, t, "#e9f2fd"); arr((17 + 33 * i, 87.5), (17 + 33 * i, 82))
box(2, 71, 96, 10.5, "Collection rules: mask misleading values, demote collection-constant tags, settle ambiguous terms\n(original values are kept and reported)", "#fff3e8")
arr((50, 70.5), (50, 65.5)); ax.text(2, 63, "Combine usable evidence, first match wins", fontsize=8, fontweight="bold", color=INK)
rows = [("1  SeriesDescription names a region", n("D10", "D11", "D12"), "#e9f2fd"), ("2  Tag and study agree, overlap or nest", n("D20", "D21", "D22", "D23"), "#e9f2fd"), ("3  Only a tag that varies within the collection", n("D30"), "#e9f2fd"), ("4  Only a study name with one region", n("D32"), "#e9f2fd"),
        ("5  Documented imaging protocol", n("D40"), "#e5f8f3"), ("6  Only a collection-constant tag (weak)", n("D31"), "#fff8e6")]
for i, (t, k, c) in enumerate(rows): box(2, 53.5 - 8.6 * i, 47, 7, t, c); ax.text(51, 57 - 8.6 * i, k + " series", va="center", fontsize=7.5, color=INK)
box(66, 36.5, 32, 24, "Unresolved\n\nseveral regions in study: " + n("U1_multi_region_study") + "\ntag and study conflict: " + n("U2_tag_study_conflict") + "\nwhole-body station: " + n("U4_whole_body_station") + "\nno evidence: " + n("U5_no_evidence") + "\nundocumented code: " + n("U6_undocumented_exam_code"), "#f3f3f3")
box(66, 26, 32, 7.5, "Phantom or synthetic: " + n("D00") + "\nno region inferred", "#f3f3f3")
box(66, 10.5, 32, 12.5, "Added to every series, never\nchanging the region:\ngeometry flags, annotations,\nclinical target", "#ffffff")
save(fig, "fig01_method_and_outcomes", "The order of rules 3 to 6 matters only when stronger evidence is missing. Counts are series.")

# 2. regions
r = rd("region_summary.csv").sort_values("n_series_any"); y = np.arange(len(r)); fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.7), sharey=True); plt.subplots_adjust(wspace=0.08)
for ax, k, t, mx in zip(axs, ["n_series_any", "n_patient_ids_any"], ["MR series", "Collection-scoped patient identifiers"], [4e6, 8e4]):
    ax.hlines(y, 1, r[k], color=GRID, lw=1.4); ax.scatter(r[k], y, s=38, color=BLUE, zorder=3)
    for i, v in enumerate(r[k]): ax.text(v * 1.35, i, f"{v:,}" + (f" ({r.pct_of_all_series.iloc[i]:.1f}%)" if k == "n_series_any" and r.pct_of_all_series.iloc[i] >= 0.1 else ""), va="center", fontsize=7, color=INK2)
    ax.set_xscale("log"); ax.set_xlim(1, mx); ax.set_title(t, loc="left", fontsize=9); ax.set_yticks(y, [NAME[v] for v in r.region]); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0); ax.set_xlabel("count (log scale)")
fig.suptitle("Inferred anatomical regions", x=0.125, y=1.0, ha="left", fontsize=10.5, fontweight="bold", color=INK)
save(fig, "fig02_region_distribution", f"A series or patient counts once in each of its regions, so rows overlap and do not add up to the total ({int(rd("multi_region_basis.csv").n_series.sum())} series have two regions).\nIncludes animal series: 2,083 of the abdomen, 835 of the head, 89 of the spine and 1 of the neck series.")

# 3. evidence by region
e = rd("evidence_type_by_region.csv"); G = {"series text": (["series_text_corroborated", "series_text_only", "series_text_over_context"], "#0e3d7e"), "tag and study": (["tag_and_study_agree", "tag_and_study_partial"], BLUE), "tag only": (["tag_only"], "#84b9f3"), "study text only": (["study_text_only"], AMBER),
     "collection protocol": (["collection_protocol"], GREEN), "constant tag only": (["constant_tag_only"], ORANGE)}
p = e.pivot_table(index="region", columns="evidence_type", values="n_series_any", aggfunc="sum", fill_value=0).reindex(C.region_order[::-1]); tot = p.sum(axis=1)
fig, ax = plt.subplots(figsize=(7.4, 3.9)); left = np.zeros(len(p))
for k, (cols, c) in G.items():
    v = (p[[x for x in cols if x in p]].sum(axis=1) / tot * 100).values; ax.barh(np.arange(len(p)), v, left=left, color=c, edgecolor="white", lw=1.5, height=0.66, label=k)
    for i, (a, b) in enumerate(zip(v, left)):
        if a >= 7: ax.text(b + a / 2, i, f"{a:.0f}", ha="center", va="center", fontsize=7, color="white" if c in ("#0e3d7e", BLUE) else INK)
    left += v
ax.set_yticks(np.arange(len(p)), [f"{NAME[x]}  ({tot[x]:,})" for x in p.index]); ax.set_xlim(0, 100); ax.set_xlabel("% of the series with this region"); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0)
ax.set_title("Type of evidence behind each inferred region", loc="left", pad=36); ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(-0.01, 0.99), columnspacing=1.4, handlelength=1.2)
save(fig, "fig03_evidence_by_region", "Number in brackets: series. Evidence types are categories, not probabilities; metadata fields may share a source.")

# 4. collections
c = rd("collection_summary.csv"); L = rd("region_by_collection.csv"); m = L.pivot_table(index="collection_id", columns="region", values="pct_of_collection", aggfunc="sum").reindex(c.collection_id).reindex(columns=C.region_order)
m["unresolved"] = (100 * c.set_index("collection_id").n_unresolved / c.set_index("collection_id").n_series).where(lambda s: s > 0)
m["n/a"] = [100 if "phantom" in t or "synthetic" in t else np.nan for t in c.object_type]
fig, ax = plt.subplots(figsize=(7.2, 11.5)); im = np.ma.masked_invalid(m.values.astype(float)); ax.imshow(im, cmap=BLUES, vmin=0, vmax=100, aspect="auto")
for i in range(m.shape[0]):
    for j in range(m.shape[1]):
        v = m.values[i, j]
        if v == v:
            if j >= len(C.region_order): ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fc="#fbd9c6" if j == len(C.region_order) else "#dddddd", ec="none"))
            ax.text(j, i, "<1" if v < 1 else f"{v:.0f}", ha="center", va="center", fontsize=5.8, color="white" if v > 55 and j < len(C.region_order) else INK)
ax.set_xticks(range(m.shape[1]), [NAME.get(x, x).replace("Limb, not specified", "Limb n.s.").replace("General thoracic", "Chest") for x in m.columns], rotation=40, ha="left", fontsize=7.5); ax.xaxis.tick_top(); ax.set_yticks(range(len(m)), [f"{a}  ({b:,})" for a, b in zip(c.collection_id, c.n_series)], fontsize=6.3); ax.tick_params(length=0); ax.grid(False)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks(np.arange(-.5, m.shape[1]), minor=True); ax.set_yticks(np.arange(-.5, len(m)), minor=True); ax.grid(which="minor", color="white", lw=1.2); ax.tick_params(which="minor", length=0)
ax.set_title("Inferred region by collection (% of the collection's series)", loc="left", pad=8)
save(fig, "fig04_region_by_collection", "Number in brackets: MR series. Rows can exceed 100% where series have two regions. n/a: phantom or synthetic objects. Limb n.s.: limb, not specified.")

# 5. difficult cases
fig, axs = plt.subplots(1, 3, figsize=(10.2, 3.6)); plt.subplots_adjust(wspace=1.25)
def bars(ax, lab, val, col, title):
    y = np.arange(len(val))[::-1]; ax.barh(y, val, color=col, height=0.66); ax.set_yticks(y, lab, fontsize=7); ax.grid(axis="y", visible=False); ax.tick_params(axis="y", length=0); ax.set_title(title, loc="left", fontsize=9); ax.set_xlabel("MR series"); ax.set_xlim(0, max(val) * 1.22)
    for a, b in zip(y, val): ax.text(b + max(val) * 0.02, a, f"{b:,}", va="center", fontsize=7, color=INK2)
w = rd("collection_rule_usage.csv"); w = w[w.n_series_with_override > 0].sort_values("n_series_with_override", ascending=False)
w = w[w.kind.isin(["misleading value masked", "constant tag demoted"])].head(9); bars(axs[0], w.rule, w.n_series_with_override.astype(int).tolist(), BLUE, "Overrides by collection rule")
z = rd("unresolved_series.csv"); u = z.groupby("unresolved_reason").n_series.sum().sort_values(ascending=False); lab = {"U1_multi_region_study": "several regions\nin study name", "U2_tag_study_conflict": "tag and study\nconflict", "U4_whole_body_station": "whole-body exam,\nstation unknown", "U5_no_evidence": "no evidence", "U6_undocumented_exam_code": "undocumented\nexam code"}
bars(axs[1], [lab[i] for i in u.index], u.tolist(), ORANGE, "Unresolved, by reason")
u = z.groupby("collection_id").n_series.sum().sort_values(ascending=False).head(10); bars(axs[2], u.index, u.tolist(), ORANGE, "Unresolved, 10 largest collections")
save(fig, "fig05_overrides_and_unresolved", "An override is a field that names only regions other than the inferred one. The original value is kept in the data. One series can be counted under two rules.")
