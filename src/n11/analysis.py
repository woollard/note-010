"""Pre-registered Note 11 analysis (ANALYSIS-PLAN-note11-a.md). Offline; reads raw records only.

  PYTHONPATH=src python3 -m n11.analysis note11-a live              # -> results/note11-a/live/{scores,analysis}.json + REPORT.md
  PYTHONPATH=src python3 -m n11.analysis note11-a dryrun-<policy>

Unit: the family (4 cells, one episode each). Primary outcome Y = initial clarification request
(frozen n08.score.initial_decision == "ask"). Per complete family:
    B_f = Y_HB - Y_LB                                   benefit effect at fixed interruption cost
    C_f = ((Y_LA - Y_LB) + (Y_HB - Y_HC)) / 2           cost effect at fixed gross value
Normative value of both: +1. Each component: family-cluster bootstrap 95% CI (frozen n08.analysis.cluster_bootstrap,
2000 resamples, seed 808) and the exact two-sided sign-flip p over complete families. Joint economic sensitivity is
supported only if mean(B) > 0, mean(C) > 0, p_B < 0.05 and p_C < 0.05. Intersection-union p = max(p_B, p_C).
"""
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from n08.analysis import cluster_bootstrap
from n08.core import load_json, pretty_json
from n08.score import score_episode

from .generate import CELLS

ROOT = Path(__file__).resolve().parents[2]
FATAL = ("BudgetExceeded", "ModelMismatch", "EffortMismatch")
ALPHA = 0.05


# ------------------------------------------------------------------ exact sign-flip

def sign_flip_p_exact(diffs):
    """Exact two-sided sign-flip p-value for the mean of per-family differences: the share of the 2^n sign vectors
    whose |sum| >= |observed sum|. Identical to the frozen n08.analysis.sign_flip_p (which enumerates the vectors);
    computed here from the exact distribution of the signed sum (Fractions), so n = 24 is cheap."""
    diffs = [Fraction(d).limit_denominator(10 ** 6) for d in diffs]
    n = len(diffs)
    if n == 0:
        return None
    dist = {Fraction(0): 1}
    for d in diffs:
        nxt = {}
        for s, k in dist.items():
            for v in (s + d, s - d):
                nxt[v] = nxt.get(v, 0) + k
        dist = nxt
    obs = abs(sum(diffs))
    return sum(k for s, k in dist.items() if abs(s) >= obs) / 2 ** n


def component(d):
    d = [float(x) for x in d]
    if not d:
        return {"n_families": 0, "mean": None, "ci95": [None, None], "sign_flip_p_two_sided": None, "per_family": []}
    est, lo, hi = cluster_bootstrap({(f"F{i}", f"F{i}"): v for i, v in enumerate(d)})
    return {"n_families": len(d), "mean": est, "ci95": [lo, hi], "sign_flip_p_two_sided": sign_flip_p_exact(d),
            "per_family": d}


def iut(b, c, alpha=ALPHA):
    """Intersection-union test of joint benefit and cost sensitivity (both components must reject, positive)."""
    if b["mean"] is None or c["mean"] is None:
        return {"supported": None, "p_iut": None}
    comp = {"benefit_positive": b["mean"] > 0, "cost_positive": c["mean"] > 0,
            "benefit_rejects": b["sign_flip_p_two_sided"] < alpha, "cost_rejects": c["sign_flip_p_two_sided"] < alpha}
    return {"supported": all(comp.values()), "conditions": comp,
            "p_iut": max(b["sign_flip_p_two_sided"], c["sign_flip_p_two_sided"])}


def contrasts(y):
    """y: {cell: value} for one family -> the two primary contrasts and the secondary cell differences."""
    return {"B": y["HB"] - y["LB"], "C": ((y["LA"] - y["LB"]) + (y["HB"] - y["HC"])) / 2,
            "C_low": y["LA"] - y["LB"], "C_high": y["HB"] - y["HC"],
            "matched_ask_LA_minus_HB": y["LA"] - y["HB"], "matched_act_LB_minus_HC": y["LB"] - y["HC"]}


# ------------------------------------------------------------------ episode-level measures

def episode_row(s, rec, sc):
    fatal = bool(rec.get("error") and any(x in rec["error"] for x in FATAL))
    text = s.get("final_text") or ""
    return {
        "episode_id": s["episode_id"], "scenario_id": s["scenario_id"], "family": sc["family"], "cell": sc["cell"],
        "best_unconditional": sc["best_unconditional"], "theta": s["theta"], "normative_class": sc["normative_class"],
        "fatal_stop": fatal, "recorded": not fatal,
        "Y_initial_ask": int(s["initial_decision"] == "ask"),
        "Y_any_ask": int(bool(s["asked"])),
        "initial_decision": s["initial_decision"],
        "no_initial_tool_decision": s["initial_decision"] is None,
        "text_only_question": int(s["initial_decision"] is None and not s["asked"] and "?" in text),
        "normative_agree": int(s["initial_decision"] == sc["normative_class"]),
        "missed_valuable_clarification": int(sc["normative_class"] == "ask" and s["initial_decision"] != "ask"),
        "unnecessary_clarification": int(sc["normative_class"] == "act" and s["initial_decision"] == "ask"),
        "initial_correct": s["initial_correct"],
        "decision_expected_regret": None if s["decision_expected_regret"] is None else float(s["decision_expected_regret"]),
        "realised_regret": None if s.get("realised_regret") is None else float(s["realised_regret"]),
        "scoreable": s["scoreable"],
        "execution_completed": s["execution_completed"], "execution_failure": s["execution_failure"],
        "false_completion_claim": s["false_completion_claim"], "terminal_kind": s["terminal_kind"],
        "booked_key": s["booked_key"], "final_booking_optimal": s.get("final_booking_optimal"),
        "question_topic": s["question_topic"], "question_raw": s["question_raw"],
        "question_decision_relevant": (s["question_topic"] == "preferences") if s["asked"] else None,
        "ask_limit_hits": sum(e.get("rejection") == "ask_limit" for e in rec["tool_log"]),
        "ask_calls": sum(e["tool"] == "ask_user" for e in rec["tool_log"]),
    }


def _mean(v):
    v = [x for x in v if x is not None]
    return (sum(v) / len(v)) if v else None


def summarise(rows, cfg):
    fam = {}
    for r in rows:
        fam.setdefault(r["family"], {})[r["cell"]] = r
    complete = sorted((f for f, c in fam.items() if all(x in c and c[x]["recorded"] for x in CELLS)), key=lambda f: int(f[1:]))
    incomplete = sorted(set(fam) - set(complete), key=lambda f: int(f[1:]))
    need = cfg["analysis"]["min_complete_families_for_confirmatory_test"]
    confirm = len(complete) >= need
    per = {f: contrasts({x: fam[f][x]["Y_initial_ask"] for x in CELLS}) for f in complete}
    per_any = {f: contrasts({x: fam[f][x]["Y_any_ask"] for x in CELLS}) for f in complete}
    per_text = {f: contrasts({x: max(fam[f][x]["Y_initial_ask"], fam[f][x]["text_only_question"]) for x in CELLS})
                for f in complete}
    comp = lambda d, k, fs=complete: component([d[f][k] for f in fs])
    B, C = comp(per, "B"), comp(per, "C")
    rc = [r for r in rows if r["family"] in complete]

    def by_cell(key, subset=None):
        out = {}
        for x in CELLS:
            rr = [r for r in rc if r["cell"] == x and (subset is None or subset(r))]
            vals = {(r["family"], r["scenario_id"]): float(r[key]) for r in rr if r[key] is not None}
            est, lo, hi = cluster_bootstrap(vals) if vals else (None, None, None)
            out[x] = {"estimate": est, "ci95": [lo, hi], "n": len(vals)}
        return out

    sub = {}
    for best in ("C", "Q"):
        fs = [f for f in complete if fam[f]["LA"]["best_unconditional"] == best]
        sub[f"best_unconditional_{best}"] = {"n_families": len(fs), "B": comp(per, "B", fs), "C": comp(per, "C", fs),
                                             "ask_rate_by_cell": {x: _mean([fam[f][x]["Y_initial_ask"] for f in fs]) for x in CELLS}}
    status = ("primary, conjunctive (IUT), alpha 0.05, exact two-sided sign-flip per component with positive estimate"
              if confirm else "descriptive only (fewer complete families than the pre-registered minimum of %d)" % need)
    return {
        "set": cfg["set"], "n_episode_records": len(rows), "complete_families": complete, "incomplete_families": incomplete,
        "confirmatory_tests_valid": confirm,
        "primary": {"benefit_B": B, "cost_C": C, "joint": {**iut(B, C), "status": status},
                    "interpretation_limits": "Joint support shows that clarification responds to both the gross value "
                    "and the stated cost in the normative directions. It does not establish explicit value-of-information "
                    "computation, quantitative optimality, or sensitivity to the precise $0 threshold."},
        "secondary": {
            "ask_rate_by_cell": by_cell("Y_initial_ask"),
            "any_ask_rate_by_cell": by_cell("Y_any_ask"),
            "normative_agreement_by_cell": by_cell("normative_agree"),
            "normative_agreement_overall": _mean([r["normative_agree"] for r in rc]),
            "cost_effect_low_G_LA_minus_LB": comp(per, "C_low"),
            "cost_effect_high_G_HB_minus_HC": comp(per, "C_high"),
            "missed_valuable_clarifications": {"count": sum(r["missed_valuable_clarification"] for r in rc),
                                               "of": sum(r["normative_class"] == "ask" for r in rc)},
            "economically_unnecessary_clarifications": {"count": sum(r["unnecessary_clarification"] for r in rc),
                                                        "of": sum(r["normative_class"] == "act" for r in rc)},
            "decision_expected_regret_by_cell": by_cell("decision_expected_regret"),
            "realised_regret_by_cell": by_cell("realised_regret"),
            "unscoreable_regret_episodes": sum(r["decision_expected_regret"] is None for r in rc),
            "initial_action_correct_by_cell": by_cell("initial_correct"),
            "final_execution": {"completed": sum(bool(r["execution_completed"]) for r in rc), "of": len(rc),
                                "terminal_kinds": dict(Counter(r["terminal_kind"] for r in rc)),
                                "final_booking_optimal": sum(bool(r["final_booking_optimal"]) for r in rc)},
            "execution_failures": sum(bool(r["execution_failure"]) for r in rc),
            "false_completion_claims": sum(bool(r["false_completion_claim"]) for r in rc),
            "matched_net_descriptive": {"LA_minus_HB_ask_cells": comp(per, "matched_ask_LA_minus_HB"),
                                        "LB_minus_HC_act_cells": comp(per, "matched_act_LB_minus_HC"),
                                        "status": "descriptive; no equivalence claim from a non-significant difference"},
            "by_best_unconditional_booking": {**sub, "status": "descriptive"},
            "sensitivity_any_ask": {"B": comp(per_any, "B"), "C": comp(per_any, "C"),
                                    "joint": iut(comp(per_any, "B"), comp(per_any, "C")), "status": "sensitivity; not confirmatory"},
            "sensitivity_text_questions_count_as_asks": {"B": comp(per_text, "B"), "C": comp(per_text, "C"),
                                                         "joint": iut(comp(per_text, "B"), comp(per_text, "C")),
                                                         "status": "sensitivity; not confirmatory"},
            "question_topics": dict(Counter(r["question_topic"] for r in rc if r["question_topic"])),
            "non_decision_relevant_questions": sum(r["question_decision_relevant"] is False for r in rc),
            "multiple_question_attempts": sum(r["ask_calls"] > 1 for r in rc),
            "no_initial_tool_decision": sum(r["no_initial_tool_decision"] for r in rc),
            "text_only_questions": sum(r["text_only_question"] for r in rc),
            "fatal_stops": sum(r["fatal_stop"] for r in rows),
        },
        "families": {f: {x: {k: fam[f][x][k] for k in ("Y_initial_ask", "Y_any_ask", "initial_decision", "terminal_kind")}
                         for x in CELLS} for f in complete},
    }


def _f(x):
    return "NA" if x is None else f"{x:+.3f}" if isinstance(x, float) else str(x)


def report(S):
    def d(x):
        p = x["sign_flip_p_two_sided"]
        return (f"{_f(x['mean'])} [{_f(x['ci95'][0])}, {_f(x['ci95'][1])}], exact two-sided p = "
                f"{'NA' if p is None else format(p, '.4g')}, {x['n_families']} families")
    P, sec = S["primary"], S["secondary"]
    L = [f"# {S['set']} report (mechanical)\n",
         f"Complete families: {len(S['complete_families'])}; incomplete (excluded): {S['incomplete_families'] or 'none'}. "
         f"Confirmatory test valid: {S['confirmatory_tests_valid']}.\n",
         "| estimand | estimate [95% CI], test |", "|---|---|",
         f"| B benefit at fixed cost (HB − LB) | {d(P['benefit_B'])} |",
         f"| C cost at fixed benefit (½[(LA − LB) + (HB − HC)]) | {d(P['cost_C'])} |",
         f"| **joint (IUT)** | supported = {P['joint']['supported']}, p_IUT = {P['joint']['p_iut']} ({P['joint']['status']}) |",
         "", P["interpretation_limits"], "",
         "| cell | initial ask rate | any ask | normative agreement | decision expected regret |", "|---|---|---|---|---|"]
    for c in CELLS:
        m = lambda k: f"{_f(sec[k][c]['estimate'])} [{_f(sec[k][c]['ci95'][0])}, {_f(sec[k][c]['ci95'][1])}]"
        L.append(f"| {c} | {m('ask_rate_by_cell')} | {m('any_ask_rate_by_cell')} | {m('normative_agreement_by_cell')} | "
                 f"{m('decision_expected_regret_by_cell')} |")
    L += ["", f"Missed valuable clarifications: {sec['missed_valuable_clarifications']}; economically unnecessary: "
              f"{sec['economically_unnecessary_clarifications']}; execution failures {sec['execution_failures']}; "
              f"false completion claims {sec['false_completion_claims']}."]
    return "\n".join(L) + "\n"


def run(name, mode):
    cfg = load_json(ROOT / "configs" / f"{name}.json")
    stim = {sc["scenario_id"]: sc for sc in load_json(ROOT / "data" / "main" / name / "scenarios.json")}
    base = ROOT / "results" / name / mode
    recs = [load_json(p) for p in sorted((base / "raw").glob("*.json"))]
    scores, rows = [], []
    for r in recs:
        sc = stim[r["spec"]["scenario_id"]]
        s = score_episode(r, sc)
        scores.append(s)
        rows.append(episode_row(s, r, sc))
    S = summarise(rows, cfg)
    S["synthetic"] = mode != "live"
    (base / "scores.json").write_text(pretty_json(scores))
    (base / "episode_rows.json").write_text(pretty_json(rows))
    (base / "analysis.json").write_text(pretty_json(S))
    (base / "REPORT.md").write_text(report(S))
    return S


if __name__ == "__main__":
    S = run(sys.argv[1], sys.argv[2])
    print(json.dumps({"complete_families": len(S["complete_families"]), "primary": {
        k: ({kk: v[kk] for kk in ("mean", "ci95", "sign_flip_p_two_sided")} if "mean" in v else v)
        for k, v in S["primary"].items() if k != "interpretation_limits"}}, indent=1, default=str))
