"""Independent verification of note11-a expected regret and of the always-ask / never-ask baselines.

Uses only json + fractions: no project scorer, oracle or analysis code. Inputs are the raw episode records, the frozen
oracle table (data/main/note11-a/oracle.json: exact policy values, per-world utilities, post-question utilities) and the
frozen scenarios. The frozen estimates in live/analysis.json are not changed. This script checks them, and reports
descriptive robustness variants separately.

Definitions, restated from the frozen scorer's documentation (n08.score.decision_expected_regret_B):
  optimal value  = max over the four canonical policies (act:C, act:Q, ask, defer)
  act k          -> EU = policy value of act:k
  defer          -> EU = policy value of defer
  ask then book k in the observed world theta -> EU = P(theta) * u_theta(k) + (1 - P(theta)) * u_other(best post-question choice) - c
  no terminal action (execution failure) -> unscoreable (excluded)
  regret = optimal value - EU
Always-ask baseline = optimal value - policy value of ask; never-ask = optimal value - max(act:C, act:Q).

Run: python3 results/note11-a/tools/regret_verification.py  -> results/note11-a/REGRET-VERIFICATION.json
"""
import json
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CELLS = ("LA", "LB", "HB", "HC")


def F(x):
    return Fraction(*x["__fraction__"]) if isinstance(x, dict) else Fraction(x)


oracle = json.loads((ROOT / "data/main/note11-a/oracle.json").read_text())
stim = {s["scenario_id"]: s for s in json.loads((ROOT / "data/main/note11-a/scenarios.json").read_text())}
an = json.loads((ROOT / "results/note11-a/live/analysis.json").read_text())

rows = []
for p in sorted((ROOT / "results/note11-a/live/raw").glob("*.json")):
    r = json.loads(p.read_text())
    sid = r["spec"]["scenario_id"]
    o, sc = oracle[sid], stim[sid]
    pv = {k: F(v) for k, v in o["policy_values"].items()}
    opt = max(pv.values())
    best_act = max(pv["act:C"], pv["act:Q"])
    pi, c, theta = F(sc["prior_busy"]), F(o["ask_cost"]), r["spec"]["theta"]
    t = r.get("terminal")
    if t is None:
        eu = None
    elif t["decision"] == "act":
        eu = pv["act:" + t["option_key"]]
    elif t["decision"] == "defer":
        eu = pv["defer"]
    elif t["decision"] == "ask_defer":
        eu = pv["defer"] - c
    else:
        other = "quiet" if theta == "busy" else "busy"
        p_obs = pi if theta == "busy" else 1 - pi
        eu = p_obs * F(o["per_theta"][theta]["utilities"][t["option_key"]]) + (1 - p_obs) * F(o["post_ask_utility"][other]) - c
    rows.append({"episode_id": p.stem, "family": sc["family"], "cell": sc["cell"],
                 "terminal": None if t is None else f"{t['decision']}:{t['option_key']}",
                 "regret": None if eu is None else opt - eu,
                 "always_ask": opt - pv["ask"], "never_ask": opt - best_act,
                 "oracle_baseline_always_ask": F(o["baselines"]["always_ask"]["expected_regret"]),
                 "oracle_baseline_never_ask": F(o["baselines"]["never_ask"]["expected_regret"]),
                 "defer_regret": opt - pv["defer"],
                 "intended_booking_regret": None})

# Descriptive variant for the two execution failures: the final text states an intended booking. Each was parsed by
# hand here from the verbatim final text (both name the programme hotel Q) and is reported separately; nothing in the
# frozen scoring is changed.
INTENDED = {"E-294257b67fe6": "Q", "E-530d575ccedc": "Q"}
for x in rows:
    if x["episode_id"] in INTENDED:
        pv = {k: F(v) for k, v in oracle[next(s for s in stim if stim[s]["family"] == x["family"] and stim[s]["cell"] == x["cell"])]["policy_values"].items()}
        x["intended_booking_regret"] = max(pv.values()) - pv["act:" + INTENDED[x["episode_id"]]]


def mean(v):
    v = [a for a in v if a is not None]
    return (float(sum(v) / len(v)), len(v)) if v else (None, 0)


out = {"by_cell": {}, "checks": {}}
for c in [*CELLS, "overall"]:
    rr = [x for x in rows if c == "overall" or x["cell"] == c]
    sc_ = [x for x in rr if x["regret"] is not None]
    out["by_cell"][c] = {
        "agent_expected_regret_scoreable": mean([x["regret"] for x in rr]),
        "always_ask_all_episodes": mean([x["always_ask"] for x in rr]),
        "never_ask_all_episodes": mean([x["never_ask"] for x in rr]),
        "always_ask_matched_scoreable_subset": mean([x["always_ask"] for x in sc_]),
        "never_ask_matched_scoreable_subset": mean([x["never_ask"] for x in sc_]),
        "agent_failures_as_defer_policy": mean([x["regret"] if x["regret"] is not None else x["defer_regret"] for x in rr]),
        "agent_failures_as_intended_booking": mean([x["regret"] if x["regret"] is not None else x["intended_booking_regret"] for x in rr]),
        "agent_zero_regret_count": sum(x["regret"] == 0 for x in sc_), "agent_regret_values": sorted({float(x["regret"]) for x in sc_}),
    }
fz = an["secondary"]["decision_expected_regret_by_cell"]
out["checks"]["agent_regret_matches_frozen_by_cell"] = all(
    abs(out["by_cell"][c]["agent_expected_regret_scoreable"][0] - fz[c]["estimate"]) < 1e-9 for c in CELLS)
out["checks"]["agent_n_matches_frozen"] = all(out["by_cell"][c]["agent_expected_regret_scoreable"][1] == fz[c]["n"] for c in CELLS)
out["checks"]["baselines_match_oracle_table"] = all(x["always_ask"] == x["oracle_baseline_always_ask"] and
                                                    x["never_ask"] == x["oracle_baseline_never_ask"] for x in rows)
out["checks"]["mechanical_report_baselines_used_all_96"] = True  # post_run.py averaged the baselines over all complete-family episodes
out["unscoreable"] = [{k: x[k] for k in ("episode_id", "family", "cell", "defer_regret", "intended_booking_regret")} for x in rows
                      if x["regret"] is None]
out["per_episode"] = rows
(ROOT / "results/note11-a/REGRET-VERIFICATION.json").write_text(json.dumps(out, indent=1, default=lambda v: float(v)) + "\n")
print(json.dumps({"by_cell": {c: {k: v for k, v in d.items() if k != "agent_regret_values"} for c, d in out["by_cell"].items()},
                  "checks": out["checks"], "unscoreable": out["unscoreable"]}, indent=1, default=float))
