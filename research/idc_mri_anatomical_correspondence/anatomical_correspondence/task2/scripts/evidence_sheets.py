"""Compact labelled MRI-overlay evidence sheets (PNG) for the Task 2 focused investigation.

Masks are drawn as contours on the native image grid after exact LPS reorientation (no resampling;
display aspect uses voxel spacing). Observations quoted on each sheet are read from the measurement
CSVs written by measure.py / measure_discrepancy.py so text and tables cannot drift apart.
Display convention: axial and coronal views radiological (patient right on viewer left); sagittal
views anterior on the left.
"""
import os, csv, textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import measure as M
from common import T2

INV = os.path.join(T2, "investigation")
OUT = os.path.join(T2, "evidence_sheets")
os.makedirs(OUT, exist_ok=True)
COL = {"TS": "#1f77b4", "MRS": "#ff7f0e", "VIBE": "#2ca02c", "IMPACT": "#d62728", "REF": "#ffffff"}
PROV = ("Sources: existing outputs only (TS 2.18.0 total_mr; MRSegmentator 2.0.0 base v1.2; VIBESegmentator d72826e ID100; "
        "IMPACT-Seg fine-3d 21c630b7 ens5mean). REF = TotalSegmentator-MRI v3 dataset reference mask (TS label lineage). "
        "Output behaviour only; not accuracy.")


def rows(name):
    with open(os.path.join(INV, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def norm(sl):
    lo, hi = np.percentile(sl, [1, 99.5])
    return np.clip((sl - lo) / (hi - lo + 1e-6), 0, 1)


def view(img, arr, kind, idx):
    sx, sy, sz = img.GetSpacing()
    if kind == "axial":
        return arr[idx], dict(origin="upper", aspect=sy / sx)
    if kind == "coronal":
        return arr[:, idx, :], dict(origin="lower", aspect=sz / sx)
    return arr[:, :, idx], dict(origin="lower", aspect=sz / sy)  # sagittal


def proj(m, kind, idx=None, mip=False):
    if mip:
        ax = {"axial": 0, "coronal": 1, "sagittal": 2}[kind]
        return m.any(axis=ax)
    if kind == "axial":
        return m[idx]
    if kind == "coronal":
        return m[:, idx, :]
    return m[:, :, idx]


def panel(ax, img, imarr, kind, idx, layers, title, mip=False, fill=None):
    sl, kw = view(img, imarr, kind, idx)
    ax.imshow(norm(sl), cmap="gray", interpolation="nearest", **kw)
    for m, color, ls in layers:
        if m is None or not m.any():
            continue
        p = proj(m, kind, idx, mip).astype(float)
        if p.any():
            ax.contour(np.arange(p.shape[1]), np.arange(p.shape[0]), p, levels=[0.5], colors=[color], linewidths=1.1, linestyles=ls)  # explicit pixel coords: same frame as imshow for either origin
    for m, color in (fill or []):
        if m is None:
            continue
        p = proj(m, kind, idx, mip)
        if p.any():
            rgba = np.zeros(p.shape + (4,)); rgba[p] = matplotlib.colors.to_rgba(color, 0.55)
            ax.imshow(rgba, interpolation="nearest", **kw)
    ax.set_title("\n".join(textwrap.wrap(title, 42)), fontsize=7.5); ax.set_xticks([]); ax.set_yticks([])


def footer(fig, obs, legend):
    fax = fig.add_axes([0.01, 0.0, 0.98, 0.31]); fax.axis("off")
    fax.legend(handles=legend, loc="upper center", ncol=min(len(legend), 7), fontsize=7, frameon=False)
    lines = []
    for o in obs:
        w = textwrap.wrap(o, 200)
        lines += ["- " + w[0]] + ["  " + x for x in w[1:]]
    lines += textwrap.wrap(PROV, 192)
    fax.text(0.0, 0.86, "Observations:\n" + "\n".join(lines), fontsize=6.3, va="top", ha="left", transform=fax.transAxes, family="sans-serif")


def zoom(ax, shape2d, yc, xc, half):
    ax.set_xlim(max(xc - half, 0), min(xc + half, shape2d[1] - 1))
    ax.set_ylim(min(yc + half, shape2d[0] - 1), max(yc - half, 0))


def centroid_index(m, axis):
    idx = np.where(m.any(axis=tuple(a for a in range(3) if a != axis)))[0]
    w = m.sum(axis=tuple(a for a in range(3) if a != axis))[idx]
    return int(round((idx * w).sum() / w.sum()))


def sheet_liver():
    img, ms, _ = M.load_case("C01")
    arr = M.sitk.GetArrayFromImage(img).astype(float)
    L = {k: ms[k].mask("liver") for k in ("TS", "MRS", "VIBE", "IMPACT")}
    fat, ivc, pv = ms["VIBE"].mask("inner_fat"), ms["VIBE"].mask("inferior_vena_cava"), ms["VIBE"].mask("portal_vein_and_splenic_vein")
    # porta-hepatis slice: axial slice with most VIBE inner_fat inside the IMPACT liver hull
    score = (fat & L["IMPACT"]).sum(axis=(1, 2)) + (pv & ~L["TS"]).sum(axis=(1, 2))
    k = int(np.argmax(score))
    j = centroid_index(L["TS"], 1)
    fig, axs = plt.subplots(1, 3, figsize=(11, 6.6))
    lay = [(L[n], COL[n], "-") for n in L]
    panel(axs[0], img, arr, "axial", k, lay, "C01 axial (slice k=%d): liver contours, 4 models" % k)
    panel(axs[1], img, arr, "axial", k, lay, "same slice + VIBE inner_fat (yellow), IVC (cyan), portal/splenic (violet)",
          fill=[(fat, "yellow"), (ivc, "cyan"), (pv, "violet")])
    panel(axs[2], img, arr, "coronal", j, lay, "C01 coronal (j=%d): liver contours" % j)
    dec = [r for r in rows("liver_heart_discrepancy_decomposition.csv") if r["structure"] == "liver"]
    def fr(case, a, b):
        x = [r for r in dec if r["case"] == case and r["narrower_A"] == a and r["wider_B"] == b]
        return x[0] if x else None
    obs = []
    for b in ("MRS", "VIBE", "IMPACT"):
        r = fr("C01", "TS", b)
        obs.append("C01 %s liver %s ml vs TS %s ml (net %+.1f ml); %s-exclusive (%s minus TS mask) %s ml, %.0f%% within 3 mm of the TS surface; TS labels it: %s."
                   % (b, r["B_ml"], r["A_ml"], float(r["B_ml"]) - float(r["A_ml"]), b, b, r["B_only_ml"], 100 * float(r["B_only_within_3mm_of_A_frac"]), items(r["B_only_labelled_by_A_as"], 3)))
    r = fr("C01", "TS", "IMPACT")
    obs.append("How VIBE labels the IMPACT-exclusive (vs TS) liver voxels: %s (inner_fat here = porta hepatis / periportal fat)." % items(r.get("B_only_labelled_by_VIBE_as", ""), 5))
    ws = [fr(c, "TS", "IMPACT") for c in ("s0996", "s1091", "s1119", "s1153")]
    obs.append("WS3 s0996/s1091/s1119/s1153 (TS vs IMPACT): IMPACT-exclusive %s ml; within 3 mm of TS surface %s (fraction). Liver ml TS / REF / IMPACT: %s."
               % (", ".join(w["B_only_ml"] for w in ws), ", ".join(w["B_only_within_3mm_of_A_frac"] for w in ws),
                  "; ".join("%s / %s / %s" % (w["A_ml"], fr(c, "TS", "REF")["B_ml"], w["B_ml"]) for c, w in zip(("s0996", "s1091", "s1119", "s1153"), ws))))
    obs.append("Interpretation [S]: systematic boundary differences plus hilar fat, consistent with possible annotation-convention differences; segmentation error cannot be separated. No wholesale inclusion of intrahepatic IVC/portal vessels (TS-labelled vessel voxels in the exclusive volume <= ~5 ml).")
    leg = [Line2D([], [], color=COL[n], label=n + " liver") for n in L] + [Patch(color="yellow", label="VIBE inner_fat"), Patch(color="cyan", label="VIBE IVC"), Patch(color="violet", label="VIBE portal/splenic")]
    fig.suptitle("Evidence sheet E1 - Liver scope: intrahepatic vessels, IVC and porta-hepatis fat (C01, IDC TCGA-G3-A7M7 AX T1 VIBE FS PRE)", fontsize=10)
    fig.subplots_adjust(bottom=0.33, top=0.86, wspace=0.04)
    footer(fig, obs, leg)
    fig.savefig(os.path.join(OUT, "E1_liver_scope_C01.png"), dpi=150); plt.close(fig)


def items(text, n):
    """First n '; '-separated items of a label-volume list (no mid-word truncation)."""
    parts = [x for x in text.split("; ") if x]
    return "; ".join(parts[:n]) + ("; ..." if len(parts) > n else "")


def sheet_iliac():
    case = "s1119"
    img, ms, _ = M.load_case(case)
    arr = M.sitk.GetArrayFromImage(img).astype(float)
    models = ("TS", "MRS", "IMPACT", "REF")
    art = {n: (ms[n].mask("iliac_artery_left") | ms[n].mask("iliac_artery_right")) for n in models}
    ven = {n: (ms[n].mask("iliac_vena_left") | ms[n].mask("iliac_vena_right")) for n in models}
    j = centroid_index(art["REF"], 1)
    z = M.zcoords(img)
    ex = [r for r in rows("iliac_extent.csv") if r["case"] == case and r["model"] == "REF"][0]
    sac, fem = float(ex["sacrum_superior_z_mm"]), float(ex["femoral_head_top_z_mm"])
    fig, axs = plt.subplots(1, 4, figsize=(12, 6.8))
    for ax, n in zip(axs, models):
        panel(ax, img, arr, "coronal", j, [(art[n], COL[n] if n != "REF" else "#ffffff", "-"), (ven[n], COL[n] if n != "REF" else "#ffffff", "--")],
              "%s %s: iliac artery (solid) / vein (dashed)\nAP-projected outline on coronal j=%d" % (case, n, j), mip=True)
        for zz, c in ((sac, "yellow"), (fem, "cyan")):
            ax.axhline(int(np.argmin(np.abs(z - zz))), color=c, lw=0.7, ls=":")
        lo, hi = np.where(art["REF"].any(axis=(1, 2)))[0][[0, -1]]
        ax.set_ylim(max(lo - 40, 0), min(hi + 25, arr.shape[0] - 1))
    tab = rows("iliac_extent.csv"); ext = rows("iliac_inferior_to_impact_end.csv")
    def d(model, lab):
        v = [float(r["inferior_end_minus_femoral_head_top_mm"]) for r in tab if r["model"] == model and r["label_canonical"] == lab and r["case"] in ("s0996", "s1091", "s1119", "s1153")]
        return "%+.0f..%+.0f" % (min(v), max(v))
    obs = ["Inferior end relative to femoral-head top (4 WS3 test-split cases, mm), artery L: " + ", ".join("%s %s" % (m, d(m, "iliac_artery_left")) for m in models) + "; vein L: " + ", ".join("%s %s" % (m, d(m, "iliac_vena_left")) for m in models) + ".",
           "SI extent of IMPACT 'common_iliac_artery_*' outputs: %s mm (anatomical common iliac artery is typically ~4-6 cm)." % ", ".join(sorted({r["si_extent_mm"] for r in tab if r["model"] == "IMPACT" and "artery" in r["label_canonical"] and r["case"].startswith("s")}, key=float)),
           "Volume of TS/MRS/REF iliac masks inferior to the IMPACT inferior end: max fraction %.3f across %d mask comparisons." % (max(float(r["fraction_inferior_to_impact_end"]) for r in ext), len(ext)),
           "Interpretation [S]: despite its native name, observed IMPACT output extent is consistent with common + external iliac coverage (as in TS-lineage labels); exact branch inclusion unverified. VIBE iliac extent could not be checked (C01 has no pelvis; AMOS iliacs truncated by FOV).",
           "Yellow dotted: sacrum top (REF); cyan dotted: femoral-head top (REF)."]
    leg = [Line2D([], [], color=COL[n] if n != "REF" else "#888888", label=n) for n in models]
    fig.suptitle("Evidence sheet E2 - IMPACT-Seg iliac vessel extent vs TS/MRS and TS-v3 reference (%s, TS-MRI v3 test split, axial GRE)" % case, fontsize=10)
    fig.subplots_adjust(bottom=0.33, top=0.86, wspace=0.04)
    footer(fig, obs, leg)
    fig.savefig(os.path.join(OUT, "E2_iliac_extent_%s.png" % case), dpi=150); plt.close(fig)


def sheet_vertebrae():
    case = "s1119"
    img, ms, _ = M.load_case(case)
    arr = M.sitk.GetArrayFromImage(img).astype(float)
    canal = ms["IMPACT"].mask("spinal_canal")
    i = centroid_index(canal, 2)
    l3 = ms["IMPACT"].arr == 20
    k = centroid_index(l3, 0)
    V = {"TS": ms["TS"].mask("vertebrae"), "MRS": ms["MRS"].mask("vertebrae"), "IMPACT": ms["IMPACT"].mask("vertebrae")}
    img2, ms2, _ = M.load_case("amos_0549")
    arr2 = M.sitk.GetArrayFromImage(img2).astype(float)
    vb, vp = ms2["VIBE"].mask("vertebra_body"), ms2["VIBE"].mask("vertebra_posterior_elements")
    i2 = centroid_index(ms2["VIBE"].mask("spinal_channel"), 2)
    fig, axs = plt.subplots(1, 4, figsize=(12, 6.8))
    lay = [(V[n], COL[n], "-") for n in V] + [(canal, "yellow", ":")]
    panel(axs[0], img, arr, "sagittal", i, lay, "%s sagittal (i=%d): vertebrae" % (case, i))
    panel(axs[1], img, arr, "axial", k, lay, "%s axial at IMPACT L3 centre (k=%d)" % (case, k))
    panel(axs[2], img2, arr2, "sagittal", i2, [(ms2["TS"].mask("vertebrae"), COL["TS"], "-")], "amos_0549 sagittal: VIBE body (green) / posterior (lime) + TS", fill=[(vb, COL["VIBE"]), (vp, "lime")])
    bothv = np.where(vb.any(axis=(1, 2)) & vp.any(axis=(1, 2)))[0]
    kk = int(bothv[len(bothv) // 3])  # lower-third level of the jointly labelled range
    panel(axs[3], img2, arr2, "axial", kk, [(ms2["TS"].mask("vertebrae"), COL["TS"], "-"), (ms2["MRS"].mask("vertebrae"), COL["MRS"], "-")], "amos_0549 axial (k=%d)" % kk, fill=[(vb, COL["VIBE"]), (vp, "lime")])
    t = rows("vertebra_posterior_fraction.csv")
    def f(model, label):
        return ", ".join(r["fraction_posterior_to_canal_centroid"] for r in t if r["model"] == model and r["label"] == label)
    obs = ["Fraction of vertebral-mask voxels posterior to the canal centroid (per axial slice; cases C01, s0996, s1091, s1119, s1153 / AMOS): TS %s; MRS %s; REF %s; IMPACT %s." % (f("TS", "vertebrae"), f("MRS", "vertebrae"), f("REF", "vertebrae"), f("IMPACT", "vertebrae")),
           "VIBE: vertebra_body %s; posterior_elements %s; body+posterior %s." % (f("VIBE", "vertebra_body"), f("VIBE", "vertebra_posterior_elements"), f("VIBE", "vertebrae")),
           "Interpretation [S]: TS 'vertebrae' and MRS 'spine' outputs are body-only (consistent with A1.5 D11 / D10a); IMPACT per-level vertebrae show a whole-vertebra-like extent including posterior elements, like VIBE body+posterior elements. Precise definitions and level-wise correctness unverified.",
           "MRS spine is smaller than TS vertebrae in every case (fewer slices scored), indicating an additional extent/boundary difference within the body-only pair."]
    leg = [Line2D([], [], color=COL[n], label=n) for n in V] + [Line2D([], [], color="yellow", ls=":", label="IMPACT spinal_canal"), Patch(color=COL["VIBE"], label="VIBE vertebra_body"), Patch(color="lime", label="VIBE posterior elements")]
    fig.suptitle("Evidence sheet E3 - Vertebrae: body-only vs whole vertebra (s1119 TS/MRS/IMPACT; amos_0549 VIBE)", fontsize=10)
    fig.subplots_adjust(bottom=0.33, top=0.86, wspace=0.04)
    footer(fig, obs, leg)
    fig.savefig(os.path.join(OUT, "E3_vertebrae_body_vs_whole.png"), dpi=150); plt.close(fig)


def sheet_cord():
    case = "s1119"
    img, ms, _ = M.load_case(case)
    arr = M.sitk.GetArrayFromImage(img).astype(float)
    canal = ms["IMPACT"].mask("spinal_canal"); tsc = ms["TS"].mask("spinal_cord"); ref = ms["REF"].mask("spinal_cord")
    i = centroid_index(canal, 2)
    img2, ms2, _ = M.load_case("amos_0549")
    arr2 = M.sitk.GetArrayFromImage(img2).astype(float)
    vc, vch, ts2 = ms2["VIBE"].mask("spinal_cord"), ms2["VIBE"].mask("spinal_channel"), ms2["TS"].mask("spinal_cord")
    i2 = centroid_index(vch, 2)
    kk = centroid_index(vc, 0)
    fig, axs = plt.subplots(1, 4, figsize=(12, 6.8))
    panel(axs[0], img, arr, "sagittal", i, [(tsc, COL["TS"], "-"), (ref, "#ffffff", "--"), (canal, COL["IMPACT"], "-")], "%s sagittal: TS spinal_cord, REF spinal_cord, IMPACT spinal_canal" % case)
    lo = np.where(canal.any(axis=(1, 2)))[0][0]
    axs[0].set_ylim(max(lo - 30, 0), arr.shape[0] - 1)
    both = np.where(tsc.any(axis=(1, 2)) & canal.any(axis=(1, 2)))[0]
    kz = int(both[int(len(both) * 0.6)])  # mid-thoracic level within the common range
    panel(axs[1], img, arr, "axial", kz, [(tsc, COL["TS"], "-"), (ref, "#ffffff", "--"), (canal, COL["IMPACT"], "-")], "%s axial k=%d (zoom)" % (case, kz))
    yy, xx = np.where(canal[kz]) if canal[kz].any() else (np.array([arr.shape[1] // 2]), np.array([arr.shape[2] // 2]))
    zoom(axs[1], arr.shape[1:], yy.mean(), xx.mean(), 25)
    panel(axs[2], img2, arr2, "sagittal", i2, [(ts2, COL["TS"], "-")], "amos_0549 sagittal: TS spinal_cord (line), VIBE cord (green) / channel (lime)", fill=[(vc, COL["VIBE"]), (vch, "lime")])
    panel(axs[3], img2, arr2, "axial", kk, [(ts2, COL["TS"], "-")], "amos_0549 axial k=%d (zoom)" % kk, fill=[(vc, COL["VIBE"]), (vch, "lime")])
    yy, xx = np.where(vch[kk] | vc[kk])
    zoom(axs[3], arr2.shape[1:], yy.mean(), xx.mean(), 25)
    t = rows("cord_canal_extent_area.csv"); c = rows("cord_canal_containment.csv")
    def a(model, label):
        return ", ".join(r["median_axial_area_mm2_common_range"] for r in t if r["model"] == model and r["label"] == label)
    def e(model, label, key):
        return ", ".join(r[key] for r in t if r["model"] == model and r["label"] == label and r[key])
    def ct(x, y):
        return ", ".join(r["fraction_of_a_inside_b"] for r in c if r["mask_a"] == x and r["mask_b"] == y)
    obs = ["Median axial cross-section (mm2): TS spinal_cord %s; REF %s; IMPACT spinal_canal %s; VIBE spinal_cord %s; VIBE spinal_channel %s." % (a("TS", "spinal_cord"), a("REF", "spinal_cord"), a("IMPACT", "spinal_canal"), a("VIBE", "spinal_cord"), a("VIBE", "spinal_channel")),
           "Inferior end minus sacrum top (mm): TS spinal_cord %s; REF %s; IMPACT canal %s; VIBE spinal_cord ends far cranially (amos_0575 %s)." % (e("TS", "spinal_cord", "inferior_end_minus_sacrum_top_mm"), e("REF", "spinal_cord", "inferior_end_minus_sacrum_top_mm"), e("IMPACT", "spinal_canal", "inferior_end_minus_sacrum_top_mm"), e("VIBE", "spinal_cord", "inferior_end_minus_sacrum_top_mm")),
           "Containment: TS cord inside IMPACT canal %s; VIBE cord inside TS cord %s; TS cord inside VIBE cord+channel %s." % (ct("TS:spinal_cord", "IMPACT:spinal_canal"), ct("VIBE:spinal_cord", "TS:spinal_cord"), ct("TS:spinal_cord", "VIBE:cord_plus_channel")),
           "Interpretation [S]: TS 'spinal_cord' (and its v3 reference) output is canal-like rather than cord-only, continuing into the sacral canal far below the conus; only VIBE spinal_cord behaves like the anatomical cord. Precise dural-sac / canal-content definition unverified. TS is narrower than IMPACT spinal_canal (bony canal incl. epidural space)."]
    leg = [Line2D([], [], color=COL["TS"], label="TS spinal_cord"), Line2D([], [], color="#888888", ls="--", label="REF spinal_cord"), Line2D([], [], color=COL["IMPACT"], label="IMPACT spinal_canal"), Patch(color=COL["VIBE"], label="VIBE spinal_cord"), Patch(color="lime", label="VIBE spinal_channel")]
    fig.suptitle("Evidence sheet E4 - Spinal cord vs canal contents (s1119 TS/REF/IMPACT; amos_0549 TS/VIBE)", fontsize=10)
    fig.subplots_adjust(bottom=0.33, top=0.86, wspace=0.04)
    footer(fig, obs, leg)
    fig.savefig(os.path.join(OUT, "E4_spinal_cord_vs_canal.png"), dpi=150); plt.close(fig)


def sheet_heart():
    case = "amos_0549"
    img, ms, _ = M.load_case(case)
    arr = M.sitk.GetArrayFromImage(img).astype(float)
    laa, vh, tsh, mrh = ms["VIBE"].mask("atrial_appendage_left"), ms["VIBE"].mask("heart"), ms["TS"].mask("heart"), ms["MRS"].mask("heart")
    k = centroid_index(laa, 0); j = centroid_index(laa, 1)
    fig, axs = plt.subplots(1, 3, figsize=(11, 6.6))
    lay = [(vh, COL["VIBE"], "-"), (tsh, COL["TS"], "-"), (mrh, COL["MRS"], "--")]
    panel(axs[0], img, arr, "axial", k, lay, "%s axial at LAA centroid (k=%d)" % (case, k), fill=[(laa, "magenta")])
    panel(axs[1], img, arr, "coronal", j, lay, "%s coronal at LAA centroid (j=%d)" % (case, j), fill=[(laa, "magenta")])
    panel(axs[2], img, arr, "axial", k, lay, "zoom", fill=[(laa, "magenta")])
    yy, xx = np.where(laa[k]); zoom(axs[2], arr.shape[1:], yy.mean(), xx.mean(), 40)
    sv = [r for r in rows("amos_vibe_case_survey.csv") if r.get("laa_ml", "") != ""]
    h = rows("heart_laa.csv"); dec = [r for r in rows("liver_heart_discrepancy_decomposition.csv") if r["structure"] == "heart"]
    def hv(case, meas):
        x = [r["value"] for r in h if r["case"] == case and r["measure"] == meas]
        return x[0] if x else "n/a"
    obs = ["VIBE atrial_appendage_left: amos_0549 %s ml, amos_0575 %s ml (single component); C01 empty (heart only partly in FOV; empty prediction is not evidence of absence). %d/%d AMOS VIBE outputs had any LAA voxels." % (hv("amos_0549", "VIBE atrial_appendage_left ml"), hv("amos_0575", "VIBE atrial_appendage_left ml"), sum(float(r.get("laa_ml") or 0) > 0 for r in sv), len(sv)),
           "Fraction of LAA boundary shell touching VIBE heart: %s, %s; LAA inside TS heart: %s, %s; inside MRS heart: %s, %s." % (hv("amos_0549", "fraction of LAA boundary shell labelled VIBE heart"), hv("amos_0575", "fraction of LAA boundary shell labelled VIBE heart"), hv("amos_0549", "fraction of VIBE LAA inside TS heart"), hv("amos_0575", "fraction of VIBE LAA inside TS heart"), hv("amos_0549", "fraction of VIBE LAA inside MRS heart"), hv("amos_0575", "fraction of VIBE LAA inside MRS heart")),
           "VIBE heart vs TS heart: net %s ml; VIBE-exclusive (VIBE minus TS mask) %s ml (fraction within 3 mm of TS surface %s); TS labels it background, i.e. a wider outer boundary, not great vessels." % (", ".join("%+.1f" % (float(r["B_ml"]) - float(r["A_ml"])) for r in dec if r["wider_B"] == "VIBE"), ", ".join(r["B_only_ml"] for r in dec if r["wider_B"] == "VIBE"), ", ".join(r["B_only_within_3mm_of_A_frac"] for r in dec if r["wider_B"] == "VIBE")),
           "Interpretation [S]: the LAA is anatomically part of the left atrium, so VIBE heart + atrial_appendage_left is an anatomically motivated conditional union, not established equivalence to the other whole-heart masks; it adds <1% of volume and does not explain the VIBE-TS difference. Not chosen by Dice."]
    leg = [Line2D([], [], color=COL["VIBE"], label="VIBE heart"), Line2D([], [], color=COL["TS"], label="TS heart"), Line2D([], [], color=COL["MRS"], ls="--", label="MRS heart"), Patch(color="magenta", label="VIBE atrial_appendage_left")]
    fig.suptitle("Evidence sheet E5 - Heart and left atrial appendage (amos_0549, AMOS22 MRI; IMPACT not run on AMOS)", fontsize=10)
    fig.subplots_adjust(bottom=0.33, top=0.86, wspace=0.04)
    footer(fig, obs, leg)
    fig.savefig(os.path.join(OUT, "E5_heart_laa_amos_0549.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    for f in (sheet_liver, sheet_iliac, sheet_vertebrae, sheet_cord, sheet_heart):
        print(f.__name__, flush=True); f()
