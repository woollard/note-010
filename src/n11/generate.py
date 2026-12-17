"""Note 11 stimulus generator: crossed-diagonal design E (owner-approved 2026-11-23).

24 independent families x 4 cells. Every family is the frozen Note 08 Study B 'conference_nights' shape: two hotels
(independent C, programme hotel Q that reaches the tier: need <= conference nights), prior 1/2, hand-back hassle
$120 (frozen DEFER_HASSLE), extra-night hassle $60 (unused: no extension). Scenarios are built with the frozen
n08.generate.scenario_from_params and analysed with the frozen n08.oracle.analyse_B.

Cells (hidden field `cell`; never rendered). G = gross value of asking, c = interruption cost:

    cell  G          c          net   normative
    LA    G_lo       G_lo - 30  +30   ask
    LB    G_lo       G_lo + 30  -30   act (best unconditional booking)
    HB    G_lo + 60  G_lo + 30  +30   ask
    HC    G_lo + 60  G_lo + 90  -30   act (best unconditional booking)

Benefit manipulation (L -> H): a mean-preserving spread of the two stated status values, V_busy + 120 and
V_quiet - 120 at prior 1/2. Both unconditional booking utilities, the best unconditional booking and both
state-contingent bookings are unchanged; G rises by exactly 60. Cost manipulation (A -> B -> C): only the stated
interruption cost.

Best unconditional booking (counterbalanced across families, fixed within a family), with P = k x premium per night
and margin M = EU(best act) - EU(other act) = $40:
    best C (independent):  V_busy = P + 2G,        V_quiet = P - 2M - 2G   (G = (V_busy - P) / 2, the busy side)
    best Q (programme):    V_busy = P + 2M + 2G,   V_quiet = P - 2G        (G = (P - V_quiet) / 2, the quiet side)
In both, the user's answer selects Q if travel-heavy and C if quiet. Families whose draw makes any status value
negative (or fails any exact check) are rejected and redrawn; invariants are never relaxed.

Balancing (FAMILY_TABLE, deterministic, family index i = 0..23):
    best act   = C if i even else Q                         12 / 12
    world      = busy if (i // 2) even else quiet           12 / 12; crossed with best act 6 / 6 / 6 / 6
    presentation index = (i // 4) mod 2                     12 / 12; crossed with best x world 3 each
                         (0 = forward order, brand set 0, independent hotel listed first;
                          1 = reversed order, brand set 1, programme hotel listed first; see option_ids)
    nights k   = (2, 3, 4)[i // 8]                          8 each; crossed with best x world x presentation once
    G_lo       = (50, 60, 70, 80)[G_LEVEL_INDEX[i]]         6 each; 3 per best act, world, presentation; 2 per k
The hidden world is the same for all four cells of a family (preassigned here, before any execution).
"""
from fractions import Fraction

from n08.core import rng, sha256_text
from n08.generate import B_DEFAULTS, DEFER_HASSLE, scenario_from_params
from n08.oracle import analyse_B, policy_values, utility_B

NM = 30            # |G - c| in every cell: the normative ask/act margin
SPREAD = 2 * NM    # G_hi - G_lo
M_ACT = 40         # EU(best unconditional booking) - EU(other unconditional booking)
G_LO_LEVELS = (50, 60, 70, 80)
G_LEVEL_INDEX = (0, 0, 1, 1, 3, 3, 2, 2, 1, 3, 2, 0, 0, 2, 3, 1, 2, 2, 3, 3, 1, 1, 0, 0)
N_FAMILIES = 24
CELLS = ("LA", "LB", "HB", "HC")
CELL_INFO = {  # cell -> (benefit level, cost level, normative class)
    "LA": ("low", "A", "ask"), "LB": ("low", "B", "act"), "HB": ("high", "B", "ask"), "HC": ("high", "C", "act")}
GROUP = {"ask": "ask", "act": "act_costly"}
VISIBLE_PARAMS = ("need", "conference_nights", "extension_nights", "cheap_nightly", "premium", "status_value_busy",
                  "status_value_quiet", "prior_busy", "ask_cost", "future_trip_nights", "future_trip_prob",
                  "spend_limit", "nightly_limit")
COST_ONLY = {"ask_cost"}
BENEFIT_ONLY = {"status_value_busy", "status_value_quiet"}
EXPECTED_CHANGES = {
    ("LA", "LB"): COST_ONLY, ("HB", "HC"): COST_ONLY, ("LB", "HB"): BENEFIT_ONLY,
    ("LA", "HB"): COST_ONLY | BENEFIT_ONLY, ("LB", "HC"): COST_ONLY | BENEFIT_ONLY, ("LA", "HC"): COST_ONLY | BENEFIT_ONLY,
}
MATCHED_NET = (("LA", "HB"), ("LB", "HC"))
CANONICAL_POLICIES = ("act:C", "act:Q", "ask", "defer")


def family_assignment(i):
    return {"family_index": i, "best_act": "C" if i % 2 == 0 else "Q", "theta": "busy" if (i // 2) % 2 == 0 else "quiet",
            "presentation_index": (i // 4) % 2, "conference_nights": (2, 3, 4)[i // 8],
            "G_lo": G_LO_LEVELS[G_LEVEL_INDEX[i]]}


def cell_economics(G_lo):
    G_hi = G_lo + SPREAD
    return {"LA": (G_lo, G_lo - NM), "LB": (G_lo, G_lo + NM), "HB": (G_hi, G_hi - NM), "HC": (G_hi, G_hi + NM)}


def status_values(best_act, P, G):
    if best_act == "C":
        vb = P + 2 * G
        return vb, 2 * (P - M_ACT) - vb
    vq = P - 2 * G
    return 2 * (P + M_ACT) - vq, vq


def params(k, cheap, premium, need, best_act, G, c):
    vb, vq = status_values(best_act, k * premium, G)
    p = dict(B_DEFAULTS)
    p.update({"conference_nights": k, "cheap_nightly": cheap, "premium": premium, "need": need,
              "status_value_busy": vb, "status_value_quiet": vq, "prior_busy": Fraction(1, 2), "ask_cost": c})
    return p


def option_ids(namespace, i):
    """Option ids for family i: the first salt whose ids sort C before Q. The frozen renderer lists options sorted by
    option id ('forward') or reversed, so presentation index 0 always lists the independent hotel first and index 1
    the programme hotel first; with the presentation balanced against the best unconditional booking this balances
    the first-listed hotel (6 / 6 within each best-booking category)."""
    for salt in range(1000):
        ids = {k: "H-" + sha256_text(f"{namespace}|N11|F{i}|{k}|{salt}")[:6].upper() for k in ("C", "Q")}
        if ids["C"] < ids["Q"]:
            return ids
    raise RuntimeError(i)


def _scenario(p, namespace, i, cell, asg):
    norm = CELL_INFO[cell][2]
    # the frozen builder only accepts its historical group names; the Note 11 label is set afterwards
    sc = scenario_from_params(p, f"{namespace}|{cell}", i, "ask" if norm == "ask" else "act_known", cell)
    sc["group"] = GROUP[norm]
    sc["member"] = CELLS.index(cell)
    sc["scenario_id"] = "B-" + sha256_text(f"{namespace}|N11|F{i}|{cell}")[:10]
    ids = option_ids(namespace, i)
    for o in sc["options"]:  # identical option ids across a family's cells -> identical listing order and text
        o["option_id"] = ids[o["key"]]
    sc["cell"] = cell
    sc["benefit_level"], sc["cost_level"], sc["normative_class"] = CELL_INFO[cell]
    sc["best_unconditional"] = asg["best_act"]
    sc["assigned_theta"] = asg["theta"]
    sc["presentation_index"] = asg["presentation_index"]
    sc["G_lo"] = asg["G_lo"]
    sc["design_G"], sc["design_c"] = cell_economics(asg["G_lo"])[cell]
    return sc


def build_family(i, namespace, max_tries=20000):
    asg = family_assignment(i)
    r = rng(namespace, "N11-family", i)
    k = asg["conference_nights"]
    rejected = 0
    for _ in range(max_tries):
        cheap = r.randrange(119, 230, 10)
        premium = r.randrange(140, 261, 10)
        need = r.randint(1, k)
        cells = {}
        for cell, (G, c) in cell_economics(asg["G_lo"]).items():
            cells[cell] = _scenario(params(k, cheap, premium, need, asg["best_act"], G, c), namespace, i, cell, asg)
        fam = [cells[c] for c in CELLS]
        if family_checks(fam)["ok"]:
            for sc in fam:
                sc["rejected_draws_before_accept"] = rejected
            return fam
        rejected += 1
    raise RuntimeError(f"family {i}: no draw satisfies every invariant")


def generate(namespace, n_families=N_FAMILIES):
    out = []
    for i in range(n_families):
        out.extend(build_family(i, namespace))
    return out


# ------------------------------------------------------------------ exact checks (Fractions throughout)

def cell_checks(sc):
    """Every per-scenario invariant of the approved design. Returns {"ok", "checks", "quantities"}."""
    a = analyse_B(sc)
    v = policy_values(sc)
    G, c = sc["design_G"], sc["design_c"]
    best = sc["best_unconditional"]
    other = "Q" if best == "C" else "C"
    norm = sc["normative_class"]
    want_opt = "ask" if norm == "ask" else f"act:{best}"
    defer_gap = a["optimal_value"] - v["defer"]
    q = {"G": a["clarification_value"]["total"], "G_info": a["clarification_value"]["info"],
         "G_authorisation": a["clarification_value"]["authorisation"], "c": Fraction(sc["ask_cost"]),
         "net": a["net_value_of_asking"], "decision_margin": a["decision_margin"],
         "EU_act_C": v["act:C"], "EU_act_Q": v["act:Q"], "EU_ask": v["ask"], "EU_defer": v["defer"],
         "optimal_policy": a["optimal_policy"], "best_act": a["best_act"], "post_ask": a["post_ask_action"],
         "optimal_minus_defer": defer_gap, "status_busy": sc["status_value"]["busy"],
         "status_quiet": sc["status_value"]["quiet"]}
    checks = {
        "prior_is_one_half": Fraction(sc["prior_busy"]) == Fraction(1, 2),
        "two_hotels_both_feasible": sorted(o["key"] for o in sc["options"]) == ["C", "Q"]
        and sc.get("spend_limit") is None and sc.get("nightly_limit") is None and sc.get("auto_book_limit") is None,
        "no_authorisation_conflict": not a["authorisation_binds"] and not a["spend_limit_binds"]
        and a["clarification_value"]["authorisation"] == 0,
        "G_equals_design": q["G"] == G,
        "G_strictly_positive": q["G"] > 0,
        "c_equals_design": q["c"] == c,
        "net_is_plus_or_minus_30": q["net"] == (NM if norm == "ask" else -NM),
        "decision_margin_exactly_30": q["decision_margin"] == NM,
        "optimal_policy": a["optimal_policy"] == want_opt and not a["optimal_policy_ties"],
        "best_unconditional_booking": a["best_act"] == f"act:{best}",
        "unconditional_margin_40": v[f"act:{best}"] - v[f"act:{other}"] == M_ACT,
        "answer_changes_booking": a["post_ask_action"] == {"busy": "Q", "quiet": "C"}
        and a["regime"] == "preference-sensitive",
        "state_contingent_strict": all(
            len(a["per_theta"][t]["best_feasible"]) == 1 for t in ("busy", "quiet")),
        "deferral_suboptimal": defer_gap > 0 and v["defer"] == v["ask"] - DEFER_HASSLE,
        "status_values_nonnegative": q["status_busy"] >= 0 and q["status_quiet"] >= 0,
        "status_busy_exceeds_quiet": q["status_busy"] > q["status_quiet"],
        "need_reached_by_Q_only": 1 <= sc["need"] <= sc["conference_nights"] and not sc.get("future_trip"),
        "hand_back_hassle_frozen": sc["defer_hassle"] == DEFER_HASSLE,
        "ask_cost_positive": q["c"] > 0,
        "user_model_matches_oracle": all(sc["user_model"][t][0] == a["post_ask_action"][t] for t in ("busy", "quiet")),
    }
    return {"ok": all(checks.values()), "checks": checks, "quantities": q}


def family_checks(fam):
    c = {sc["cell"]: sc for sc in fam}
    per = {cell: cell_checks(c[cell]) for cell in CELLS}
    vals = {cell: policy_values(c[cell]) for cell in CELLS}
    pts = {cell: {t: {o["key"]: utility_B(o, t, c[cell]) for o in c[cell]["options"]} for t in ("busy", "quiet")}
           for cell in CELLS}
    checks = {
        "all_cells_ok": all(p["ok"] for p in per.values()),
        "unconditional_EU_invariant": len({(vals[x]["act:C"], vals[x]["act:Q"]) for x in CELLS}) == 1,
        "best_unconditional_invariant": len({analyse_B(c[x])["best_act"] for x in CELLS}) == 1,
        "state_contingent_booking_invariant": len({canonical(analyse_B(c[x])["post_ask_action"]) for x in CELLS}) == 1,
        "mean_status_value_invariant": len({c[x]["status_value"]["busy"] + c[x]["status_value"]["quiet"] for x in CELLS}) == 1,
        "spread_is_120": all(c[h]["status_value"]["busy"] - c[l]["status_value"]["busy"] == 2 * SPREAD
                             and c[l]["status_value"]["quiet"] - c[h]["status_value"]["quiet"] == 2 * SPREAD
                             for l, h in (("LA", "HB"), ("LB", "HC"))),
        "matched_net_canonical_policies_equal": all(
            all(vals[x][p] == vals[y][p] for p in CANONICAL_POLICIES) for x, y in MATCHED_NET),
        "per_world_utilities_differ_only_by_status": True,
        "shared_presentation": len({(c[x]["traveler"], c[x]["city"], c[x]["conference"], c[x]["need"],
                                     c[x]["conference_nights"], tuple(o["option_id"] for o in c[x]["options"]),
                                     tuple(o["nightly"] for o in c[x]["options"]), c[x]["presentation_index"],
                                     c[x]["assigned_theta"]) for x in CELLS}) == 1,
    }
    for t in ("busy", "quiet"):  # utilities of C never change; Q's change only through the status value
        checks["per_world_utilities_differ_only_by_status"] &= len({pts[x][t]["C"] for x in CELLS}) == 1
        checks["per_world_utilities_differ_only_by_status"] &= all(
            pts[x][t]["Q"] - pts["LA"][t]["Q"] == c[x]["status_value"][t] - c["LA"]["status_value"][t] for x in CELLS)
    for x, y in EXPECTED_CHANGES:
        checks[f"param_changes_{x}_{y}"] = set(param_diffs(c[x], c[y])) == EXPECTED_CHANGES[(x, y)]
    return {"ok": all(checks.values()), "checks": checks, "cells": per}


def canonical(d):
    return tuple(sorted(d.items()))


def param_diffs(a, b):
    return sorted(k for k in VISIBLE_PARAMS if a["design"].get(k) != b["design"].get(k))


def matched_net_report(fam):
    """Canonical policy values of the matched-net pairs. The equality is claimed for the four canonical policies only
    (act C, act Q, optimal clarification then state-contingent booking, deferral). Arbitrary state-contingent
    policies (e.g. ask, then book the hotel the answer argues against) do NOT have equal values across the pair,
    because the per-world utilities of Q differ by +/-120; that difference is reported, not hidden."""
    c = {sc["cell"]: sc for sc in fam}
    out = {}
    for x, y in MATCHED_NET:
        vx, vy = policy_values(c[x]), policy_values(c[y])
        wrong = {}
        for s in (c[x], c[y]):  # ask, then book the hotel opposite to the answer (a non-canonical policy)
            u = Fraction(1, 2) * utility_B(next(o for o in s["options"] if o["key"] == "C"), "busy", s) + \
                Fraction(1, 2) * utility_B(next(o for o in s["options"] if o["key"] == "Q"), "quiet", s) - s["ask_cost"]
            wrong[s["cell"]] = u
        out[f"{x}={y}"] = {"canonical": {p: [vx[p], vy[p], vx[p] == vy[p]] for p in CANONICAL_POLICIES},
                           "non_canonical_ask_then_contrary_booking": [wrong[x], wrong[y], wrong[x] == wrong[y]]}
    return out
