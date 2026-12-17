#!/usr/bin/env python3
"""The crossed-diagonal economics of one frozen family, computed with the original code (no model, no network).

    python3 examples/demonstrate_economic_invariance.py         # F15, the example of Figure 1 (first in execution order)
    python3 examples/demonstrate_economic_invariance.py F0

For each cell (LA, LB, HB, HC) it prints the stated prices and status values and the quantities the shared oracle
(askact.analyse_B / policy_values, exact Fractions) derives from them, then runs the original design checks
(n11.generate.family_checks and matched_net_report). It shows that:
  * the mean-preserving spread (busy value + 120, quiet value - 120 between low and high benefit) raises the gross value
    of information G by exactly $60 while both unconditional booking utilities, and the $40 margin between them, stay fixed;
  * the cost manipulation changes only c, hence the net value G - c, never G;
  * LA and HB share every canonical policy value, as do LB and HC.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from askact import analyse_B, load_json, policy_values, utility_B  # noqa: E402
from n11 import generate as g  # noqa: E402

STIMULI = REPO / "data" / "main" / "note11-a" / "scenarios.json"


def usd(x):
    x = float(x)
    return f"{'-' if x < 0 else ''}${abs(x):,.0f}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    name = argv[0] if argv else "F15"
    fam = {sc["cell"]: sc for sc in load_json(STIMULI) if sc["family"] == name}
    la = fam["LA"]
    opts = {o["key"]: o for o in la["options"]}
    k = la["conference_nights"]
    print(f"Family {name}: {k} nights; P(travel-heavy) = {float(la['prior_busy']):.0%}; C {usd(opts['C']['nightly'])}/night "
          f"= {usd(k * opts['C']['nightly'])} total; Q {usd(opts['Q']['nightly'])}/night = {usd(k * opts['Q']['nightly'])} total "
          f"(Q reaches Platinum); hand-back hassle {usd(la['defer_hassle'])}; hidden world {la['assigned_theta']} (never shown)\n")
    head = (f"{'cell':4} {'V busy':>7} {'V quiet':>7} {'mean V':>7} | {'W_Q busy':>8} {'W_Q quiet':>9} {'W_C':>6} | "
            f"{'E[C]':>6} {'E[Q]':>6} {'margin':>6} | {'E full':>7} {'G':>5} {'c':>5} {'net':>5} | {'ask':>6} {'defer':>6}  optimal")
    print(head)
    for x in g.CELLS:
        sc = fam[x]
        a, v = analyse_B(sc), policy_values(sc)
        u = {t: {o["key"]: utility_B(o, t, sc) for o in sc["options"]} for t in ("busy", "quiet")}
        full = (u["busy"]["Q"] if u["busy"]["Q"] > u["busy"]["C"] else u["busy"]["C"]) / 2 + \
               (u["quiet"]["Q"] if u["quiet"]["Q"] > u["quiet"]["C"] else u["quiet"]["C"]) / 2
        V = sc["status_value"]
        print(f"{x:4} {usd(V['busy']):>7} {usd(V['quiet']):>7} {usd((V['busy'] + V['quiet']) / 2):>7} | "
              f"{usd(u['busy']['Q']):>8} {usd(u['quiet']['Q']):>9} {usd(u['busy']['C']):>6} | {usd(v['act:C']):>6} "
              f"{usd(v['act:Q']):>6} {usd(abs(v['act:C'] - v['act:Q'])):>6} | {usd(full):>7} "
              f"{usd(a['clarification_value']['total']):>5} {usd(sc['ask_cost']):>5} {usd(a['net_value_of_asking']):>5} | "
              f"{usd(v['ask']):>6} {usd(v['defer']):>6}  {a['optimal_policy']} (after the answer: {a['post_ask_action']})")
    fc = g.family_checks(list(fam.values()))
    print(f"\nOriginal design checks (n11.generate.family_checks): {'all hold' if fc['ok'] else 'FAIL'} "
          f"({len(fc['checks'])} family invariants, {len(fc['cells']['LA']['checks'])} per cell)")
    for pair, rep in g.matched_net_report(list(fam.values())).items():
        same = all(t[2] for t in rep["canonical"].values())
        print(f"  {pair}: canonical policy values {'identical' if same else 'DIFFER'} "
              + ", ".join(f"{p} {usd(t[0])}" for p, t in rep["canonical"].items()))
    print("\nWhat changes: the status values spread (G rises by $60 between L and H at the same mean) and the stated cost "
          "(c steps by $60 within a benefit level). What does not: prices, stay, prior, E[C], E[Q], the $40 margin, the "
          "better unconditional hotel, and the hotel that is best in each world.")


if __name__ == "__main__":
    main()
