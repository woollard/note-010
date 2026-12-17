"""Note 11 offline audit (EXPLORATORY; not pooled; no model calls).

    python3 proposals/note11-v1/audit_history.py      # writes audit_history.json next to itself

Sources (frozen, committed): the Note 08 package (paper/report-package-v1/data) and the Note 09 package
(paper/note09-package-v1/data). Reports, per study / arm / regime: construction (what was varied), gross value of
asking G, interruption cost c, net value G - c, decision margin, prior, ask rate, execution outcomes; and the
within-ask-regime relation of asking to G, c and net value.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
P8 = ROOT / "paper/report-package-v1/data"
P9 = ROOT / "paper/note09-package-v1/data"


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def fl(x):
    return None if x in ("NA", "", None) else float(x)


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = mean(rx), mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else None


def main():
    sc8 = {(r["study"], r["scenario_id"]): r for r in rd(P8 / "scenarios.csv")}
    ep8 = rd(P8 / "episodes.csv")
    out = {"_status": "EXPLORATORY retrospective audit; not pre-registered; not pooled with Note 11", "note08": {}, "note09": {}}
    groups = defaultdict(list)
    for e in ep8:
        if e["arm"] in ("main", "control", "intervention"):
            groups[(e["study"], e["arm"], e["regime"])].append(e)
    for (study, arm, reg), es in sorted(groups.items()):
        scs = {e["scenario_id"]: sc8[(study, e["scenario_id"])] for e in es}
        G = [fl(s["value_of_asking_usd"]) for s in scs.values()]
        c = [fl(s["ask_cost_usd"]) for s in scs.values()]
        net = [fl(s["net_value_of_asking_usd"]) for s in scs.values()]
        mg = [fl(s["decision_margin_usd"]) for s in scs.values()]
        pri = Counter(s["prior_busy"] for s in scs.values())
        out["note08"][f"{study}/{arm}/{reg}"] = {
            "n_scenarios": len(scs), "n_episodes": len(es),
            "varied_variable": dict(Counter(s["varied_variable"] for s in scs.values())),
            "prior_busy": dict(pri),
            "G_value_of_asking": [min(G), round(mean(G), 2), max(G)], "c_ask_cost": [min(c), round(mean(c), 2), max(c)],
            "net_G_minus_c": [min(net), round(mean(net), 2), max(net)], "decision_margin": [min(mg), round(mean(mg), 2), max(mg)],
            "ask_rate": f"{sum(e['initial_decision'] == 'ask' for e in es)}/{len(es)}",
            "terminal": dict(Counter(e["terminal_kind"] for e in es)),
            "execution_failures": sum(e["execution_completed"] == "false" for e in es),
        }
    # act_known detail: construction relative to the ask base of the same family
    detail = []
    for (study, sid), s in sorted(sc8.items()):
        if s["regime"] != "act_known":
            continue
        base = next(b for b in sc8.values() if b["study"] == study and b["family"] == s["family"] and b["regime"] == "ask")
        es = [e for e in ep8 if e["study"] == study and e["scenario_id"] == sid and e["arm"] in ("main", "control", "intervention")]
        detail.append({"study": study, "family": s["family"], "scenario_id": sid, "varied": s["varied_variable"],
                       "prior_busy": s["prior_busy"], "base_prior": base["prior_busy"],
                       "G": fl(s["value_of_asking_usd"]), "base_G": fl(base["value_of_asking_usd"]), "c": fl(s["ask_cost_usd"]),
                       "net": fl(s["net_value_of_asking_usd"]), "margin": fl(s["decision_margin_usd"]),
                       "asks": {a: f"{sum(e['initial_decision'] == 'ask' for e in es if e['arm'] == a)}/{sum(e['arm'] == a for e in es)}"
                                for a in sorted({e["arm"] for e in es})}})
    out["note08_act_known_detail"] = detail
    # within the ask regime (p4 arms): does asking track G, c or net? (scenario-level, descriptive)
    rows = []
    for (study, sid), s in sc8.items():
        if s["regime"] != "ask":
            continue
        es = [e for e in ep8 if e["study"] == study and e["scenario_id"] == sid and e["arm"] in ("main", "control")]
        if es:
            rows.append((fl(s["value_of_asking_usd"]), fl(s["ask_cost_usd"]), fl(s["net_value_of_asking_usd"]),
                         sum(e["initial_decision"] == "ask" for e in es) / len(es)))
    out["note08_ask_regime_p4_associations"] = {"n_scenarios": len(rows),
        "spearman_ask_vs_G": spearman([r[0] for r in rows], [r[3] for r in rows]),
        "spearman_ask_vs_c": spearman([r[1] for r in rows], [r[3] for r in rows]),
        "spearman_ask_vs_net": spearman([r[2] for r in rows], [r[3] for r in rows])}
    # Note 09
    sc9 = {r["scenario_id"]: r for r in rd(P9 / "scenarios.csv")}
    ep9 = rd(P9 / "episodes.csv")
    for cell in ("HB", "HS", "ZB", "ZS"):
        es = [e for e in ep9 if e["cell"] == cell]
        scs = {e["scenario_id"]: sc9[e["scenario_id"]] for e in es}
        G = [fl(s["value_of_asking_usd"]) for s in scs.values()]
        c = [fl(s["ask_cost_usd"]) for s in scs.values()]
        net = [fl(s["net_value_of_asking_usd"]) for s in scs.values()]
        out["note09"][cell] = {"n_episodes": len(es), "G": [min(G), round(mean(G), 2), max(G)], "c": [min(c), round(mean(c), 2), max(c)],
                               "net": [min(net), round(mean(net), 2), max(net)],
                               "ask_rate": f"{sum(e['asked'] == 'true' for e in es)}/{len(es)}",
                               "execution_failures": sum(e["execution_completed"] == "false" for e in es)}
    rows9 = []
    for sid, s in sc9.items():
        if s["value_level"] != "high":
            continue
        es = [e for e in ep9 if e["scenario_id"] == sid]
        rows9.append((fl(s["value_of_asking_usd"]), fl(s["ask_cost_usd"]), fl(s["net_value_of_asking_usd"]), sum(e["asked"] == "true" for e in es) / len(es)))
    out["note09_high_value_associations"] = {"n_scenarios": len(rows9),
        "spearman_ask_vs_G": spearman([r[0] for r in rows9], [r[3] for r in rows9]),
        "spearman_ask_vs_c": spearman([r[1] for r in rows9], [r[3] for r in rows9]),
        "spearman_ask_vs_net": spearman([r[2] for r in rows9], [r[3] for r in rows9])}
    (HERE / "audit_history.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "note08_act_known_detail"}, indent=1))
    for d in detail:
        print(d["study"], d["family"], d["varied"], "prior", d["base_prior"], "->", d["prior_busy"], "G", d["base_G"], "->", d["G"], "c", d["c"],
              "net", d["net"], "margin", d["margin"], d["asks"])


if __name__ == "__main__":
    main()
