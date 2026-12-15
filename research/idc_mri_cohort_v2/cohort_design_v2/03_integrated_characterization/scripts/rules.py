"""Metadata rules for Step 3 (integrated characterization). Pure functions; patterns live in config/rules.toml."""
from __future__ import annotations
import math, re, tomllib
from pathlib import Path

CFG = tomllib.loads((Path(__file__).resolve().parents[1] / "config/rules.toml").read_text(encoding="utf-8"))
RX = {s: {k: re.compile(v) for k, v in d.items() if isinstance(v, str)} for s, d in CFG.items() if isinstance(d, dict)}
AXES = ("sagittal", "coronal", "axial")  # slice normal along L-R, A-P, S-I


def norm(s):
    if not isinstance(s, str): return ""
    s = re.sub(r"^s(?=[A-Z0-9]|sub)", "", s)  # leading lower-case "s" added to exported Philips names (sOUT PHASE, ssub)
    s = re.sub(r"^(liver-gad-enhancement|liver-kidney|liver-pelvis|cp-body-array|renals|kidneys?)/", "", s, flags=re.I)  # exam folder prefix, not a series property
    s = re.sub(r"(?i)\bt-([12])\b", r"t\1", s)
    return re.sub(r"\s+", " ", s.lower().replace("_", " ").replace("^", " ")).strip()


def hit(section, key, text): return bool(text) and bool(RX[section][key].search(text))
def num(x):
    try: x = float(x)
    except (TypeError, ValueError): return None
    return None if math.isnan(x) else x
def lst(x): return [] if x is None or isinstance(x, float) else [v for v in x if v is not None]


def text_plane(d):
    h = [p for p in ("axial", "coronal", "sagittal") if hit("plane", p, d)]
    return h[0] if len(h) == 1 else None


def plane(iop, obl, d):
    """-> nearest plane, plane class, source. IOP exists only where IDC's combined geometry check passes."""
    iop, tp, lim = lst(iop), text_plane(d), CFG["plane"]["near_axis_max_deg"]
    if len(iop) == 6:
        r, c = iop[:3], iop[3:]
        n = [abs(r[1]*c[2]-r[2]*c[1]), abs(r[2]*c[0]-r[0]*c[2]), abs(r[0]*c[1]-r[1]*c[0])]
        m = max(n) / math.sqrt(sum(v*v for v in n)); ang = math.degrees(math.acos(min(1, m)))
        near = AXES[n.index(max(n))]
        return near, ("oblique" if ang > lim else near), "orientation"
    if tp:
        o = num(obl)
        return tp, ("oblique" if o is not None and o > lim else tp), "description"
    return None, "unknown", "none"


def object_class(d, sop):
    if sop != "MR Image Storage": return "secondary_capture_or_raw"
    for k in ("localizer", "calibration", "timing", "capture", "projection", "subtraction", "parametric", "reformat", "realtime"):
        if hit("object", k, d): return k
    return "conventional" if d else "conventional_presumed_no_description"


def family(d, sn, ss):
    """Sequence family and source. ScanningSequence is generic; text and sequence name refine it."""
    ss = set(lst(ss))
    if "EP" in ss or hit("family_seqname", "epi", sn): return "EPI", "structured"
    for src, sec, t in (("sequence_name", "family_seqname", sn), ("description", "family_text", d)):
        for k in ("bssfp", "ssfse", "tse", "gre", "se"):
            if k in RX[sec] and hit(sec, k, t):
                if k in ("tse", "ssfse", "se") and ss == {"GR"}: continue
                if k in ("gre", "bssfp") and "SE" in ss: continue
                return {"bssfp": "bSSFP", "ssfse": "single-shot TSE", "tse": "TSE", "gre": "GRE", "se": "SE"}[k], src
    if "SE" in ss: return "SE/TSE unspecified", "structured"
    if "GR" in ss: return "GRE", "structured"
    return "unknown", "none"


def diffusion(d, sn, bvals):
    if len([b for b in lst(bvals)]) and max(lst(bvals)) > 0: return True
    return hit("diffusion", "text", d) or hit("diffusion", "seqname", sn)


def param_weighting(fam, te, tr, sv, d3=False):
    """Parameter-based weighting, used only when no name decides it."""
    if te is None: return None
    if fam == "single-shot TSE" and te >= 50: return "T2"
    if tr is None or tr <= 0: return None
    if fam in ("SE", "TSE", "SE/TSE unspecified"):
        if te >= 60 and tr >= 1500: return "T2"
        if te <= 30 and tr <= 1000: return "T1"
        if te <= 40 and tr >= 1800: return "PD"
    if fam == "GRE" and te <= 8 and tr <= 400 and "SP" in sv: return "T1"
    if fam == "GRE" and d3 and te <= 5 and tr <= 10: return "T1"
    return None


def weighting(d, sn, fam, dwi, te, tr, sv, d3=False, dix=False):
    """T1 / T2 / PD / T2* / T2/T1 (bSSFP) / diffusion / ambiguous / unknown, with source."""
    if dwi: return "diffusion", "name"
    if fam == "bSSFP" or hit("weighting", "bssfp", d): return "T2/T1", "name"
    named = [w for w in ("t1", "t2star", "t2", "pd") if hit("weighting", w, d)]
    strong = [w for w in ("t1", "t2") if re.search(r"(?<![a-z])" + w + r"(?! ?\*)", d)]
    if strong == ["t2"] and "t1" in named and "t2star" not in named: named.remove("t1")
    if strong == ["t1"] and "t2" in named: named.remove("t2")
    if len(named) == 1: return {"t1": "T1", "t2": "T2", "t2star": "T2*", "pd": "PD"}[named[0]], "name"
    if len(named) > 1: return "ambiguous", "name"
    if dix and fam == "GRE": return "T1", "Dixon GRE convention"
    p = param_weighting(fam, te, tr, sv, d3)
    return (p, "parameters") if p else ("unknown", "none")


def dixon(d, n_te, fam):
    """-> is_dixon_or_dual_echo, component, source"""
    m = re.match(r"(water|fat|in ?-?phase|out ?-?phase)\b(?! ?(/|&|and|out))", d)
    if m and fam in ("GRE", "unknown") and (hit("dixon", "named", d) or ":" in d or re.search("lava|3d", d)):
        return True, {"w": "water", "f": "fat", "i": "in_phase", "o": "opposed_phase"}[d[0]], "name"
    m = re.search(r"(?<!t1)(?<!t2)(?<!pd)(?<!rho) (w|f|in|opp)$", d)  # exported component suffix wins over protocol words such as in/out
    if m and re.search(r"\b(in|out|opp)( and)? (in|opp)$", d): m = None  # both echoes named: AX_IN_OPP, OUT_AND_IN
    if m and fam in ("GRE", "unknown") and (m[1] != "f" or re.search(r"dix|flex|vibe", d)): return True, {"w": "water", "f": "fat", "in": "in_phase", "opp": "opposed_phase"}[m[1]], "name"
    nm = hit("dixon", "named", d); io = hit("dixon", "in_opposed", d)
    io = io and fam in ("GRE", "unknown")
    if io or (n_te == 2 and fam == "GRE" and not nm): return True, "in_and_opposed_in_one_series", "name" if io else "two echo times"
    w, f, i, o = (hit("dixon", k, d) for k in ("water", "fat", "in_phase", "opposed"))
    if nm:
        c = [k for k, v in zip(("water", "fat", "in_phase", "opposed_phase"), (w, f, i, o)) if v]
        if n_te > 1 and not c: return True, "several_in_one_series", "name + echo times"
        return True, c[0] if len(c) == 1 else "unknown", "name"
    if fam == "GRE" and re.search(r"in.?phase|out.?(of.?)?phase|opp(osed)?.?phase|\b(ip|oop|opp|op|inphase|outphase)\b", d):
        return True, "in_phase" if i and not o else "opposed_phase" if o and not i else "unknown", "name"
    return False, None, "none"


def fat_suppression(d, comp, dwi, ti_stir):
    if hit("fatsat", "no", d): return "no", "name"
    if comp == "water": return "yes_water_image", "name"
    if comp in ("fat", "in_phase", "opposed_phase", "in_and_opposed_in_one_series"): return "no", "dixon component"
    if hit("fatsat", "yes", d): return "yes", "name"
    if ti_stir: return "yes", "inversion time"
    if dwi: return "yes", "diffusion (usual practice)"
    return "unknown", "none"


def contrast(d, agents, dwi):
    """-> state, source. The tag shows that an agent was recorded, not when it was given."""
    ag = [a for a in lst(agents) if isinstance(a, str) and a.strip()]
    neg = bool(ag) and all(hit("contrast", "tag_negative", a.lower()) for a in ag); pos = bool(ag) and not neg
    post, pre, dyn = (hit("contrast", k, d) for k in ("post", "pre", "dynamic"))
    if pre and (dyn or post): return "dynamic_or_mixed", "name"
    if pre: return "pre", "name"
    if post: return "post", "name"
    if dyn: return "dynamic_or_mixed", "name"
    if pos: return "agent_recorded", "tag"
    if neg: return "none_recorded", "tag"
    return "unknown", "none"


def field_strength(v):
    v = num(v); c = CFG["field_strength"]
    if v is None or v <= 0: return None
    if v in c["gauss_values"]: v /= 10000
    for n in c["nominal"]:
        if abs(v - n) <= c["tolerance"]: return n
    return round(v, 2)


def manufacturer(m, model):
    for t in (m, model):
        t = norm(t)
        for k in RX["manufacturer"]:
            if hit("manufacturer", k, t): return k
    return "Unknown"


def age(a):
    m = re.fullmatch(r"(\d{3})Y", a.upper()) if isinstance(a, str) else None
    return int(m[1]) if m and int(m[1]) > 0 else None
