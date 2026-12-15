"""Deterministic, rule-first anatomical classification of IDC MRI series (Step 2B.1b, provisional).

All anatomical knowledge is in config/*.toml. This module only applies it:
  1. each field is read on its own                      -> read_tag, read_text
  2. collection rules mask or demote field content      -> Classifier.usable
  3. usable evidence is combined in a fixed order       -> Classifier.decide
Every result carries the ids of the rules that produced it. No image, annotation or model
output is used. Evidence types are categories, not probabilities.
"""
from __future__ import annotations

import re
import sys
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
TAG, STUDY, SERIES = "BodyPartExamined", "StudyDescription", "SeriesDescription"


def norm(s) -> str:
    if s is None or (isinstance(s, float) and s != s):
        return ""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


@dataclass
class Evidence:
    """What one field says. `units` keeps junction structures (hip) apart from lists of regions."""
    terms: list = field(default_factory=list)
    units: list = field(default_factory=list)      # (frozenset(regions), junction?)
    targets: list = field(default_factory=list)
    ambiguous: list = field(default_factory=list)  # (term id, options)
    whole_body: bool = False
    object: bool = False

    @property
    def regions(self) -> frozenset:
        return frozenset().union(*[u for u, _ in self.units]) if self.units else frozenset()

    @property
    def junction_only(self) -> bool:
        """One junction structure, not a list of regions."""
        return bool(self.units) and len({u for u, _ in self.units}) == 1 and all(j for _, j in self.units) and len(self.regions) > 1

    @property
    def multi(self) -> bool:
        return len(self.regions) > 1 and not self.junction_only


class Classifier:
    def __init__(self, config: Path = CONFIG):
        rd = lambda n: tomllib.loads((config / n).read_text(encoding="utf-8"))
        self.tax, self.terms_cfg, self.coll, self.dec = (rd(n) for n in ("anatomical_taxonomy.toml", "field_term_rules.toml", "collection_rules.toml", "decision_rules.toml"))
        self.region_order = [r["id"] for r in self.tax["region"]]
        self.target_order = list(self.tax["target"])
        self.target_regions = {k: set(v[1]) for k, v in self.tax["target"].items()}
        self.terms = [dict(t, rx=re.compile(t["regex"]), nrx=re.compile(t["not_regex"]) if "not_regex" in t else None) for t in self.terms_cfg["term"]]
        self.term = {t["id"]: t for t in self.terms}
        self.kind = [(k, re.compile(v)) for k, v in self.terms_cfg["series_kind"].items()]
        self.nest_neutral = {tuple(x) for x in self.tax["nesting"]["field_neutral"]}
        self.nest_tag_study = {tuple(x) for x in self.tax["nesting"]["tag_broad_study_specific"]}
        by = lambda key: {c: r for r in self.coll[key] for c in r["collections"]}
        self.protocol, self.constant = by("protocol"), by("constant_tag")
        self.masks, self.disamb, self.objects, self.cautions = ({}, {}, {}, {})
        # version 0.3, see section 7 of collection_rules.toml
        self.cterms, self.scope_tags, self.coded = by("collection_term"), by("exam_scope_tag"), by("coded_exam")
        for key, d in (("mask", self.masks), ("disambiguation", self.disamb), ("object_type", self.objects), ("caution", self.cautions)):
            for r in self.coll[key]:
                for c in r["collections"]:
                    d.setdefault(c, []).append(r)

    # -- ordering helpers -----------------------------------------------------------------
    def regs(self, s): return [r for r in self.region_order if r in s]
    def tgts(self, s): return [t for t in self.target_order if t in s]

    # -- 1. independent reading of each field ------------------------------------------------
    def _evidence(self, ids) -> Evidence:
        e = Evidence(terms=list(ids))
        for i in ids:
            t = self.term[i]
            if t.get("regions"):
                e.units.append((frozenset(t["regions"]), bool(t.get("junction"))))
            if t.get("target"):
                e.targets.append(t["target"])
            if t.get("options"):
                e.ambiguous.append((i, [tuple(o) for o in t["options"]]))
            e.whole_body |= t.get("scope") == "whole_body"
            e.object |= bool(t.get("object"))
        # "extremities left shoulder": the specific limb replaces the unspecified one
        if e.regions & {"upper_limb", "lower_limb"}:
            e.units = [u for u in e.units if u[0] != frozenset(["limb_unspecified"])]
        # an ambiguous word is settled by a clear word in the same field ("SPINE^THORACIC")
        return self._settle(e, e.regions)

    @staticmethod
    def _settle(e: Evidence, context: frozenset) -> Evidence:
        left = []
        for tid, options in e.ambiguous:
            fit = [o for o in options if o[0] in context]
            if len(fit) == 1:
                e.units.append((frozenset([fit[0][0]]), False))
                if fit[0][1]:
                    e.targets.append(fit[0][1])
            else:
                left.append((tid, options))
        e.ambiguous = left
        return e

    def read_text(self, value) -> Evidence:
        t = norm(value)
        return self._evidence([x["id"] for x in self.terms if t and x["rx"].search(t) and not (x["nrx"] and x["nrx"].search(t))])

    def read_tag(self, value) -> Evidence:
        v = "" if value is None or value != value else str(value).strip()
        if not v:
            return Evidence()
        if v not in self.terms_cfg["body_part_examined"]:
            raise ValueError(f"BodyPartExamined value not in config: {v!r}")
        return self._evidence(self.terms_cfg["body_part_examined"][v])

    def series_kind(self, value) -> str:
        t = norm(value)
        return "; ".join(k for k, rx in self.kind if t and rx.search(t))

    # -- 2. collection rules ------------------------------------------------------------------
    def _masked(self, c, fieldname, raw, rules):
        for r in self.masks.get(c, []):
            if r["field"] != fieldname:
                continue
            hit = (raw is not None and raw == raw and str(raw).strip() in r["match"]) if fieldname == TAG else any(re.search(m, norm(raw)) for m in r["match"])
            if hit:
                rules.append(r["id"])
                return True
        return False

    def usable(self, c, tag, study, series):
        """Evidence left after masks, demotion of constant tags, disambiguation and post-audit refinements."""
        rules, ev = [], {}
        for f, v, read in ((TAG, tag, self.read_tag), (STUDY, study, self.read_text), (SERIES, series, self.read_text)):
            e = read(v)
            if (e.terms) and self._masked(c, f, v, rules):
                e = Evidence()
            for r in self.disamb.get(c, []):
                if any(t == r["term"] for t, _ in e.ambiguous):
                    e.ambiguous = [a for a in e.ambiguous if a[0] != r["term"]]
                    e.units.append((frozenset([r["region"]]), False)); e.targets.append(r["target"]); rules.append(r["id"])
            ev[f] = e
        const = ev[TAG] if c in self.constant and ev[TAG].regions else None
        if const:
            rules.append(self.constant[c]["id"])
            ev[TAG] = Evidence()
        # ambiguous words settled by the other usable fields; a demoted tag may not do this
        for f in (SERIES, STUDY, TAG):
            ctx = frozenset().union(*[ev[g].regions for g in ev if g != f])
            self._settle(ev[f], ctx)
        # post-audit refinements for named exams; a region in SeriesDescription always comes first
        code = None
        if not ev[SERIES].regions:
            hit = lambda r: r is not None and re.search(r["study_match"], norm(study))
            r = self.cterms.get(c)
            if hit(r) and not ev[STUDY].regions:
                ev[STUDY].units.append((frozenset(r["regions"]), False)); rules.append(r["id"])
            r = self.scope_tags.get(c)
            if hit(r) and tag in r["match"]:
                ev[TAG] = Evidence(); rules.append(r["id"])
            r = self.coded.get(c)
            if hit(r):
                code = frozenset(r["candidates"]); rules.append(r["id"])
        return ev, const, rules, code

    # -- 3. combination -----------------------------------------------------------------------
    def decide(self, c, ev, const, code=None):
        """-> regions, possible additional or candidate regions, decision rule, evidence type, fields used"""
        B, S, D = ev[TAG], ev[STUDY], ev[SERIES]
        b, s, d = B.regions, S.regions, D.regions
        none = frozenset()
        if d:
            ctx = b | s
            if not ctx:
                return d, none, "D11", "series_text_only", [SERIES]
            near = any((x, y) in self.nest_neutral or (y, x) in self.nest_neutral for x in d for y in ctx)
            if d & ctx or near:
                if near and not d & ctx and "limb_unspecified" in d:      # "extremity" refined by the context
                    d = frozenset(y for y in ctx if ("limb_unspecified", y) in self.nest_neutral)
                return d, none, "D10", "series_text_corroborated", [SERIES] + [f for f, x in ((TAG, b), (STUDY, s)) if x & d or (near and x)]
            return d, none, "D12", "series_text_over_context", [SERIES]
        if code:                                                           # blocks every later path, also D30, D31 and D40
            return none, code, "U6_undocumented_exam_code", "none", []
        if b and s:
            if b == s:
                return b, none, "D20", "tag_and_study_agree", [TAG, STUDY]
            for x, y in ((B, S), (S, B)):                                  # hip exam + PELVIS tag
                if x.junction_only and y.regions < x.regions:
                    return x.regions, none, "D23", "tag_and_study_agree", [TAG, STUDY]
            if b & s:
                return b & s, (b | s) - (b & s), "D21", "tag_and_study_partial", [TAG, STUDY]
            if len(b) == len(s) == 1:
                (x,), (y,) = b, s
                if (x, y) in self.nest_neutral | self.nest_tag_study:
                    return s, none, "D22", "tag_and_study_agree", [TAG, STUDY]
                if (y, x) in self.nest_neutral:
                    return b, none, "D22", "tag_and_study_agree", [TAG, STUDY]
            return none, b | s, "U2_tag_study_conflict", "none", []
        if b:
            return b, none, "D30", "tag_only", [TAG]
        if s:
            if S.multi:
                return none, s, "U1_multi_region_study", "none", []
            return s, none, "D32", "study_text_only", [STUDY]
        if B.whole_body or S.whole_body or D.whole_body:
            return none, none, "U4_whole_body_station", "none", []
        if c in self.protocol:
            return frozenset(self.protocol[c]["regions"]), none, "D40", "collection_protocol", ["collection protocol"]
        amb = D.ambiguous + S.ambiguous + B.ambiguous
        if amb:
            return none, frozenset(o[0] for _, opts in amb for o in opts), "U3_ambiguous_term", "none", []
        if const:
            return const.regions, none, "D31", "constant_tag_only", [TAG]
        return none, none, "U5_no_evidence", "none", []

    def object_type(self, c, species, study):
        for r in self.objects.get(c, []):
            if "study_match" not in r or re.search(r["study_match"], norm(study)):
                return r["type"], r["represents"], r["id"]
        t = {"Human": "human", "Mouse": "mouse", "Canine": "canine"}.get(species)
        if t is None:
            raise ValueError(f"no object type for {c!r}, species {species!r}")
        return t, "", "O-SPECIES"

    def _pair(self, a: frozenset, b: frozenset) -> str:
        if not a or not b or a & b:
            return ""
        if any((x, y) in self.nest_neutral | self.nest_tag_study or (y, x) in self.nest_neutral | self.nest_tag_study for x in a for y in b):
            return "nested"
        return "disjoint"

    def classify(self, c, species, tag, study, series) -> dict:
        raw = {TAG: self.read_tag(tag), STUDY: self.read_text(study), SERIES: self.read_text(series)}
        otype, represents, orule = self.object_type(c, species, study)
        out = {"object_type": otype, "represented_object": represents}
        for f, k in ((TAG, "tag"), (STUDY, "study"), (SERIES, "series")):
            e = raw[f]
            out[f"reported_terms_{k}"] = "; ".join(e.terms)
            out[f"reported_regions_{k}"] = "; ".join(self.regs(e.regions))
            out[f"reported_focus_{k}"] = "; ".join(self.tgts(e.targets))
        conf = [f"{x}~{y}:{p}" for (x, y) in ((TAG, STUDY), (TAG, SERIES), (STUDY, SERIES)) if (p := self._pair(raw[x].regions, raw[y].regions))]
        ev, const, rules, code = self.usable(c, tag, study, series)
        if otype in ("physical_phantom", "synthetic"):
            reg, other, rule, etype, used, status = frozenset(), frozenset(), "D00", "none", [], "not_applicable"
            rules = []
        else:
            reg, other, rule, etype, used = self.decide(c, ev, const, code)
            status = "inferred" if reg else "unresolved"
        # specific imaging focus: named organ, joint or level that fits an inferred region. Series text first;
        # then tag and study: shared targets if there are any, otherwise all of them, marked as differing
        fit = {f: [x for x in self.tgts(ev[f].targets) if self.target_regions[x] & reg] for f in (TAG, STUDY, SERIES)}
        focus, src = [], ""
        if fit[SERIES]:
            focus, src = fit[SERIES], SERIES
        elif fit[TAG] and fit[STUDY]:
            both = [x for x in fit[TAG] if x in fit[STUDY]]
            focus, src = (both, f"{TAG} + {STUDY}") if both else (self.tgts(fit[TAG] + fit[STUDY]), f"{TAG} and {STUDY} differ")
        elif fit[TAG] or fit[STUDY]:
            src = TAG if fit[TAG] else STUDY
            focus = fit[src]
        p = self.protocol.get(c)
        if reg and not focus and p and p.get("targets") and reg <= set(p["regions"]):
            focus, src = p["targets"], "collection protocol"
        proto = "not documented" if not p else ("not compared" if not reg else "agrees" if reg & set(p["regions"]) else "disagrees")
        # a field is overridden if it names regions and none of them is inferred
        over = [f for f in (TAG, STUDY, SERIES) if reg and raw[f].regions and not raw[f].regions & reg and self._pair(raw[f].regions, reg) == "disjoint"]
        caut = [r["id"] for r in self.cautions.get(c, []) if r["region"] in reg]
        term_rules = [f"{k}:{t}" for f, k in ((TAG, "TAG"), (STUDY, "STUDY"), (SERIES, "SERIES")) for t in raw[f].terms]
        # why are there several regions? "explicitly_named": each region is named by its own term;
        # "junction_structure": at least one region is present only because one structure (e.g. hip) spans it
        named = frozenset().union(*[u for f in used if f in ev for u, junction in ev[f].units if not junction])
        basis = "" if len(reg) < 2 else ("explicitly_named" if reg <= named else "junction_structure")
        reported = self.tgts({t for e in raw.values() for t in e.targets})
        out.update({
            "multi_region_basis": basis, "tag_demoted_as_constant": const is not None and status != "not_applicable",
            "reported_focus_not_adopted": "; ".join(t for t in reported if t not in focus),
            "classification_status": status, "inferred_regions": "; ".join(self.regs(reg)), "n_inferred_regions": len(reg),
            "inferred_imaging_focus": "; ".join(focus), "inferred_imaging_focus_source": src, "evidence_type": etype, "evidence_sources": "; ".join(used),
            "decision_rule": rule, "collection_rules": "; ".join(dict.fromkeys(rules + ([p["id"]] if rule == "D40" else []))),
            "applied_rules": " | ".join(term_rules + [orule] + list(dict.fromkeys(rules + ([p["id"]] if rule == "D40" else []) + caut)) + [rule]),
            "field_conflicts": "; ".join(conf), "overridden_fields": "; ".join(over), "metadata_override": bool(over),
            "possible_additional_regions": "; ".join(self.regs(other)) if reg else "", "candidate_regions": "; ".join(self.regs(other)) if not reg and status == "unresolved" else "",
            "unresolved_reason": rule if status == "unresolved" else "", "collection_protocol_check": proto, "cautions": "; ".join(caut), "series_kind": self.series_kind(series),
        })
        return out
