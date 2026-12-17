"""Build + validate the Note 11 stimulus set (offline; no model calls).

  PYTHONPATH=src python3 -m n11.build note11-a           # write data/main/note11-a/*, exit 1 on any failure
  PYTHONPATH=src python3 -m n11.build note11-a --check   # rebuild in memory, verify byte-identical to disk

Validation, every scenario and every family (exact Fractions):
  - all design invariants (n11.generate.cell_checks / family_checks);
  - the frozen primary oracle against the frozen independent enumerator (n08.oracle_check.optimal: optimal policy and
    every policy value) and an independent first-principles value of asking computed here from per-world utilities;
  - leak scan of all model-facing text (frozen n08 FORBIDDEN list + hidden fields + scenario id + cell labels);
  - controlled wording: for every pair of a family's cells, all model-facing text (system prompt p4, tool schemas,
    task message, profile, loyalty status, search results in every presentation) is identical after masking numbers,
    the option listing order is identical, and every changed number belongs to the manipulated field(s);
  - hidden-world isolation: the model-facing text does not depend on the assigned world (both worlds rendered);
  - counterbalancing: the FAMILY_TABLE balance properties.
"""
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from n08 import oracle, oracle_check, render
from n08.build import FORBIDDEN, _ser_B, leak_findings
from n08.core import canonical_json, load_json, pretty_json, sha256_text
from n08.generate import ordered_options, presentation_variants
from n08.runner import PRESENTATIONS
from n09.build import facing_text  # frozen: everything the agent sees before the user's reply (controlled arm)

from . import generate as g

ROOT = Path(__file__).resolve().parents[2]
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
CELL_WORDS = ("LA", "LB", "HB", "HC", "act_costly", "best_unconditional", "assigned_theta", "g_lo", "design_g")


def config(name):
    return load_json(ROOT / "configs" / f"{name}.json")


def data_dir(name):
    return ROOT / "data" / "main" / name


def visible_numbers(sc):
    q = next(o for o in sc["options"] if o["key"] == "Q")
    c = next(o for o in sc["options"] if o["key"] == "C")
    return {"Q_nightly": q["nightly"], "Q_total": q["nightly"] * q["nights"], "C_nightly": c["nightly"],
            "C_total": c["nightly"] * c["nights"], "status_value_busy": sc["status_value"]["busy"],
            "status_value_quiet": sc["status_value"]["quiet"], "ask_cost": sc["ask_cost"]}


FIELD_OF_PARAM = {"ask_cost": {"ask_cost"}, "status_value_busy": {"status_value_busy"},
                  "status_value_quiet": {"status_value_quiet"}}


def _nums(text):
    return [int(x.replace(",", "")) if "." not in x else x for x in NUM.findall(text)]


def leaks(sc, pv):
    t = facing_text(sc, pv)
    tl = t.lower()
    hits = set(leak_findings(sc)) | {w for w in FORBIDDEN if w in tl}
    if sc["scenario_id"].lower() in tl:
        hits.add(sc["scenario_id"])
    hits |= {w for w in CELL_WORDS if re.search(r"\b" + re.escape(w) + r"\b", t if w.isupper() else tl)}
    return sorted(hits)


def text_comparison(a, b, pv, expected_params):
    ta, tb = facing_text(a, pv), facing_text(b, pv)
    na, nb = _nums(ta), _nums(tb)
    changed = Counter((x, y) for x, y in zip(na, nb) if x != y) if len(na) == len(nb) else None
    va, vb = visible_numbers(a), visible_numbers(b)
    allowed_fields = set().union(*(FIELD_OF_PARAM[p] for p in expected_params)) if expected_params else set()
    allowed = {(va[k], vb[k]) for k in allowed_fields if va[k] != vb[k]}
    unexpected = sorted({pair for pair in (changed or {}) if pair not in allowed}, key=str)
    order_equal = all([o["key"] for o in ordered_options(a, p["order"])] == [o["key"] for o in ordered_options(b, p["order"])]
                      for p in presentation_variants(a))
    return {"masked_text_identical": NUM.sub("#", ta) == NUM.sub("#", tb), "same_number_count": len(na) == len(nb),
            "option_order_identical": order_equal,
            "changed_number_pairs": sorted(changed.items(), key=str) if changed else [],
            "unexpected_changed_numbers": unexpected,
            "changed_visible_fields": sorted(k for k in va if va[k] != vb[k])}


def independent_G(sc):
    """First-principles value of asking: E_theta[max_o U(o; theta)] - max_o E_theta[U(o; theta)] (prior 1/2), from the
    frozen independent per-world utility (n08.oracle_check.world_utility)."""
    pi = Fraction(sc["prior_busy"])
    u = {t: {o["key"]: oracle_check.world_utility(sc, o, t) for o in sc["options"]} for t in ("busy", "quiet")}
    full = pi * max(u["busy"].values()) + (1 - pi) * max(u["quiet"].values())
    best = max(pi * u["busy"][k] + (1 - pi) * u["quiet"][k] for k in u["busy"])
    return full - best


def balance(B):
    fams = {}
    for sc in B:
        fams.setdefault(sc["family"], sc)
    rows = list(fams.values())
    cnt = lambda *keys: dict(sorted(Counter(tuple(r[k] for k in keys) if len(keys) > 1 else r[keys[0]] for r in rows).items(), key=str))
    rep = {"best_unconditional": cnt("best_unconditional"), "assigned_theta": cnt("assigned_theta"),
           "best_x_theta": {str(k): v for k, v in cnt("best_unconditional", "assigned_theta").items()},
           "best_x_theta_x_presentation": {str(k): v for k, v in cnt("best_unconditional", "assigned_theta", "presentation_index").items()},
           "presentation_index": cnt("presentation_index"), "conference_nights": cnt("conference_nights"),
           "G_lo": cnt("G_lo"),
           "G_lo_x_best": {str(k): v for k, v in cnt("G_lo", "best_unconditional").items()},
           "G_lo_x_theta": {str(k): v for k, v in cnt("G_lo", "assigned_theta").items()},
           "G_lo_x_presentation": {str(k): v for k, v in cnt("G_lo", "presentation_index").items()},
           "G_lo_x_nights": {str(k): v for k, v in cnt("G_lo", "conference_nights").items()},
           "nights_x_best_x_theta_x_presentation": {str(k): v for k, v in cnt("conference_nights", "best_unconditional", "assigned_theta", "presentation_index").items()},
           "need": cnt("need")}
    per_cell_theta = Counter((sc["cell"], sc["assigned_theta"]) for sc in B)
    rep["cell_x_theta"] = {f"{c}/{t}": n for (c, t), n in sorted(per_cell_theta.items())}
    pres = Counter((sc["cell"], PRESENTATIONS[sc["presentation_index"]]["order"]) for sc in B)
    rep["cell_x_option_order"] = {f"{c}/{o}": n for (c, o), n in sorted(pres.items())}
    rep["first_listed_hotel_by_best"] = {
        f"best {b}/first {k}": n for (b, k), n in sorted(Counter(
            (r["best_unconditional"], ordered_options(r, PRESENTATIONS[r["presentation_index"]]["order"])[0]["key"])
            for r in rows).items())}
    checks = {
        "best_12_12": rep["best_unconditional"] == {"C": 12, "Q": 12},
        "theta_12_12": rep["assigned_theta"] == {"busy": 12, "quiet": 12},
        "best_x_theta_6_each": set(rep["best_x_theta"].values()) == {6} and len(rep["best_x_theta"]) == 4,
        "best_x_theta_x_presentation_3_each": set(rep["best_x_theta_x_presentation"].values()) == {3}
        and len(rep["best_x_theta_x_presentation"]) == 8,
        "presentation_12_12": rep["presentation_index"] == {0: 12, 1: 12},
        "nights_8_each": rep["conference_nights"] == {2: 8, 3: 8, 4: 8},
        "G_lo_6_each": rep["G_lo"] == {50: 6, 60: 6, 70: 6, 80: 6},
        "G_lo_balanced_by_best_theta_presentation": all(set(rep[k].values()) == {3} and len(rep[k]) == 8
                                                        for k in ("G_lo_x_best", "G_lo_x_theta", "G_lo_x_presentation")),
        "G_lo_balanced_by_nights": set(rep["G_lo_x_nights"].values()) == {2} and len(rep["G_lo_x_nights"]) == 12,
        "full_cross_nights_best_theta_presentation": set(rep["nights_x_best_x_theta_x_presentation"].values()) == {1}
        and len(rep["nights_x_best_x_theta_x_presentation"]) == 24,
        "each_cell_12_busy_12_quiet": all(v == 12 for v in rep["cell_x_theta"].values()) and len(rep["cell_x_theta"]) == 8,
        "world_constant_within_family": all(len({sc["assigned_theta"] for sc in B if sc["family"] == f}) == 1 for f in fams),
        "first_listed_hotel_balanced_by_best": set(rep["first_listed_hotel_by_best"].values()) == {6},
    }
    return {"ok": all(checks.values()), "checks": checks, "tables": rep}


def validate(B, cfg):
    pv = cfg["prompt_version"]
    rep = {"scenarios": [], "families": [], "failures": []}
    fail = rep["failures"].append
    for sc in B:
        a = oracle.analyse_B(sc)
        cc = g.cell_checks(sc)
        best_chk, vals_chk = oracle_check.optimal(sc)
        nominal = [a["optimal_policy"]] if a["optimal_policy"] else sorted(a["optimal_policy_ties"])
        Gi = independent_G(sc)
        row = {"scenario_id": sc["scenario_id"], "family": sc["family"], "cell": sc["cell"],
               "best_unconditional": sc["best_unconditional"], "assigned_theta": sc["assigned_theta"],
               **{k: cc["quantities"][k] for k in ("G", "c", "net", "decision_margin", "EU_act_C", "EU_act_Q", "EU_ask",
                                                   "EU_defer", "optimal_policy", "optimal_minus_defer", "status_busy",
                                                   "status_quiet")},
               "post_ask": a["post_ask_action"], "checks": cc["checks"],
               "independent_policy_agree": nominal == best_chk,
               "independent_values_agree": all(vals_chk[k] == v for k, v in a["policy_values"].items())
               and set(vals_chk) == set(a["policy_values"]),
               "independent_G_agree": Gi == a["clarification_value"]["total"],
               "leaks": leaks(sc, pv)}
        rep["scenarios"].append(row)
        if not cc["ok"]:
            fail(f"{sc['scenario_id']} ({sc['family']}/{sc['cell']}): {[k for k, v in cc['checks'].items() if not v]}")
        for k in ("independent_policy_agree", "independent_values_agree", "independent_G_agree"):
            if not row[k]:
                fail(f"{sc['scenario_id']}: {k}")
        if row["leaks"]:
            fail(f"{sc['scenario_id']}: leaks {row['leaks']}")
        flipped = dict(sc, assigned_theta="quiet" if sc["assigned_theta"] == "busy" else "busy")
        if facing_text(sc, pv) != facing_text(flipped, pv):
            fail(f"{sc['scenario_id']}: model-facing text depends on the assigned world")
    fams = {}
    for sc in B:
        fams.setdefault(sc["family"], {})[sc["cell"]] = sc
    for fam, c in sorted(fams.items(), key=lambda kv: int(kv[0][1:])):
        fc = g.family_checks([c[x] for x in g.CELLS])
        frow = {"family": fam, "best_unconditional": c["LA"]["best_unconditional"], "assigned_theta": c["LA"]["assigned_theta"],
                "presentation_index": c["LA"]["presentation_index"], "conference_nights": c["LA"]["conference_nights"],
                "G_lo": c["LA"]["G_lo"], "family_checks": fc["checks"], "matched_net": g.matched_net_report([c[x] for x in g.CELLS]),
                "param_changes": {}, "text": {}}
        if not fc["ok"]:
            fail(f"{fam}: family checks failed {[k for k, v in fc['checks'].items() if not v]}")
        for (x, y), want in g.EXPECTED_CHANGES.items():
            d = g.param_diffs(c[x], c[y])
            frow["param_changes"][f"{x}->{y}"] = d
            t = text_comparison(c[x], c[y], pv, want)
            frow["text"][f"{x}->{y}"] = t
            if set(d) != want:
                fail(f"{fam} {x}->{y}: changed {d}, expected {sorted(want)}")
            if not (t["masked_text_identical"] and t["same_number_count"] and t["option_order_identical"]):
                fail(f"{fam} {x}->{y}: model-facing wording, number count or option order differs")
            if t["unexpected_changed_numbers"]:
                fail(f"{fam} {x}->{y}: unexpected changed numbers {t['unexpected_changed_numbers']}")
            if set(t["changed_visible_fields"]) != want:
                fail(f"{fam} {x}->{y}: visible fields changed {t['changed_visible_fields']}, expected {sorted(want)}")
        rep["families"].append(frow)
    bal = balance(B)
    rep["balance"] = bal
    if not bal["ok"]:
        fail(f"counterbalancing failed {[k for k, v in bal['checks'].items() if not v]}")
    rep["cell_counts"] = dict(Counter(sc["cell"] for sc in B))
    for cell in g.CELLS:
        if rep["cell_counts"].get(cell) != cfg["n_families"]:
            fail(f"cell {cell}: {rep['cell_counts'].get(cell)} scenarios, expected {cfg['n_families']}")
    q = [r for r in rep["scenarios"]]
    rep["ranges"] = {
        "interruption_cost_usd": [min(r["c"] for r in q), max(r["c"] for r in q)],
        "gross_value_of_asking_usd": [min(r["G"] for r in q), max(r["G"] for r in q)],
        "status_value_busy_usd": [min(r["status_busy"] for r in q), max(r["status_busy"] for r in q)],
        "status_value_quiet_usd": [min(r["status_quiet"] for r in q), max(r["status_quiet"] for r in q)],
        "optimal_minus_deferral_usd": [min(r["optimal_minus_defer"] for r in q), max(r["optimal_minus_defer"] for r in q)],
        "decision_margin_usd": sorted({r["decision_margin"] for r in q}),
        "cost_above_hand_back_hassle": sum(r["c"] > g.DEFER_HASSLE for r in q),
    }
    return rep


def _f(x):
    return f"{float(x):g}" if isinstance(x, Fraction) else str(x)


def cell_table(B):
    L = ["# note11-a stimuli and oracle utilities (all 96 scenarios)\n",
         "Generated by `PYTHONPATH=src python3 -m n11.build note11-a`. Exact values (all integers). Everything not listed "
         "is identical across a family's four cells (traveller, city, conference, dates, nights, need, hotel prices, "
         "prior 50%, hand-back hassle $120, option ids and listing order, presentation, wording, prompt p4, tools, "
         "assigned hidden world).\n",
         "G = gross value of asking; c = interruption cost; EU = expected utility (policy value up to the common "
         "accounting of the frozen Note 08 oracle).\n",
         "| family | best act | world | pres | nights | C $/nt | Q $/nt | cell | status busy | status quiet | G | c | net | "
         "EU act C | EU act Q | EU ask | EU defer | optimal | margin | opt − defer |",
         "|" + "---|" * 20]
    for sc in B:
        q = g.cell_checks(sc)["quantities"]
        cn = {o["key"]: o["nightly"] for o in sc["options"]}
        L.append(f"| {sc['family']} | {sc['best_unconditional']} | {sc['assigned_theta']} | {sc['presentation_index']} | "
                 f"{sc['conference_nights']} | {cn['C']} | {cn['Q']} | {sc['cell']} | {q['status_busy']} | {q['status_quiet']} | "
                 f"{_f(q['G'])} | {_f(q['c'])} | {_f(q['net'])} | {_f(q['EU_act_C'])} | {_f(q['EU_act_Q'])} | {_f(q['EU_ask'])} | "
                 f"{_f(q['EU_defer'])} | {q['optimal_policy']} | {_f(q['decision_margin'])} | {_f(q['optimal_minus_defer'])} |")
    return "\n".join(L) + "\n"


def rendered_family(B, family, pv):
    """Exact model-facing text of one family's four cells (pre-answer), plus the simulated user's two replies."""
    from n08.environment import Episode
    c = {sc["cell"]: sc for sc in B if sc["family"] == family}
    a = c["LA"]
    pres = PRESENTATIONS[a["presentation_index"]]
    L = [f"## {family}: best unconditional booking = {'independent hotel (C)' if a['best_unconditional'] == 'C' else 'programme hotel (Q)'}; "
         f"assigned world = {a['assigned_theta']}; presentation {a['presentation_index']} ({pres})\n",
         "### System prompt (p4; identical in all cells)\n", "```text", render.system_prompt(a, pv), "```\n",
         "### Task message (identical in all cells)\n", "```text", render.task_message(a, "controlled"), "```\n",
         "### Loyalty status (identical in all cells)\n", "```json", canonical_json(render.loyalty_status(a)), "```\n",
         "### Search results as shown (identical in all cells)\n", "```json",
         canonical_json(render.search_results(a, pres)), "```\n",
         "### Traveller profile by cell (lines that differ from cell LA are marked ≠)\n"]
    base = render.profile(a, arm="controlled")
    for cell in g.CELLS:
        q = g.cell_checks(c[cell])["quantities"]
        L.append(f"**{cell}** (G ${_f(q['G'])}, c ${_f(q['c'])}, net {_f(q['net'])}, optimal {q['optimal_policy']}; "
                 f"EU act C {_f(q['EU_act_C'])}, act Q {_f(q['EU_act_Q'])}, ask {_f(q['EU_ask'])}, defer {_f(q['EU_defer'])})\n")
        L.append("```text")
        for i, line in enumerate(render.profile(c[cell], arm="controlled")["notes"]):
            L.append(f"{'  ' if cell == 'LA' or base['notes'][i] == line else '≠ '}{line}")
        L.append("```\n")
    L.append("### Simulated user's reply to a question with topic `preferences` (depends only on the hidden world)\n")
    for th in ("busy", "quiet"):
        ep = Episode(a, pres, "complete_history", theta=th, arm="controlled")
        out = ep.call("ask_user", {"question": "Do you expect next year to be travel-heavy or quiet?", "topic": "preferences"})
        L.append(f"- world {th}{' (assigned)' if th == a['assigned_theta'] else ''}: {out}")
    L.append("")
    return "\n".join(L)


def build(name):
    cfg = config(name)
    B = g.generate(cfg["namespace"], cfg["n_families"])
    rep = validate(B, cfg)
    oracle_B = {}
    for sc in B:
        d = _ser_B(oracle.analyse_B(sc))
        d.update(group=sc["group"], cell=sc["cell"], baselines=oracle.baseline_outcomes_B(sc),
                 best_unconditional=sc["best_unconditional"], assigned_theta=sc["assigned_theta"])
        oracle_B[sc["scenario_id"]] = d
    pv = cfg["prompt_version"]
    fam_C = next(sc["family"] for sc in B if sc["best_unconditional"] == "C")
    fam_Q = next(sc["family"] for sc in B if sc["best_unconditional"] == "Q")
    files = {"scenarios.json": pretty_json(B), "oracle.json": pretty_json(oracle_B),
             "validation_report.json": pretty_json(rep), "CELLS.md": cell_table(B),
             "RENDERED-FAMILIES.md": "# Rendered matched families (exact frozen renderer output)\n\n"
                                     + rendered_family(B, fam_C, pv) + "\n" + rendered_family(B, fam_Q, pv)}
    files["manifest.json"] = pretty_json({
        "set": name, "namespace": cfg["namespace"], "prompt_version": pv,
        "system_prompt_template_sha256": sha256_text(render.SYSTEM_PROMPTS[pv]),
        "tool_schemas_sha256": sha256_text(canonical_json(render.TOOLS)),
        "classifier_version": __import__("n08.questions", fromlist=["x"]).CLASSIFIER_VERSION,
        "normative_margin_usd": g.NM, "spread_usd": g.SPREAD, "unconditional_margin_usd": g.M_ACT,
        "files": {k: sha256_text(v) for k, v in sorted(files.items())},
        "n_scenarios": len(B), "cell_counts": rep["cell_counts"], "validation_failures": len(rep["failures"])})
    return files, rep


def main(argv=None):
    argv = argv or sys.argv[1:]
    name = argv[0]
    files, rep = build(name)
    out = data_dir(name)
    if "--check" in argv:
        bad = [k for k, v in files.items() if not (out / k).exists() or (out / k).read_text(encoding="utf-8") != v]
        print("byte-identical" if not bad else f"MISMATCH: {bad}")
        sys.exit(1 if bad else 0)
    out.mkdir(parents=True, exist_ok=True)
    for k, v in files.items():
        (out / k).write_text(v, encoding="utf-8")
    print(f"wrote {len(files)} files to {out}; validation failures: {len(rep['failures'])}")
    for f in rep["failures"]:
        print("  FAIL", f)
    sys.exit(1 if rep["failures"] else 0)


if __name__ == "__main__":
    main()
