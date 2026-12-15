"""Labelled slice sheets for visual QC. Voxel axes are put in standard display order; the images are only scaled for display.
Run: .venvs/totalseg218-cu128/Scripts/python.exe -I -B 05_montages.py [manifest.csv]
With a manifest only its volumes and pairs are drawn, other sheets are kept, and the index is written to image_index_<manifest>.csv."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import *
import numpy as np, nibabel as nib
from PIL import Image, ImageDraw, ImageFont
F, FS, FB = ImageFont.load_default(17), ImageFont.load_default(15), ImageFont.load_default(24); T, HEAD = 380, 24; IMG = VIS / "images"; IMG.mkdir(parents=True, exist_ok=True)
VIEW = {"axial": (2, 0, 1), "coronal": (1, 0, 2), "sagittal": (0, 1, 2)}  # slice axis, horizontal axis, vertical axis in R-A-S order
EDGE = {"axial": "RLAP", "coronal": "RLSI", "sagittal": "APSI"}  # slice 1 is the lowest (axial), most posterior (coronal) or leftmost (sagittal) slice

def load(code):
    i = nib.as_closest_canonical(nib.load(NII / f"{code}.nii.gz")); a = np.asanyarray(i.dataobj).astype(np.float32); v = a[a > a.min()]; lo, hi = np.percentile(v if v.size else a, [0.5, 99.5]); hi = max(hi, lo + 1)
    return (np.clip((a - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8), np.array(i.header.get_zooms()[:3], float), i.affine  # axes run left to right, posterior to anterior, inferior to superior
def plane_img(a, view, k):
    s, h, v = VIEW[view]; p = np.take(a, k, axis=s); p = p.T[::-1]  # rows: top = anterior or superior
    return p[:, ::-1]  # horizontal: patient right at the left edge, or anterior at the left edge
def tile(p, w_mm, h_mm, text, edge, fov=None, off=(0, 0), size=T):
    c = Image.new("L", (size, size + HEAD), 0); f = fov or max(w_mm, h_mm); q = (size - 8) / f; w, h = max(1, round(w_mm * q)), max(1, round(h_mm * q)); x, y = 4 + round(((f - w_mm) / 2 + off[0]) * q), HEAD + 4 + round(((f - h_mm) / 2 + off[1]) * q)
    c.paste(Image.fromarray(p).resize((w, h), Image.BICUBIC), (x, y)); d = ImageDraw.Draw(c); d.rectangle((0, 0, size, HEAD - 1), fill=40); d.text((5, 2), text, font=FS, fill=255); m = HEAD + size // 2
    for t, xy in zip(edge, ((6, m - 9), (size - 18, m - 9), (size // 2 - 5, HEAD + 4), (size // 2 - 5, HEAD + size - 22))): d.text(xy, t, font=F, fill=255, stroke_width=2, stroke_fill=0)
    b = round(50 * q); d.line((size - 12 - b, HEAD + size - 8, size - 12, HEAD + size - 8), fill=255, width=3); d.text((size - 12 - b, HEAD + size - 28), "50 mm", font=FS, fill=255, stroke_width=2, stroke_fill=0); return c
def sheet(tiles, cols, title, name):
    w, h = tiles[0].size; r = -(-len(tiles) // cols); c = Image.new("L", (cols * (w + 4), 34 + r * (h + 4)), 90); ImageDraw.Draw(c).text((8, 4), title, font=FB, fill=255)
    for i, t in enumerate(tiles): c.paste(t, ((i % cols) * (w + 4) + 2, 34 + (i // cols) * (h + 4)))
    c.save(IMG / name, quality=90); idx.append(dict(file=f"images/{name}", volume_code=name.split("_")[0] if name.startswith("MR") else "", pair_code=name.split("_")[0] if name.startswith("PAIR") else "", title=title))

if __name__ == "__main__":
    MAN = Path(sys.argv[1]) if len(sys.argv) > 1 else None; TAG = f"_{MAN.stem}" if MAN else ""
    idx, act = [], read(MAN or ACTIVE); qc = {r["volume_code"]: r for n in ("initial", "replacement_round1", "replacement_round2") if (p := QC / f"technical_qc_volumes_{n}.csv").exists() for r in read(p)}
    for p in ([] if MAN else IMG.glob("*.jpg")): p.unlink()
    for m in act:
        c = m["volume_code"]; a, z, af = load(c); view = m["acquisition_plane"]; s, h, v = VIEW[view]; n = a.shape[s]; mm = [a.shape[i] * z[i] for i in range(3)]; why = []
        if mm[s] < 160: why.append("thin slab")
        if min(mm[h], mm[v]) < 220: why.append("small field of view")
        if float(qc[c]["obliquity_deg"]) > 10: why.append("oblique")
        ks = list(range(n)) if n <= 24 or (why and n <= 72) else [int(round(x)) for x in np.linspace(0, n - 1, 24)]; tl = [tile(plane_img(a, view, k), mm[h], mm[v], f"slice {k + 1} of {n}   {k * z[s]:.0f} mm", EDGE[view]) for k in ks]; ns = -(-len(tl) // 12)
        for i in range(ns): sheet(tl[12 * i:12 * i + 12], 4, f"{c}   {view} slices as acquired, sheet {i + 1} of {ns}   ({'all slices' if len(ks) == n else f'{len(ks)} of {n} slices'}; spacing {z[s]:.1f} mm)", f"{c}_acquired_{i + 1}.jpg")
        tl = []
        for w in [x for x in ("axial", "coronal", "sagittal") if x != view]:
            s2, h2, v2 = VIEW[w]; N = a.shape[s2]
            for fr in (.2, .4, .6, .8): k = int(fr * (N - 1)); tl.append(tile(plane_img(a, w, k), mm[h2], mm[v2], f"{w}   {k * z[s2]:.0f} mm", EDGE[w]))
        sheet(tl, 4, f"{c}   reconstructed cross-sections (steps between slices are expected)", f"{c}_cross.jpg"); m["_why"] = "; ".join(why); m["_shown"] = len(ks)
    for pc in sorted({m["pair_code"] for m in act if m["pair_code"]}):
        two = sorted((m for m in act if m["pair_code"] == pc), key=lambda m: m["weighting"]); L = [load(m["volume_code"]) for m in two]
        def zc(a, z, af, k): i = np.array([(a.shape[0] - 1) / 2, (a.shape[1] - 1) / 2, k]); return (af @ [*i, 1])[:3]
        rg = [(zc(*x, 0)[2], zc(*x, x[0].shape[2] - 1)[2]) for x in L]; lo, hi = max(r[0] for r in rg), min(r[1] for r in rg); fov = max(max(x[0].shape[0] * x[1][0], x[0].shape[1] * x[1][1]) for x in L) * 1.02; rows = [[], []]
        for q in np.linspace(lo + .03 * (hi - lo), hi - .03 * (hi - lo), 10):
            cs = []
            for x, m, r in zip(L, two, rows):
                k = int(np.argmin([abs(zc(*x, j)[2] - q) for j in range(x[0].shape[2])])); ctr = zc(*x, k); cs.append(ctr); o = ctr - cs[0]
                r.append(tile(plane_img(x[0], "axial", k), x[0].shape[0] * x[1][0], x[0].shape[1] * x[1][1], f"{m['weighting']} {m['volume_code']}  {ctr[2] - lo:.0f} mm", EDGE["axial"], fov, (-o[0], -o[1]), 300))
        sheet(rows[0][:5] + rows[1][:5] + rows[0][5:] + rows[1][5:], 5, f"{pc}   T1 (upper row) and T2 (lower row) at the same levels, same scale; mm above the lowest shared level", f"{pc}_matched.jpg")
    write(VIS / f"image_index{TAG}.csv", idx); write(VIS / f"montage_notes{TAG}.csv", [dict(volume_code=m["volume_code"], slices_shown=m["_shown"], extra_attention=m["_why"]) for m in act]); print(len(idx), "sheets,", round(sum(p.stat().st_size for p in IMG.glob("*.jpg")) / 1e6, 1), "MB")
