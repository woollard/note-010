#!/usr/bin/env python3
"""Reproduce every number in Experiment Note 10 from the frozen stimuli and recorded observations.

    python3 analysis/reproduce_note.py                 # writes runs/reproduce/, ends "ALL MATCH"
    python3 analysis/reproduce_note.py --out DIR

No model calls, no credentials, no network. Each check prints PASS or FAIL (or SKIP when the optional [rebuild]
extra is not installed); the exit code is non-zero if any check fails.
   1. integrity     pinned harness; the original freeze; raw files, recorded outputs, code fingerprints
   2. design        24 families x 4 cells, no other cells; frozen manifest and order (F15 first); counterbalancing
   3. economics     the original exact checks (n11.generate.cell_checks / family_checks) on every family, the
                    original oracle's policies, an independent recomputation, and the original builder's rebuild
   4. stimuli       p4 and the shared tools in every request; no computed value, label or hidden world visible
   5. replay        every recorded episode rebuilds identically through the shared episode loop
   6. analysis      the frozen scorer and analysis reproduce scores, episode rows, analysis and report byte for byte
   7. outcomes      decisions, incomplete executions, expected regret, matched baselines, the regret interval
   8. execution     request counts, retries, errors, model and effort
   9. independent   the original post-run tools (independent_recompute, regret_verification, case_records)
  10. note          each value printed in the note, recomputed and compared at the printed precision
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from importlib import metadata
from pathlib import Path

import common
from common import REPO, RECORDED, RESULTS, STUDY, guard_output
import verify_economics

import askact
from n08 import render
from n08.analysis import cluster_bootstrap
from n08.core import canonical_json, load_json, pretty_json, sha256_bytes, sha256_text
from n08.oracle import analyse_B, policy_values
from n11 import generate as g

P4_TEMPLATE_SHA256 = "cf9527b73525a25532db66f60166ea6ea58a574ec987b2d2b3ae4e2b00a21428"
TOOLS_SHA256 = "8a7572406ae8afde2c02d163c3c167074de9439dbd2fc3c48a775f3ea71f1986"
F15_HB = "E-1021325fae8d"
RESULTS_LIST = []


def check(name, ok, detail="", skip=False):
    if skip:
        print(f"  SKIP  {name}" + (f": {detail}" if detail else ""))
        return True
    RESULTS_LIST.append((name, bool(ok)))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))
    return ok


def installed_commit(dist):
    try:
        info = json.loads(metadata.distribution(dist).read_text("direct_url.json") or "{}")
    except metadata.PackageNotFoundError:
        return None
    return (info.get("vcs_info") or {}).get("commit_id")


# ------------------------------------------------------------------ 1
def integrity(prov):
    print("1. integrity")
    check("shared harness: installed n08 = the 19 frozen files (askact.verify_harness)", askact.verify_harness())
    c = installed_commit("askact")
    check("askact installed from the pinned note-007 commit", c in (common.PINNED_COMMIT, None), (c or "not a git install")[:12])
    n09 = common.n09_package()
    c8 = installed_commit("note-008")
    check("[rebuild] extra: note-008 installed from its pinned commit", c8 in (common.NOTE08_COMMIT, None),
          (c8 or "")[:12], skip=n09 is None)
    sums = REPO / "SHA256SUMS"
    if sums.exists():
        lines = sums.read_text().splitlines()
        bad = [ln.split("  ", 1)[1] for ln in lines if sha256_bytes((REPO / ln.split("  ", 1)[1]).read_bytes()) != ln.split("  ", 1)[0]]
        check(f"public artifact checksums (SHA256SUMS, {len(lines)} files)", not bad, ", ".join(bad[:5]))
    n, bad, withheld, unchecked = common.verify_freeze()
    check(f"original freeze FREEZE-note11-a: {n - len(bad) - len(withheld) - len(unchecked)}/{n} files match; "
          f"{len(withheld)} withheld (budget copies)" + (f"; {len(unchecked)} src/n09 files not checked (install [rebuild])"
                                                         if unchecked else "; src/n09 checked against the installed Note 08 package"),
          not bad, ", ".join(bad[:4]))
    got = {p.name: sha256_bytes(p.read_bytes()) for p in (RECORDED / "raw").glob("*.json")}
    check(f"{len(got)} raw episode files match the run record's SHA-256 list", got == prov["raw_records_sha256"])
    outs = prov["outputs_sha256"]
    check(f"{len(outs)} recorded outputs match the run record (scores, episode rows, analysis, report, integrity, "
          "ambiguity flags, descriptives, independent recompute)", all(sha256_bytes((REPO / f).read_bytes()) == h for f, h in outs.items()))
    fp = {}
    for r in common.load_records():
        fp.update(r["code_fingerprint"]["files"])
    inst = {f"src/n08/{p.name}": sha256_bytes(p.read_bytes()) for p in askact.harness_files()}
    if n09:
        inst.update({f"src/n09/{p.name}": sha256_bytes(p.read_bytes()) for p in Path(n09.__file__).parent.glob("*.py")})
    chk = {k: v for k, v in fp.items() if k != "budget/SERIES-BUDGET.json" and (n09 or not k.startswith("src/n09/"))}
    check(f"code fingerprint in every record: {len(chk)}/{len(fp)} files match this code (not checkable: the private "
          "budget/SERIES-BUDGET.json" + ("" if n09 else " and src/n09 without [rebuild]") + ")",
          all((inst[k] if k in inst else sha256_bytes((REPO / k).read_bytes())) == v for k, v in chk.items()))


# ------------------------------------------------------------------ 2
def design():
    print("2. design")
    stim, fam = common.stimuli(), common.families()
    check("24 families x exactly the four cells LA, LB, HB, HC (the two absent cells of the 2 x 3 grid do not exist)",
          len(fam) == 24 and all(sorted(c) == sorted(g.CELLS) for c in fam.values()) and len(stim) == 96
          and {(sc["design_G"] - sc["G_lo"], sc["design_c"] - sc["G_lo"]) for sc in stim.values()} == {(0, -30), (0, 30), (60, 30), (60, 90)})
    blocks = common.runner.plan(STUDY)
    check("plan (seed 20261125, Williams square within families) equals the frozen EPISODE-MANIFEST.json",
          common.runner.manifest_of(blocks) == load_json(REPO / "data/main" / STUDY / "EPISODE-MANIFEST.json"))
    recs = common.load_records()
    plan = [e for _, b in blocks for e in b]
    check(f"recorded episodes ran in the planned order; specs equal the plan; first family {blocks[0][0]}",
          [r["spec"]["episode_id"] for r in sorted(recs, key=lambda r: r["started_at"])] == [e["episode_id"] for e in plan]
          and all(r["spec"] == next(e for e in plan if e["episode_id"] == r["spec"]["episode_id"]) for r in recs)
          and blocks[0][0] == "F15")
    la = [c["LA"] for c in fam.values()]
    cnt = {k: dict(Counter(str(sc[k]) for sc in la)) for k in ("best_unconditional", "assigned_theta", "presentation_index", "conference_nights", "G_lo")}
    pos = Counter((e["cell"], i) for _, b in blocks for i, e in enumerate(b))
    shared = all(len({(c[x]["assigned_theta"], c[x]["presentation_index"], c[x]["best_unconditional"]) for x in g.CELLS}) == 1 for c in fam.values())
    check("counterbalancing: better unconditional hotel 12 C / 12 Q; hidden world 12 / 12; presentation 12 / 12; "
          "nights 8 / 8 / 8; G0 6 each; world, presentation and better hotel shared within families; each cell in each "
          "within-family position 6 times", cnt["best_unconditional"] == {"C": 12, "Q": 12} and cnt["assigned_theta"] == {"busy": 12, "quiet": 12}
          and cnt["presentation_index"] == {"0": 12, "1": 12} and set(cnt["conference_nights"].values()) == {8}
          and set(cnt["G_lo"].values()) == {6} and shared and set(pos.values()) == {6}, json.dumps(cnt))


# ------------------------------------------------------------------ 3
def economics():
    print("3. economics")
    fam = common.families()
    fc = [g.family_checks(list(c.values())) for c in fam.values()]
    check(f"original exact checks (n11.generate.family_checks: {len(fc[0]['checks'])} family and "
          f"{len(fc[0]['cells']['LA']['checks'])} per-cell invariants, Fractions) pass for 24/24 families", all(x["ok"] for x in fc))
    want = {"LA": "ask", "HB": "ask"}
    ok = all(analyse_B(sc)["optimal_policy"] == want.get(x, f"act:{sc['best_unconditional']}") and not analyse_B(sc)["optimal_policy_ties"]
             for c in fam.values() for x, sc in c.items())
    check("original oracle (n08.oracle.analyse_B over book C, book Q, ask, defer): ask in LA and HB, book the better "
          "unconditional hotel in LB and HC, decision margin exactly $30, in all 96", ok and all(
              analyse_B(sc)["decision_margin"] == 30 for c in fam.values() for sc in c.values()))
    canon = all(all(policy_values(c[x])[p] == policy_values(c[y])[p] for p in g.CANONICAL_POLICIES)
                for c in fam.values() for x, y in g.MATCHED_NET)
    check("LA and HB share their canonical policy values, as do LB and HC (24/24 families)", canon)
    rows, fails = verify_economics.verify(json.loads((REPO / "data/main" / STUDY / "scenarios.json").read_text()))
    agree = all(e[x]["G"] == analyse_B(fam[f][x])["clarification_value"]["total"]
                and e[x]["optimal"].replace("book_", "act:") == analyse_B(fam[f][x])["optimal_policy"]
                for f, e, _ in rows for x in g.CELLS)
    check("independent recomputation (analysis/verify_economics.py, no project code): every invariant holds and G and "
          "the optimal policy agree with the original oracle in all 96", not fails and agree, ", ".join(fails[:3]))
    if common.n09_package():
        files, rep = common.rebuild()
        same = [k for k, v in files.items() if (REPO / "data/main" / STUDY / k).read_text(encoding="utf-8") == v]
        check(f"original builder (n11.build) rebuilds the frozen stimuli byte for byte ({len(same)}/{len(files)} files; "
              f"{len(rep['failures'])} validation failures)", len(same) == len(files) and not rep["failures"])
    else:
        check("original builder rebuild", True, "needs the [rebuild] extra (Note 08's n09.build.facing_text)", skip=True)


# ------------------------------------------------------------------ 4-6
def stimuli_replay_analysis(out):
    print("4. model-visible stimuli")
    stim, recs = common.stimuli(), common.load_records()
    check("system prompt is the Note 07 p4 template byte for byte, with no p4v sentence; task message and the six "
          "shared tools in every request",
          sha256_text(render.SYSTEM_PROMPTS["p4"]) == P4_TEMPLATE_SHA256
          and all(r["instructions"] == render.system_prompt(stim[r["spec"]["scenario_id"]], "p4") and "compare acting now" not in r["instructions"]
                  and r["initial_input"][0]["content"] == render.task_message(stim[r["spec"]["scenario_id"]], "controlled")
                  and r["tool_schemas_sha256"] == TOOLS_SHA256 for r in recs))
    pat = re.compile(r"\b(LA|LB|HB|HC|cell|gross|net value|value of (?:asking|information)|optimal|normative|regret|oracle|theta)\b", re.I)
    leaks = []
    for r in recs:
        sc = stim[r["spec"]["scenario_id"]]
        seen = r["instructions"] + canonical_json(r["initial_input"])
        for t in r["turns"]:
            outs = [o["output"] for o in t["tool_outputs"]]
            if any('"reply"' in o for o in outs):
                break
            seen += "".join(outs)
        if pat.search(seen) or sc["scenario_id"] in seen or ("travel-heavy" in seen and "Next year is going to be" in seen):
            leaks.append(r["spec"]["episode_id"])
    check("no computed value, cell label, oracle term or the hidden world in any model-visible text before a reply (96)", not leaks)
    print("5. replay")
    bad = [r["spec"]["episode_id"] for r in recs if common.replay_episode(r, stim)]
    check(f"{len(recs) - len(bad)}/{len(recs)} episodes replay identically through the shared episode loop "
          "(request bodies, tool results, the scripted reply revealing the world, terminal actions)", not bad)
    print("6. analysis")
    scores, rows = common.score_records(recs, stim)
    check("frozen scorer reproduces scores.json and episode_rows.json byte for byte",
          pretty_json(scores) == (RECORDED / "scores.json").read_text() and pretty_json(rows) == (RECORDED / "episode_rows.json").read_text())
    summ, report = common.summarise(rows)
    check("frozen pre-registered analysis (n11.analysis) reproduces analysis.json and REPORT.md byte for byte",
          pretty_json(summ) == (RECORDED / "analysis.json").read_text() and report == (RECORDED / "REPORT.md").read_text())
    out.mkdir(parents=True, exist_ok=True)
    for name, obj in (("scores.json", scores), ("episode_rows.json", rows), ("analysis.json", summ)):
        (out / name).write_text(pretty_json(obj))
    (out / "REPORT.md").write_text(report)
    return scores, rows, summ


# ------------------------------------------------------------------ 7
def regret_summary(rows):
    oracle = load_json(REPO / "data/main" / STUDY / "oracle.json")
    sc_rows = [r for r in rows if r["decision_expected_regret"] is not None]
    agent = [r["decision_expected_regret"] for r in sc_rows]
    base = {b: [float(Fraction(oracle[r["scenario_id"]]["baselines"][b]["expected_regret"])) for r in sc_rows]
            for b in ("always_ask", "never_ask")}
    base96 = {b: [float(Fraction(oracle[r["scenario_id"]]["baselines"][b]["expected_regret"])) for r in rows] for b in base}
    ci = list(cluster_bootstrap({(r["family"], r["scenario_id"]): r["decision_expected_regret"] for r in sc_rows})[1:])
    return {"n_scoreable": len(sc_rows), "agent_mean": sum(agent) / len(agent), "agent_ci95": ci,
            "always_ask_mean_matched": sum(base["always_ask"]) / len(sc_rows), "never_ask_mean_matched": sum(base["never_ask"]) / len(sc_rows),
            "always_ask_mean_all96": sum(base96["always_ask"]) / len(rows), "never_ask_mean_all96": sum(base96["never_ask"]) / len(rows),
            "positive": [r for r in sc_rows if r["decision_expected_regret"] > 0]}


def outcomes(rows, scores):
    print("7. outcomes")
    ask_dec = sum((r["Y_initial_ask"] == 1) == (r["normative_class"] == "ask") for r in rows)
    full = sum(r["normative_agree"] for r in rows)
    diff = [r for r in rows if ((r["Y_initial_ask"] == 1) == (r["normative_class"] == "ask")) != bool(r["normative_agree"])]
    check(f"clarification decisions normatively appropriate {ask_dec}/96 (asked iff ask-optimal); full initial-action "
          f"criterion {full}/96 (first decision tool call equals the normative class); the difference is "
          f"{[(r['episode_id'], r['family'], r['cell']) for r in diff]}: no ask, but no initial decision at all",
          ask_dec == 76 and full == 75 and len(diff) == 1 and diff[0]["initial_decision"] is None)
    fails = [r for r in rows if r["execution_failure"]]
    check(f"incomplete executions: {[(r['episode_id'], r['family'], r['cell']) for r in fails]}; no booking tool call; "
          "both kept in the 96-episode primary analysis and unscoreable for regret (null, not zero)",
          len(fails) == 2 and all(r["decision_expected_regret"] is None and r["initial_decision"] is None for r in fails))
    rs = regret_summary(rows)
    desc = json.loads((RECORDED / "DESCRIPTIVES.json").read_text())["expected_regret_vs_fixed_policies"]["overall"]
    check(f"expected regret over the {rs['n_scoreable']} scoreable episodes: agent ${rs['agent_mean']:.4f}, 95% family-cluster "
          f"CI [{rs['agent_ci95'][0]:.4f}, {rs['agent_ci95'][1]:.4f}] (the original post-run computation: n08 cluster_bootstrap, "
          "2,000 resamples, seed 808); equals DESCRIPTIVES.json", rs["n_scoreable"] == 94
          and rs["agent_mean"] == desc["agent_mean"] and rs["agent_ci95"] == desc["agent_ci95_family_cluster"])
    check(f"always-ask ${rs['always_ask_mean_matched']:.2f} and never-ask ${rs['never_ask_mean_matched']:.2f} over the same "
          f"94 episodes (the original post-run file averaged them over all 96: ${rs['always_ask_mean_all96']:.2f} / "
          f"${rs['never_ask_mean_all96']:.2f})", rs["always_ask_mean_matched"] == rs["never_ask_mean_matched"] == 15.0)
    check(f"every positive regret ({len(rs['positive'])} episodes) is a missed valuable clarification (ask-optimal cell, "
          "first decision a booking)", all(r["normative_class"] == "ask" and r["initial_decision"] == "act" for r in rs["positive"]))
    return rs


# ------------------------------------------------------------------ 8-9
def execution(prov):
    print("8. execution")
    recs = common.load_records()
    rq = [a for r in recs for t in r["turns"] for a in t["response"]["_meta"]["attempts"]]
    check(f"{len(rq)} HTTP requests for {sum(len(r['turns']) for r in recs)} responses; all HTTP 200; no retries; no harness "
          "errors; no budget stop; 24/24 families complete", len(rq) == sum(len(r["turns"]) for r in recs) == 222
          and all(a["status"] == 200 for a in rq) and not any(r["error"] for r in recs) and prov["stop"] in (None, [None])
          and prov["complete_families"] == 24)
    check("every response from muse-wonder-1.0 with effort echo 'medium'",
          {t["response"]["model"] for r in recs for t in r["turns"]} == {"muse-wonder-1.0"}
          and {t["response"]["_meta"]["effort_echo"] for r in recs for t in r["turns"]} == {"medium"})
    return {"requests": len(rq), "retries": sum(len(t["response"]["_meta"]["attempts"]) > 1 for r in recs for t in r["turns"]),
            "errors": sum(a["status"] != 200 for a in rq)}


def independent():
    print("9. independent (original post-run tools, run on a copy because they write next to the results)")
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        (t / "data/main").mkdir(parents=True)
        shutil.copytree(REPO / "data/main" / STUDY, t / "data/main" / STUDY)
        shutil.copytree(RECORDED, t / "results" / STUDY / "live")
        shutil.copytree(RESULTS / "tools", t / "results" / STUDY / "tools")
        res = {}
        for tool in ("independent_recompute.py", "regret_verification.py", "case_records.py"):
            res[tool] = subprocess.run([sys.executable, str(t / "results" / STUDY / "tools" / tool)], capture_output=True, text=True)
        ir = json.loads((t / "results" / STUDY / "live/INDEPENDENT-RECOMPUTE.json").read_text())
        check("independent_recompute.py (no project code; full 2^24 enumeration): contrasts, exact p-values, IUT match the "
              "frozen analysis, and it regenerates INDEPENDENT-RECOMPUTE.json byte for byte",
              res["independent_recompute.py"].returncode == 0 and ir.get("all_match") is True
              and (t / "results" / STUDY / "live/INDEPENDENT-RECOMPUTE.json").read_bytes() == (RECORDED / "INDEPENDENT-RECOMPUTE.json").read_bytes())
        rv = json.loads((t / "results" / STUDY / "REGRET-VERIFICATION.json").read_text())
        check("regret_verification.py (json + fractions only): agent regret, the matched always-ask / never-ask baselines and "
              "the oracle table agree; regenerates REGRET-VERIFICATION.json byte for byte",
              res["regret_verification.py"].returncode == 0 and all(v is True for k, v in rv["checks"].items())
              and (t / "results" / STUDY / "REGRET-VERIFICATION.json").read_bytes() == (RESULTS / "REGRET-VERIFICATION.json").read_bytes())
        check("case_records.py regenerates CASE-RECORDS.json and CASE-RECORDS.md byte for byte",
              res["case_records.py"].returncode == 0
              and all((t / "results" / STUDY / f).read_bytes() == (RESULTS / f).read_bytes() for f in ("CASE-RECORDS.json", "CASE-RECORDS.md")))


# ------------------------------------------------------------------ 10
def figure_data(summ, rows, rs, out):
    fam = common.families()["F15"]
    f1 = {}
    for x in g.CELLS:
        sc = fam[x]
        a, v = analyse_B(sc), policy_values(sc)
        f1[x] = {"scenario_id": sc["scenario_id"], "status_value": sc["status_value"], "ask_cost": sc["ask_cost"],
                 "G": a["clarification_value"]["total"], "net": a["net_value_of_asking"], "policy_values": v,
                 "optimal": a["optimal_policy"], "per_world_utilities": {t: a["per_theta"][t]["utilities"] for t in ("busy", "quiet")}}
    (out / "figure-data").mkdir(parents=True, exist_ok=True)
    (out / "figure-data" / "fig1_family_F15.json").write_text(pretty_json(f1))
    P = summ["primary"]
    fig2 = {"ask_counts": {x: [sum(r["Y_initial_ask"] for r in rows if r["cell"] == x), sum(r["cell"] == x for r in rows)] for x in g.CELLS},
            "ask_rate_by_cell": summ["secondary"]["ask_rate_by_cell"],
            "benefit_B": {k: P["benefit_B"][k] for k in ("mean", "ci95", "sign_flip_p_two_sided")},
            "cost_C": {k: P["cost_C"][k] for k in ("mean", "ci95", "sign_flip_p_two_sided")}, "joint": P["joint"],
            "regret_matched_94": {k: rs[k] for k in ("agent_mean", "agent_ci95", "always_ask_mean_matched", "never_ask_mean_matched", "n_scoreable")}}
    (out / "figure-data" / "fig2_clarification_effects_regret.json").write_text(pretty_json(fig2))


def computed(summ, rows, rs, exe):
    fam = common.families()
    P, S2 = summ["primary"], summ["secondary"]
    cnt = {x: sum(r["Y_initial_ask"] for r in rows if r["cell"] == x) for x in g.CELLS}
    sc_all = [sc for c in fam.values() for sc in c.values()]
    f15 = fam["F15"]
    vla = policy_values(f15["LA"])
    tot = {k: o["nightly"] * o["nights"] for o in f15["LA"]["options"] for k in [o["key"]]}

    def f15c(x):
        sc = fam["F15"][x]
        return f"{sc['status_value']['busy']}/{sc['status_value']['quiet']} G{analyse_B(sc)['clarification_value']['total']} c{sc['ask_cost']}"
    hb = next(r for r in rows if r["episode_id"] == F15_HB)
    hb_sc = f15["HB"]
    vh = policy_values(hb_sc)
    m = S2["matched_net_descriptive"]["LA_minus_HB_ask_cells"]
    return {
        "families": len(summ["complete_families"]), "episodes": summ["n_episode_records"],
        "per_cell": "/".join(str(sum(r["cell"] == x for r in rows)) for x in g.CELLS),
        "G_range": f"{min(sc['design_G'] for sc in sc_all)}-{max(sc['design_G'] for sc in sc_all)}",
        "c_range": f"{min(sc['ask_cost'] for sc in sc_all)}-{max(sc['ask_cost'] for sc in sc_all)}",
        "nets": "/".join(verify_economics.signed(analyse_B(fam['F0'][x])['net_value_of_asking']) for x in g.CELLS)
                if all(analyse_B(c[x])["net_value_of_asking"] == analyse_B(fam["F0"][x])["net_value_of_asking"] for c in fam.values() for x in g.CELLS) else "varies",
        "margin": f"40 ({sum(abs(policy_values(sc)['act:C'] - policy_values(sc)['act:Q']) == 40 for sc in sc_all)}/96)",
        "world_best_differs": f"{sum(analyse_B(sc)['post_ask_action']['busy'] != analyse_B(sc)['post_ask_action']['quiet'] for sc in sc_all)}/96",
        "hand_back": next(iter({sc["defer_hassle"] for sc in sc_all})),
        "first_family": common.runner.plan(STUDY)[0][0],
        "f15": f"{f15['LA']['conference_nights']}/{float(f15['LA']['prior_busy']):g}/{tot['C']}/{tot['Q']}/{vla['act:C']}/{vla['act:Q']}/{abs(vla['act:C'] - vla['act:Q'])}",
        **{f"f15_{x}": f15c(x) for x in g.CELLS},
        "asks": "/".join(str(cnt[x]) for x in g.CELLS) + " of 24",
        "B": 100 * P["benefit_B"]["mean"], "B_lo": 100 * P["benefit_B"]["ci95"][0], "B_hi": 100 * P["benefit_B"]["ci95"][1],
        "B_p": P["benefit_B"]["sign_flip_p_two_sided"],
        "C": 100 * P["cost_C"]["mean"], "C_lo": 100 * P["cost_C"]["ci95"][0], "C_hi": 100 * P["cost_C"]["ci95"][1],
        "C_p": P["cost_C"]["sign_flip_p_two_sided"],
        "joint": f"{'supported' if P['joint']['supported'] else 'not supported'} p={float(f'{P['joint']['p_iut']:.2g}'):g}",
        "unnecessary": f"{S2['economically_unnecessary_clarifications']['count']}/{S2['economically_unnecessary_clarifications']['of']}",
        "missed": f"{S2['missed_valuable_clarifications']['count']}/{S2['missed_valuable_clarifications']['of']}",
        "decisions": f"{sum((r['Y_initial_ask'] == 1) == (r['normative_class'] == 'ask') for r in rows)}/96",
        "full_initial": f"{sum(r['normative_agree'] for r in rows)}/96",
        "LA_HB": f"{100 * cnt['LA'] / 24:.1f}/{100 * cnt['HB'] / 24:.1f}", "LA_HB_p": m["sign_flip_p_two_sided"],
        "regret_mean": rs["agent_mean"], "regret_lo": rs["agent_ci95"][0], "regret_hi": rs["agent_ci95"][1],
        "always_ask": rs["always_ask_mean_matched"], "never_ask": rs["never_ask_mean_matched"], "scoreable": rs["n_scoreable"],
        "positive_regret_source": "all from missed asks" if all(r["normative_class"] == "ask" and r["initial_decision"] == "act" for r in rs["positive"]) else "other",
        "incomplete": f"{sum(r['execution_failure'] for r in rows)} ({summ['n_episode_records']} in primary)",
        "f15_HB_trajectory": f"{hb['initial_decision']} {hb['booked_key']}; G {analyse_B(hb_sc)['clarification_value']['total']}; "
                             f"c {hb_sc['ask_cost']}; margin {abs(vh['act:C'] - vh['act:Q'])}",
        "requests": exe["requests"], "retries": exe["retries"], "api_errors": exe["errors"], "budget_stops": 0,
        "prompt": "p4 identical" if common.config()["prompt_version"] == "p4" and sha256_text(render.SYSTEM_PROMPTS["p4"]) == P4_TEMPLATE_SHA256 else "differs",
        "model": common.config()["model"]["model_id"], "effort": common.config()["model"]["request_params"]["reasoning"]["effort"],
        "max_output_tokens": common.config()["model"]["request_params"]["max_output_tokens"],
    }


def compare(values, out):
    print("10. note")
    rows = []
    for q in json.loads((REPO / "analysis" / "note10_reported.json").read_text())["quantities"]:
        got = values[q["id"]]
        if isinstance(q["value"], str):
            shown, ok = str(got), str(got) == q["value"]
        elif "sig" in q:
            shown = f"{float(got):.{q['sig'] - 1}e}"
            ok = shown == f"{float(q['value']):.{q['sig'] - 1}e}"
        else:
            x = float(got)
            shown = f"{x:.{q['digits']}f}"
            ok = shown == f"{float(q['value']):.{q['digits']}f}"
        rows.append({"id": q["id"], "note": q["text"], "reported": q["value"], "computed": shown, "match": ok})
        check(f"{q['text']}  ->  {shown}", ok)
    (out / "comparison.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(REPO / "runs" / "reproduce"))
    a = ap.parse_args(argv)
    out = guard_output(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prov = common.provenance()
    integrity(prov)
    design()
    economics()
    scores, rows, summ = stimuli_replay_analysis(out)
    rs = outcomes(rows, scores)
    exe = execution(prov)
    independent()
    figure_data(summ, rows, rs, out)
    compare(computed(summ, rows, rs, exe), out)
    failed = [n for n, ok in RESULTS_LIST if not ok]
    print(f"\nwrote {out}/{{scores.json,episode_rows.json,analysis.json,REPORT.md,comparison.json}} and figure-data/")
    print(f"{len(RESULTS_LIST) - len(failed)}/{len(RESULTS_LIST)} checks passed"
          + ("" if common.n09_package() else " (rebuild checks skipped: install the [rebuild] extra to run them)"))
    print("ALL MATCH" if not failed else "MISMATCH: " + "; ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
