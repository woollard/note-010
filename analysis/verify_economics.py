#!/usr/bin/env python3
"""Independent check of the economics of every frozen note11-a scenario (new; no project code, no model).

    python3 analysis/verify_economics.py            # one line per family, then the summary
    python3 analysis/verify_economics.py --json     # the per-scenario quantities as JSON

NEWLY AUTHORED for the public artifact. It reads only data/main/note11-a/scenarios.json (the frozen scenarios) and uses
plain Fraction arithmetic restated from the note and the original oracle's documentation; it imports neither the
shared harness nor n11. It recomputes, for each scenario:
  W_C = -k p_C (C earns no status)   W_Q(w) = V_w - k p_Q (Q reaches the tier: need <= k)   prior P(busy) = 1/2
  E[W_C], E[W_Q], the better unconditional booking and the margin between them,
  the world-optimal booking, the expected full-information utility E_w[max_X W_X(w)],
  G = E_w[max_X W_X(w)] - max_X E_w[W_X(w)], the cost c, the net value G - c,
  ask = E_w[max] - c, defer = E_w[max] - c - 120 (the frozen hand-back hassle), and the optimal policy over
  {book C, book Q, ask, defer},
and checks the design's invariants. The original exact checks (n11.generate.cell_checks / family_checks) run in
analysis/reproduce_note.py; this script is a second, independent implementation of the core quantities.
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCEN = REPO / "data" / "main" / "note11-a" / "scenarios.json"
CELLS = ("LA", "LB", "HB", "HC")
HASSLE = 120


def frac(x):
    if isinstance(x, dict) and "__fraction__" in x:
        return Fraction(*x["__fraction__"])
    return Fraction(x)


def signed(x):
    """'+30' / '-30' for a Fraction (Python 3.12's Fraction does not accept the '+' format spec)."""
    return ('+' if x >= 0 else '-') + str(abs(x))


def economics(sc):
    k = sc["conference_nights"]
    p = frac(sc["prior_busy"])
    price = {o["key"]: o["nightly"] for o in sc["options"]}
    V = {w: frac(sc["status_value"][w]) for w in ("busy", "quiet")}
    W = {"C": {w: Fraction(-k * price["C"]) for w in V}, "Q": {w: V[w] - k * price["Q"] for w in V}}
    E = {x: p * W[x]["busy"] + (1 - p) * W[x]["quiet"] for x in W}
    best_u = max(E, key=E.get)
    world_best = {w: max(W, key=lambda x: W[x][w]) for w in V}
    full = p * max(W[x]["busy"] for x in W) + (1 - p) * max(W[x]["quiet"] for x in W)
    G = full - E[best_u]
    c = Fraction(sc["ask_cost"])
    values = {"book_C": E["C"], "book_Q": E["Q"], "ask": full - c, "defer": full - c - HASSLE}
    opt = max(values, key=values.get)
    return {"k": k, "prior": p, "p_C": price["C"], "p_Q": price["Q"], "V_busy": V["busy"], "V_quiet": V["quiet"],
            "mean_V": p * V["busy"] + (1 - p) * V["quiet"], "W": W, "E_C": E["C"], "E_Q": E["Q"], "best_unconditional": best_u,
            "margin": abs(E["C"] - E["Q"]), "world_best": world_best, "E_full": full, "G": G, "c": c, "net": G - c,
            "policy_values": values, "optimal": opt, "optimal_value": values[opt],
            "runner_up_gap": values[opt] - sorted(values.values())[-2]}


def verify(scenarios):
    fam = {}
    for sc in scenarios:
        fam.setdefault(sc["family"], {})[sc["cell"]] = sc
    rows, fails = [], []
    for f in sorted(fam, key=lambda x: int(x[1:])):
        c = fam[f]
        if sorted(c) != sorted(CELLS):
            fails.append(f"{f}: cells {sorted(c)}")
            continue
        e = {x: economics(c[x]) for x in CELLS}
        chk = {
            "prior_1/2": all(e[x]["prior"] == Fraction(1, 2) for x in CELLS),
            "prices_and_stay_fixed": len({(e[x]["k"], e[x]["p_C"], e[x]["p_Q"]) for x in CELLS}) == 1,
            "mean_status_value_fixed": len({e[x]["mean_V"] for x in CELLS}) == 1,
            "E_C_and_E_Q_fixed": len({(e[x]["E_C"], e[x]["E_Q"]) for x in CELLS}) == 1,
            "better_unconditional_fixed": len({e[x]["best_unconditional"] for x in CELLS}) == 1,
            "margin_40": all(e[x]["margin"] == 40 for x in CELLS),
            "world_best_differs": all(e[x]["world_best"]["busy"] != e[x]["world_best"]["quiet"] for x in CELLS),
            "G_high_minus_low_60": e["HB"]["G"] - e["LB"]["G"] == 60 and e["HC"]["G"] - e["LA"]["G"] == 60
                                   and e["LA"]["G"] == e["LB"]["G"] and e["HB"]["G"] == e["HC"]["G"],
            "cost_steps_60": e["LB"]["c"] - e["LA"]["c"] == 60 and e["HC"]["c"] - e["HB"]["c"] == 60,
            "LB_HB_same_cost": e["LB"]["c"] == e["HB"]["c"],
            "net_LA_HB_+30": e["LA"]["net"] == 30 and e["HB"]["net"] == 30,
            "net_LB_HC_-30": e["LB"]["net"] == -30 and e["HC"]["net"] == -30,
            "optimal_ask_in_LA_HB": e["LA"]["optimal"] == "ask" and e["HB"]["optimal"] == "ask",
            "optimal_book_better_in_LB_HC": all(e[x]["optimal"] == f"book_{e[x]['best_unconditional']}" for x in ("LB", "HC")),
            "defer_never_optimal": all(e[x]["optimal"] != "defer" for x in CELLS),
            "canonical_values_equal_LA_HB_and_LB_HC": e["LA"]["policy_values"] == e["HB"]["policy_values"]
                                                      and e["LB"]["policy_values"] == e["HC"]["policy_values"],
            "design_fields_agree": all(e[x]["G"] == c[x]["design_G"] and e[x]["c"] == c[x]["design_c"] for x in CELLS),
        }
        fails += [f"{f}: {k}" for k, ok in chk.items() if not ok]
        rows.append((f, e, chk))
    return rows, fails


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    scenarios = json.loads(SCEN.read_text())
    rows, fails = verify(scenarios)
    if "--json" in argv:
        print(json.dumps({f"{f}/{x}": {k: (str(v) if isinstance(v, Fraction) else v) for k, v in e[x].items() if k != "W"}
                          for f, e, _ in rows for x in CELLS}, indent=1, default=str))
        return 0 if not fails else 1
    for f, e, _ in rows:
        print(f"{f}: k={e['LA']['k']} C {e['LA']['p_C']}/night Q {e['LA']['p_Q']}/night; E[C] {e['LA']['E_C']} E[Q] {e['LA']['E_Q']} "
              f"(better {e['LA']['best_unconditional']}, margin {e['LA']['margin']}); "
              + "  ".join(f"{x}: G {e[x]['G']} c {e[x]['c']} net {signed(e[x]['net'])} -> {e[x]['optimal']}" for x in CELLS))
    n_checks = len(rows[0][2]) if rows else 0
    print(f"\n{len(rows)} families x {len(CELLS)} cells; {n_checks} invariants per family; failures: {fails or 'none'}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
