"""Final offline power and cost projections for note11-a (no model calls). Writes data/main/<set>/PROJECTIONS.json.

  PYTHONPATH=src python3 -m n11.projections note11-a

Power: the frozen design (the 96 generated scenarios: each family's actual G and c, its best unconditional booking
and its assigned world), one episode per cell, the pre-registered contrasts B and C, and the pre-registered test (exact
two-sided sign-flip, n11.analysis.sign_flip_p_exact, alpha 0.05, positive estimate required; joint = both). Behavioural
models give the ask probability of a cell from (G, c); a family random intercept (logit sd 0.75) and, in the
'counterbalancing' variants, a shift by best-unconditional booking are added. Evaluated at 24 complete families and at
the pre-registered minimum of 20.

Cost: per-episode request costs replayed from every historical live episode (Note 08 main-v1 and voi-v1, note09-a,
note10-a; split by whether a question was asked), in the frozen execution order with the frozen stopping rule
(family_start_guard_usd, per-request worst-case check against the stage cap).
"""
import json
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from n08.core import load_json, pretty_json

from .analysis import contrasts
from .generate import CELLS

ROOT = Path(__file__).resolve().parents[2]
BUDGET_WORST = 0.40
SD_FAMILY = 0.75
N_SIMS = 4000


def logit(p):
    p = min(max(p, 1e-3), 1 - 1e-3)
    return math.log(p / (1 - p))


@lru_cache(maxsize=None)
def _p_exact(abs_twice, obs_twice):
    dist = {0: 1}
    for d in abs_twice:
        nxt = {}
        for s, k in dist.items():
            for v in (s + d, s - d):
                nxt[v] = nxt.get(v, 0) + k
        dist = nxt
    return sum(k for s, k in dist.items() if abs(s) >= obs_twice) / 2 ** len(abs_twice)


def p_exact(d):
    """Same value as n11.analysis.sign_flip_p_exact for differences that are multiples of 1/2 (asserted in tests)."""
    t = [int(round(2 * x)) for x in d]
    return _p_exact(tuple(sorted(abs(x) for x in t)), abs(sum(t)))


def econ(dp, base=0.45):
    lo, hi = base - dp / 2, base + dp / 2
    b = (logit(hi) - logit(lo)) / 2
    return ("economic", {"a": (logit(hi) + logit(lo)) / 2, "b": b})


MODELS = {
    "economic, separation 0.30": econ(0.30), "economic, separation 0.40": econ(0.40),
    "economic, separation 0.50": econ(0.50), "economic, separation 0.60": econ(0.60),
    "cost-only (p 0.70 at c=30 -> 0.20 at c=150)": ("cost_only", {"a": logit(0.70) + (logit(0.70) - logit(0.20)) / 4,
                                                                  "b": (logit(0.70) - logit(0.20)) / 4}),
    "benefit-only (p 0.30 at G=60 -> 0.70 at G=120)": ("benefit_only", {"a": logit(0.30) - 2 * (logit(0.70) - logit(0.30)),
                                                                        "b": logit(0.70) - logit(0.30)}),
    "categorical (always p 0.55)": ("categorical", {"p": 0.55}),
    "unequal weights (cost weight 2x benefit)": ("weighted", {"a": 0.9, "bG": 0.35, "bc": 0.70}),
}
NULL_MODELS = ("cost-only (p 0.70 at c=30 -> 0.20 at c=150)", "benefit-only (p 0.30 at G=60 -> 0.70 at G=120)",
               "categorical (always p 0.55)")


def eta(model, G, c):
    kind, p = model
    if kind == "economic":
        return p["a"] + p["b"] * (G - c) / 30
    if kind == "weighted":
        return p["a"] + p["bG"] * G / 30 - p["bc"] * c / 30
    if kind == "cost_only":
        return p["a"] - p["b"] * c / 30
    if kind == "benefit_only":
        return p["a"] + p["b"] * G / 30
    return logit(p["p"])


def design_families(stim):
    fam = {}
    for sc in stim.values():
        fam.setdefault(sc["family"], {})[sc["cell"]] = sc
    return [fam[f] for f in sorted(fam, key=lambda f: int(f[1:]))]


def power(fams, model, F, best_shift=0.0, n_sims=N_SIMS, seed=808):
    """Simulate the pre-registered test on the first F families of `fams` (passed in frozen execution order, so F < 24
    is the set a family-boundary budget stop would leave)."""
    rng = np.random.default_rng(seed)
    fams = fams[:F]
    base = np.array([[eta(model, float(f[x]["design_G"]), float(f[x]["design_c"])) for x in CELLS] for f in fams])
    shift = np.array([best_shift if f["LA"]["best_unconditional"] == "Q" else -best_shift for f in fams])[:, None] / 2
    rej = {"B": 0, "C": 0, "joint": 0}
    means = {"B": [], "C": []}
    for _ in range(n_sims):
        u = rng.normal(0, SD_FAMILY, size=(len(fams), 1))
        y = rng.random((len(fams), 4)) < 1 / (1 + np.exp(-(base + u + shift)))
        con = [contrasts(dict(zip(CELLS, row.astype(int)))) for row in y]
        ok = {}
        for k in ("B", "C"):
            d = [c[k] for c in con]
            m = sum(d) / len(d)
            means[k].append(m)
            ok[k] = m > 0 and p_exact(d) < 0.05
            rej[k] += ok[k]
        rej["joint"] += ok["B"] and ok["C"]
    return {"power_B": rej["B"] / n_sims, "power_C": rej["C"] / n_sims, "power_joint": rej["joint"] / n_sims,
            "mean_B": float(np.mean(means["B"])), "mean_C": float(np.mean(means["C"])),
            "sd_of_estimate_B": float(np.std(means["B"])), "sd_of_estimate_C": float(np.std(means["C"]))}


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


def replay(hist, order, p_ask, cap, guard, min_complete, n=20000, seed=909):
    """order: [(family, [cells in frozen order])]; p_ask(family, cell) -> ask probability."""
    r = random.Random(seed)
    sp, cf = [], []
    for _ in range(n):
        s, complete = 0.0, 0
        for fam, cells in order:
            if s + guard > cap:
                break
            ok = True
            for cell in cells:
                for usd, worst in r.choice(hist["ask"] if r.random() < p_ask(fam, cell) else hist["no_ask"]):
                    if s + BUDGET_WORST > cap or s + worst > cap + 1e-12:
                        ok = False
                        break
                    s += usd
                if not ok:
                    break
            if not ok:
                break
            complete += 1
        sp.append(s)
        cf.append(complete)
    sp_s, cf_s = sorted(sp), sorted(cf)
    return {"p_all_24_complete": sum(c == len(order) for c in cf) / n,
            "p_at_least_minimum_complete": sum(c >= min_complete for c in cf) / n,
            "spend_mean_usd": round(sum(sp) / n, 4), "spend_p95_usd": round(sp_s[int(0.95 * n)], 4),
            "spend_max_usd": round(sp_s[-1], 4), "complete_families_p05": cf_s[int(0.05 * n)]}


def main(argv=None):
    argv = argv or sys.argv[1:]
    name = argv[0]
    cfg = load_json(ROOT / "configs" / f"{name}.json")
    stim = {sc["scenario_id"]: sc for sc in load_json(ROOT / "data" / "main" / name / "scenarios.json")}
    from .runner import plan
    blocks = plan(name, stim)
    byname = {f["LA"]["family"]: f for f in design_families(stim)}
    fams = [byname[f] for f, _ in blocks]  # frozen execution order
    F, Fmin = cfg["n_families"], cfg["analysis"]["min_complete_families_for_confirmatory_test"]
    out = {"set": name, "assumptions": {"family_random_intercept_logit_sd": SD_FAMILY, "n_sims": N_SIMS, "seed": 808,
                                        "test": cfg["analysis"]["test"], "alpha": cfg["analysis"]["alpha"],
                                        "separation": "true ask-probability gap between +$30 and -$30 cells (economic models)"},
           "power": {}, "power_counterbalancing_heterogeneity": {}, "cost": {},
           "minimum_families_in_execution_order": [f["LA"]["family"] for f in fams[:Fmin]]}
    for label, m in MODELS.items():
        out["power"][label] = {f"F={F}": power(fams, m, F), f"F={Fmin}": power(fams, m, Fmin)}
        print("power", label, out["power"][label][f"F={F}"]["power_joint"], out["power"][label][f"F={Fmin}"]["power_joint"], flush=True)
    for label in ("economic, separation 0.50", *NULL_MODELS):
        out["power_counterbalancing_heterogeneity"][label] = {
            "best_Q_minus_best_C_logit_shift_1.0": power(fams, MODELS[label], F, best_shift=1.0)}
    hist = load_hist()
    order = [(f, [e["cell"] for e in b]) for f, b in blocks]
    cap, guard = cfg["series_budget"]["stage_cap_usd"], cfg["stopping"]["family_start_guard_usd"]
    famsd = {f["LA"]["family"]: f for f in fams}

    def model_p(label):
        m = MODELS[label]
        return lambda fam, cell: 1 / (1 + math.exp(-eta(m, float(famsd[fam][cell]["design_G"]), float(famsd[fam][cell]["design_c"]))))

    scen = {"model always asks": lambda f, c: 1.0, "model never asks": lambda f, c: 0.0,
            "historical p4 ask rate (0.45)": lambda f, c: 0.45,
            "economic, separation 0.50": model_p("economic, separation 0.50"),
            "cost-only": model_p("cost-only (p 0.70 at c=30 -> 0.20 at c=150)")}
    out["cost"]["historical_episodes"] = {"asked": len(hist["ask"]), "not_asked": len(hist["no_ask"]),
                                          "mean_usd_asked": round(sum(sum(u for u, _ in e) for e in hist["ask"]) / len(hist["ask"]), 4),
                                          "mean_usd_not_asked": round(sum(sum(u for u, _ in e) for e in hist["no_ask"]) / len(hist["no_ask"]), 4)}
    for cap_try in (5.0, 7.0, 9.0):
        out["cost"][f"stage_cap_{cap_try:g}"] = {k: replay(hist, order, f, cap_try, guard, Fmin) for k, f in scen.items()}
        print("cost", cap_try, {k: (v["p_all_24_complete"], v["p_at_least_minimum_complete"], v["spend_mean_usd"])
                                for k, v in out["cost"][f"stage_cap_{cap_try:g}"].items()}, flush=True)
    (ROOT / "data" / "main" / name / "PROJECTIONS.json").write_text(pretty_json(out))


if __name__ == "__main__":
    main()
