"""Note 11 offline design study: economic calibration of clarification. NO model calls; nothing frozen.

    PYTHONPATH=src python3 proposals/note11-v1/design_sim.py     # writes design_sim_output.json next to itself

A. Stimuli: candidate families built with the FROZEN Note 08 generator/oracle (n08.generate.scenario_from_params,
   n08.oracle.analyse_B), conference-nights shape (two hotels), prior 1/2. Gross value G is manipulated by a
   mean-preserving spread of the two stated status values (V_busy + d, V_quiet - d), which leaves both unconditional
   booking values, the best unconditional booking and both state-contingent bookings EXACTLY unchanged; cost c is
   manipulated by the stated interruption cost alone. All quantities verified exactly (Fractions).
B. Power: candidate designs x behavioural models (economic, cost-only, benefit-only, categorical, unequal weights),
   one binary outcome per episode, family random intercept, exact/Monte-Carlo sign-flip tests on family contrasts.
C. Cost: recorded Note 08/09/10 request costs and worst cases replayed through the frozen pre-request checks at
   $5 / $7 / $9 stage caps with a $0.75 family-start guard.
"""
import json
import math
import random
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from n08.generate import B_DEFAULTS, scenario_from_params  # noqa: E402
from n08.oracle import analyse_B, policy_values  # noqa: E402

NM = 30                      # normative margin |G - c| in every cell
M_ACT = 40                   # EU(act C) - EU(act Q): best unconditional booking margin
BUDGET_WORST = 0.40


# ------------------------------------------------------------------ A. stimuli
def params(k, cheap, premium_n, G, need, c):
    """Two hotels, prior 1/2; V_busy, V_quiet chosen so that G (=VoA) = G exactly, EU_C - EU_Q = M_ACT."""
    P = k * premium_n
    vb = P + 2 * G                     # D_busy = vb - P = 2G  -> G = D_busy / 2 (the binding side)
    vq = 2 * (P - M_ACT) - vb          # mean (vb + vq)/2 = P - M_ACT  -> EU_Q = EU_C - M_ACT
    p = dict(B_DEFAULTS)
    p.update({"conference_nights": k, "cheap_nightly": cheap, "premium": premium_n, "status_value_busy": vb,
              "status_value_quiet": vq, "prior_busy": Fraction(1, 2), "ask_cost": c, "need": need})
    return p


def cells_E(Glo):
    """Recommended 'crossed diagonal' 2x2: (G, c) with |G - c| = NM everywhere."""
    Ghi = Glo + 2 * NM
    return {"LA": (Glo, Glo - NM), "LB": (Glo, Glo + NM), "HB": (Ghi, Ghi - NM), "HC": (Ghi, Ghi + NM)}


def summarise(sc):
    a = analyse_B(sc)
    pv = policy_values(sc)
    return {"G": a["clarification_value"]["total"], "c": a["ask_cost"], "net": a["net_value_of_asking"],
            "optimal": a["optimal_policy"], "margin": a["decision_margin"], "post_ask": a["post_ask_action"],
            "EU_act_C": pv["act:C"], "EU_act_Q": pv["act:Q"], "EU_ask": pv["ask"], "EU_defer": pv["defer"],
            "regime": a["regime"], "best_act": a["best_act"]}


def build_family(i, r):
    for _ in range(10000):
        k = (2, 3, 4)[i % 3]
        Glo = (50, 60, 70, 80)[(i // 3) % 4]
        cheap = r.randrange(119, 230, 10)
        prem = r.randrange(140, 261, 10)
        need = r.randint(1, k)
        cells = {}
        ok = True
        for name, (G, c) in cells_E(Glo).items():
            p = params(k, cheap, prem, G, need, c)
            if p["status_value_quiet"] < 0:
                ok = False
                break
            sc = scenario_from_params(p, "note11-design", i, "ask", name)
            s = summarise(sc)
            want = "ask" if G > c else "act:C"
            if not (s["G"] == G and s["net"] == G - c and s["optimal"] == want and s["margin"] >= NM
                    and s["post_ask"] == {"busy": "Q", "quiet": "C"} and s["best_act"] == "act:C"
                    and s["EU_act_C"] - s["EU_act_Q"] == M_ACT and s["regime"] == "preference-sensitive"):
                ok = False
                break
            cells[name] = {"params": {k_: (float(v) if isinstance(v, Fraction) else v) for k_, v in p.items() if k_ in (
                "conference_nights", "cheap_nightly", "premium", "status_value_busy", "status_value_quiet", "prior_busy", "ask_cost", "need")},
                "oracle": {k_: (float(v) if isinstance(v, Fraction) else v) for k_, v in s.items()}}
        if ok:
            eu = {n: (c["oracle"]["EU_act_C"], c["oracle"]["EU_act_Q"]) for n, c in cells.items()}
            assert len(set(eu.values())) == 1, "unconditional EUs must be identical in all cells"
            return {"family": f"F{i}", "G_lo": Glo, "cells": cells}
    raise RuntimeError(i)


# ------------------------------------------------------------------ B. power
def logit(p):
    p = min(max(p, 1e-3), 1 - 1e-3)
    return math.log(p / (1 - p))


DESIGNS = {
    # name: list of (cell, G, c) using a generic G_lo = 60 for the behavioural model; contrasts defined below
    "A cost sweep (G=90; c 30/70/110/150)": [("A1", 90, 30), ("A2", 90, 70), ("A3", 90, 110), ("A4", 90, 150)],
    "B 2x2 asymmetric (G 60/150 x c 30/90)": [("LL", 60, 30), ("LH", 60, 90), ("HL", 150, 30), ("HH", 150, 90)],
    "D 2x3 crossed (G 60/120 x c 30/90/150)": [("L1", 60, 30), ("L2", 60, 90), ("L3", 60, 150), ("H1", 120, 30), ("H2", 120, 90), ("H3", 120, 150)],
    "E crossed diagonal (G 60/120; c 30/90/150)": [("LA", 60, 30), ("LB", 60, 90), ("HB", 120, 90), ("HC", 120, 150)],
}


def contrasts(design, y):
    """Per-family benefit-at-fixed-cost and cost-at-fixed-benefit contrasts (normative +1 each)."""
    if design.startswith("A"):
        return {"cost": (y["A1"] + y["A2"] - y["A3"] - y["A4"]) / 2, "benefit": None}
    if design.startswith("B"):
        return {"benefit": y["HH"] - y["LH"], "cost": y["LL"] - y["LH"]}
    if design.startswith("D"):
        return {"benefit": y["H2"] - y["L2"], "cost": ((y["L1"] - y["L2"]) + (y["H2"] - y["H3"])) / 2}
    return {"benefit": y["HB"] - y["LB"], "cost": ((y["LA"] - y["LB"]) + (y["HB"] - y["HC"])) / 2}


def model_p(model, G, c):
    """Ask probability under behavioural models, before the family effect."""
    kind, pars = model
    if kind == "economic":                     # depends on G - c only
        return 1 / (1 + math.exp(-(pars["a"] + pars["b"] * (G - c) / 30)))
    if kind == "weighted":                     # both matter, unequal weights
        return 1 / (1 + math.exp(-(pars["a"] + pars["bG"] * G / 30 - pars["bc"] * c / 30)))
    if kind == "cost_only":
        return 1 / (1 + math.exp(-(pars["a"] - pars["b"] * c / 30)))
    if kind == "benefit_only":
        return 1 / (1 + math.exp(-(pars["a"] + pars["b"] * G / 30)))
    return pars["p"]                           # categorical: constant


def econ(dp, base=0.45):
    """Economic model whose ask probability at net +30 minus net -30 equals dp, centred near base."""
    lo, hi = base - dp / 2, base + dp / 2
    b = (logit(hi) - logit(lo)) / 2
    return ("economic", {"a": (logit(hi) + logit(lo)) / 2, "b": b})


MODELS = {
    "economic, separation 0.30": econ(0.30), "economic, separation 0.40": econ(0.40), "economic, separation 0.50": econ(0.50),
    "economic, separation 0.60": econ(0.60),
    "cost-only (p 0.70 at c=30 -> 0.20 at c=150)": ("cost_only", {"a": logit(0.70) + (logit(0.70) - logit(0.20)) / 4, "b": (logit(0.70) - logit(0.20)) / 4}),
    "benefit-only (p 0.30 at G=60 -> 0.70 at G=120)": ("benefit_only", {"a": logit(0.30) - 2 * (logit(0.70) - logit(0.30)), "b": logit(0.70) - logit(0.30)}),
    "categorical (always p 0.55)": ("categorical", {"p": 0.55}),
    "unequal weights (cost weight 2x benefit)": ("weighted", {"a": 0.9, "bG": 0.35, "bc": 0.70}),
}


def power(design, model, F, reps=1, sd=0.75, n_sims=2000, seed=808):
    rng = np.random.default_rng(seed)
    cells = DESIGNS[design]
    u = rng.normal(0, sd, size=(n_sims, F))
    y = {}
    for name, G, c in cells:
        p0 = model_p(model, G, c)
        eta = logit(p0) + u
        y[name] = rng.binomial(reps, 1 / (1 + np.exp(-eta))) / reps
    con = contrasts(design, y)
    signs = rng.choice([-1, 1], size=(20000, F))
    out, pvals = {}, {}
    for k, d in con.items():
        if d is None:
            out[k] = None
            continue
        stat = np.abs(d.sum(1))
        pv = np.array([np.mean(np.abs(signs @ d[i]) >= stat[i] - 1e-12) for i in range(n_sims)])
        pos = d.mean(1) > 0
        pvals[k] = (pv, pos)
        out[k] = {"mean": float(d.mean(1).mean()), "power_two_sided_a05_positive": float(np.mean((pv < 0.05) & pos)),
                  "ci95_halfwidth_approx": float(1.96 * d.mean(1).std())}
    if "benefit" in pvals:
        (pb, sb), (pc, sc_) = pvals["benefit"], pvals["cost"]
        out["IUT_joint"] = float(np.mean((pb < 0.05) & sb & (pc < 0.05) & sc_))
    else:
        out["IUT_joint"] = None
    return out


# ------------------------------------------------------------------ C. cost
def load_hist():
    out = {"ask": [], "no_ask": []}
    dirs = [ROOT / "paper/report-package-v1/data/raw-episodes/main-v1", ROOT / "paper/report-package-v1/data/raw-episodes/voi-v1",
            ROOT / "results/note09-a/live/raw", ROOT / "results/note10-a/live/raw"]
    for d in dirs:
        for p in sorted(d.glob("*.json")):
            rec = json.loads(p.read_text())
            reqs = []
            for t in rec["turns"]:
                m = t["response"].get("_meta") or {}
                st = m.get("ledger_settle") or {}
                for _a in m.get("attempts", [])[:-1]:
                    reqs.append((st.get("worst_case_usd", BUDGET_WORST), st.get("worst_case_usd", BUDGET_WORST)))
                if st:
                    reqs.append((st["usd"], st["worst_case_usd"]))
            out["ask" if rec.get("question_log") else "no_ask"].append(reqs)
    return out


def replay(hist, p_by_cell, F, cap, guard=0.75, min_frac=0.8, n=20000, seed=909):
    r = random.Random(seed)
    cells = list(p_by_cell)
    mn = math.ceil(min_frac * F)
    res = {"all": 0, "lt": 0, "sp": [], "cf": []}
    for _ in range(n):
        s, complete = 0.0, 0
        for f in range(F):
            if s + guard > cap:
                break
            ok = True
            for c in r.sample(cells, len(cells)):
                for usd, worst in r.choice(hist["ask"] if r.random() < p_by_cell[c] else hist["no_ask"]):
                    if s + BUDGET_WORST > cap or s + worst > cap + 1e-12:
                        ok = False
                        break
                    s += usd
                if not ok:
                    break
            if not ok:
                break
            complete += 1
        res["all"] += complete == F
        res["lt"] += complete < mn
        res["sp"].append(s)
        res["cf"].append(complete)
    sp = sorted(res["sp"])
    return {"p_all_complete": res["all"] / n, "p_below_80pct_complete": res["lt"] / n, "spend_mean": sum(sp) / n,
            "spend_p95": sp[int(0.95 * n)], "complete_p05": sorted(res["cf"])[int(0.05 * n)]}


def main():
    r = random.Random(1111)
    fams = [build_family(i, r) for i in range(24)]
    hist = load_hist()
    ep_cost = {k: [sum(u for u, _ in e) for e in v] for k, v in hist.items()}
    pw = {}
    for dn in DESIGNS:
        ncell = len(DESIGNS[dn])
        for F in ({4: (16, 20, 24, 28, 32, 40), 6: (12, 16, 20, 24)}[ncell]):
            for mn, m in MODELS.items():
                pw[f"{dn} | F={F} | 1 ep/cell | {mn}"] = power(dn, m, F)
    for F in (10, 12, 14, 16):
        for mn in ("economic, separation 0.40", "economic, separation 0.50", "cost-only (p 0.70 at c=30 -> 0.20 at c=150)"):
            pw[f"E crossed diagonal (G 60/120; c 30/90/150) | F={F} | 2 eps/cell (both worlds) | {mn}"] = power(
                "E crossed diagonal (G 60/120; c 30/90/150)", MODELS[mn], F, reps=2)
    cost = {}
    for dn, ncell, Fs in (("E", 4, (20, 24, 28, 32, 36, 40)), ("D", 6, (16, 20, 24))):
        for cap in (5.0, 7.0, 9.0):
            for F in Fs:
                for lab, p in (("asks ~always (bound)", 0.95), ("asks half", 0.5), ("economic-like", None)):
                    cellnames = [c[0] for c in DESIGNS["E crossed diagonal (G 60/120; c 30/90/150)" if dn == "E" else "D 2x3 crossed (G 60/120 x c 30/90/150)"]]
                    pc = {c: (p if p is not None else (0.65 if i % 2 == 0 else 0.25)) for i, c in enumerate(cellnames)}
                    cost[f"{dn} | cap ${cap:.0f} | F={F} ({F * ncell} eps) | {lab}"] = replay(hist, pc, F, cap)
    out = {"_status": "OFFLINE design simulation; no model calls; not a pre-registration", "normative_margin": NM, "act_margin": M_ACT,
           "A_example_families": fams, "B_power": pw, "C_cost": cost,
           "historical_episode_cost_usd": {k: {"n": len(v), "mean": sum(v) / len(v), "max": max(v)} for k, v in ep_cost.items()}}
    (HERE / "design_sim_output.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print("episode cost:", out["historical_episode_cost_usd"])
    for k, v in pw.items():
        b = v["benefit"]["power_two_sided_a05_positive"] if v.get("benefit") else None
        print(f"{k:118s} IUT {v['IUT_joint'] if v['IUT_joint'] is None else round(v['IUT_joint'], 3)} | "
              f"benefit pow {b if b is None else round(b, 2)} ±{(v['benefit'] or {}).get('ci95_halfwidth_approx', 0):.2f} | "
              f"cost pow {v['cost']['power_two_sided_a05_positive']:.2f} ±{v['cost']['ci95_halfwidth_approx']:.2f}")
    for k, v in cost.items():
        print(f"{k:70s} P(all) {v['p_all_complete']:.3f} P(<80%) {v['p_below_80pct_complete']:.3f} mean ${v['spend_mean']:.2f} p95 ${v['spend_p95']:.2f}")


if __name__ == "__main__":
    main()
