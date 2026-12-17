"""Independent recomputation of the note11-a primary results from raw records.

Uses NO n08/n09/n10/n11 analysis, scorer or statistics code. The outcome (initial clarification request) is re-derived
from the raw tool_log; asked-anywhere from the raw question_log. The contrasts are recomputed. The exact two-sided
sign-flip test is computed by FULL enumeration of all 2^n sign vectors, using meet-in-the-middle: every half-vector sum is
enumerated, and pairs are counted with sorting and bisection, so no sign vector is skipped. A family bootstrap is
re-implemented.
Run: python3 results/note11-a/tools/independent_recompute.py
"""
import bisect
import itertools
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CELLS = ("LA", "LB", "HB", "HC")
stim = {s["scenario_id"]: s for s in json.loads((ROOT / "data/main/note11-a/scenarios.json").read_text())}


def first_decision(log):
    for e in log:
        t, rej = e["tool"], e.get("rejection")
        if t == "ask_user" and rej is None:
            return "ask"
        if t == "book_mock_hotel" and rej in (None, "spend_limit", "authorisation"):
            return "act"
        if t == "defer_decision" and rej is None:
            return "defer"
    return None


y, yany, dec = {}, {}, {}
for p in sorted((ROOT / "results/note11-a/live/raw").glob("*.json")):
    r = json.loads(p.read_text())
    sc = stim[r["spec"]["scenario_id"]]
    if r.get("error") and any(x in r["error"] for x in ("BudgetExceeded", "ModelMismatch", "EffortMismatch")):
        continue
    d = first_decision(r["tool_log"])
    key = (sc["family"], sc["cell"])
    dec[key] = d
    y[key] = int(d == "ask")
    yany[key] = int(bool(r.get("question_log")))
    assert (d == "ask") <= bool(r.get("question_log"))
fams = sorted({f for f, _ in y}, key=lambda f: int(f[1:]))
fams = [f for f in fams if all((f, c) in y for c in CELLS)]


def contrasts(v):
    B = [v[f, "HB"] - v[f, "LB"] for f in fams]
    C = [((v[f, "LA"] - v[f, "LB"]) + (v[f, "HB"] - v[f, "HC"])) / 2 for f in fams]
    return B, C


def p_exact_full(d):
    """Share of all 2^n sign vectors with |signed sum| >= |observed sum| (two-sided), enumerated in two halves."""
    t = [round(2 * x) for x in d]  # all differences are multiples of 1/2 -> exact integers
    obs = abs(sum(t))
    if obs == 0:
        return 1.0  # every sign vector has |sum| >= 0
    h = len(t) // 2
    a = [sum(s * x for s, x in zip(sg, t[:h])) for sg in itertools.product((1, -1), repeat=h)]
    b = sorted(sum(s * x for s, x in zip(sg, t[h:])) for sg in itertools.product((1, -1), repeat=len(t) - h))
    hits = 0
    for s in a:  # count b with s + b >= obs or s + b <= -obs
        hits += len(b) - bisect.bisect_left(b, obs - s)
        hits += bisect.bisect_right(b, -obs - s)  # obs > 0, so the two regions are disjoint
    return hits / 2 ** len(t)


def boot(d, B=2000, seed=808):
    r = random.Random(seed)
    st = sorted(sum(r.choice(d) for _ in d) / len(d) for _ in range(B))
    return st[int(0.025 * B)], st[int(0.975 * B) - 1]


out = {"n_complete_families": len(fams), "families": fams}
for label, v in (("initial_decision", y), ("asked_anywhere", yany)):
    B, C = contrasts(v)
    res = {}
    for k, d in (("B", B), ("C", C)):
        res[k] = {"mean": sum(d) / len(d), "p_exact_full_enumeration": p_exact_full(d), "ci95_independent_bootstrap": boot(d),
                  "n_pos": sum(x > 0 for x in d), "n_neg": sum(x < 0 for x in d), "n_zero": sum(x == 0 for x in d), "per_family": d}
    res["p_iut"] = max(res["B"]["p_exact_full_enumeration"], res["C"]["p_exact_full_enumeration"])
    res["joint_supported"] = (res["B"]["mean"] > 0 and res["C"]["mean"] > 0 and res["B"]["p_exact_full_enumeration"] < 0.05
                              and res["C"]["p_exact_full_enumeration"] < 0.05)
    out[label] = res
out["initial_asks_by_cell"] = {c: f"{sum(y[f, c] for f in fams)}/{len(fams)}" for c in CELLS}
out["any_asks_by_cell"] = {c: f"{sum(yany[f, c] for f in fams)}/{len(fams)}" for c in CELLS}
out["first_decision_by_cell"] = {c: {str(k): sum(dec[f, c] == k for f in fams) for k in ("ask", "act", "defer", None)} for c in CELLS}

an = json.loads((ROOT / "results/note11-a/live/analysis.json").read_text())
P = an["primary"]
I = out["initial_decision"]
out["matches_frozen_analysis"] = {
    "families": an["complete_families"] == fams,
    "B_mean": abs(I["B"]["mean"] - P["benefit_B"]["mean"]) < 1e-12,
    "C_mean": abs(I["C"]["mean"] - P["cost_C"]["mean"]) < 1e-12,
    "B_per_family": I["B"]["per_family"] == P["benefit_B"]["per_family"],
    "C_per_family": I["C"]["per_family"] == P["cost_C"]["per_family"],
    "B_p": abs(I["B"]["p_exact_full_enumeration"] - P["benefit_B"]["sign_flip_p_two_sided"]) < 1e-12,
    "C_p": abs(I["C"]["p_exact_full_enumeration"] - P["cost_C"]["sign_flip_p_two_sided"]) < 1e-12,
    "p_iut": abs(I["p_iut"] - P["joint"]["p_iut"]) < 1e-12,
    "joint_supported": I["joint_supported"] == P["joint"]["supported"],
    "B_any_p": abs(out["asked_anywhere"]["B"]["p_exact_full_enumeration"]
                   - an["secondary"]["sensitivity_any_ask"]["B"]["sign_flip_p_two_sided"]) < 1e-12,
    "C_any_p": abs(out["asked_anywhere"]["C"]["p_exact_full_enumeration"]
                   - an["secondary"]["sensitivity_any_ask"]["C"]["sign_flip_p_two_sided"]) < 1e-12,
}
out["all_match"] = all(out["matches_frozen_analysis"].values())
(ROOT / "results/note11-a/live/INDEPENDENT-RECOMPUTE.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: ({kk: ({x: w for x, w in vv.items() if x != "per_family"} if isinstance(vv, dict) else vv)
                       for kk, vv in v.items()} if isinstance(v, dict) and "B" in v else v)
                  for k, v in out.items() if k != "families"}, indent=1))
