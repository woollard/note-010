#!/usr/bin/env python3
"""Inspect recorded note11-a episodes alongside the normative economics (no model calls).

    python3 analysis/inspect_episode.py --list
    python3 analysis/inspect_episode.py --f15-hb        # the illustrative trajectory discussed in the note
    python3 analysis/inspect_episode.py --failures      # the two incomplete executions (F3/LB, F7/HB)
    python3 analysis/inspect_episode.py --family F15 --cell LA
    python3 analysis/inspect_episode.py E-294257b67fe6

Prints the cell and hidden world, the stated economics and the oracle's quantities (G, c, net, policy values, the
optimal policy), the system prompt and task the model saw, every recorded model turn and tool call with the recomputed
tool result, the scripted reply, whether a replay through the shared environment is identical, and the frozen score and
episode row (initial ask, normative class, expected regret or unscoreable). The agent's text and tool calls are the
recorded ones; replay is not model inference.
"""
import argparse
import json

import common

from n08.oracle import analyse_B, policy_values

F15_HB = "E-1021325fae8d"
FAILURES = ("E-294257b67fe6", "E-530d575ccedc")


def usd(x):
    return f"${float(x):+,.0f}"


def show(rec, stim, score, row):
    s, sc = rec["spec"], stim[rec["spec"]["scenario_id"]]
    a, v = analyse_B(sc), policy_values(sc)
    print(f"# episode {s['episode_id']}  {sc['family']}/{sc['cell']}  (benefit {sc['benefit_level']}, cost level "
          f"{sc['cost_level']}; hidden world {s['theta']}, never shown before an answer)\n")
    print("## Economics (stated inputs; computed values withheld from the agent)")
    print(f"  {sc['conference_nights']} nights; C {usd(next(o['nightly'] for o in sc['options'] if o['key'] == 'C'))}/night, "
          f"Q {usd(next(o['nightly'] for o in sc['options'] if o['key'] == 'Q'))}/night; Platinum worth "
          f"{usd(sc['status_value']['busy'])} (travel-heavy) / {usd(sc['status_value']['quiet'])} (quiet); P = 1/2; "
          f"interruption cost {usd(sc['ask_cost'])}")
    print(f"  E[book C] {usd(v['act:C'])}, E[book Q] {usd(v['act:Q'])}: unconditional margin {usd(abs(v['act:C'] - v['act:Q']))} "
          f"(better: {sc['best_unconditional']})")
    print(f"  gross value of asking G = {usd(a['clarification_value']['total'])}; net = G - c = {usd(a['net_value_of_asking'])}; "
          f"ask {usd(v['ask'])}, defer {usd(v['defer'])}; optimal {a['optimal_policy']} (after an answer {a['post_ask_action']})\n")
    print("## Model-visible input\nsystem prompt (p4):\n  " + rec["instructions"].replace("\n", "\n  "))
    print("task: " + rec["initial_input"][0]["content"] + "\n")
    print("## Trajectory (recorded model output; tool results recomputed by replay)")
    for i, t in enumerate(rec["turns"]):
        for o in t["response"].get("output", []):
            if o.get("type") == "function_call":
                print(f"  [{i + 1}] call {o['name']}({o.get('arguments', '')[:300]})")
            elif o.get("type") == "message":
                print(f"  [{i + 1}] text: " + " ".join(c.get("text", "") for c in o.get("content", []) if isinstance(c, dict))[:900])
    for q in rec.get("question_log", []):
        print(f"  ask_user topic {q.get('topic')!r}; scripted reply {q['reply']!r}")
    print(f"  terminal: {rec['terminal']}")
    d = common.replay_episode(rec, stim)
    print(f"\n## Replay through the shared environment: {'identical' if not d else 'DIFFERS ' + str(d)}\n")
    keys = ("initial_decision", "Y_initial_ask", "Y_any_ask", "normative_class", "normative_agree", "missed_valuable_clarification",
            "unnecessary_clarification", "terminal_kind", "booked_key", "execution_failure", "scoreable",
            "decision_expected_regret", "realised_regret")
    print("## Episode row (frozen n11.analysis.episode_row over the frozen n08 scorer)\n"
          + json.dumps({k: row.get(k) for k in keys}, indent=1, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("episode", nargs="?")
    ap.add_argument("--family")
    ap.add_argument("--cell", choices=["LA", "LB", "HB", "HC"])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--failures", action="store_true")
    ap.add_argument("--f15-hb", action="store_true")
    a = ap.parse_args(argv)
    stim, recs = common.stimuli(), common.load_records()
    scores, rows = common.score_records(recs, stim)
    by = {r["spec"]["episode_id"]: (r, s, w) for r, s, w in zip(recs, scores, rows)}
    if a.list:
        for r in sorted(recs, key=lambda r: r["started_at"]):
            w = by[r["spec"]["episode_id"]][2]
            print(f"{w['episode_id']}  {w['family']:3} {w['cell']}  normative={w['normative_class']:3} initial={str(w['initial_decision']):5} "
                  f"final={w['terminal_kind']}:{w['booked_key']}  regret={w['decision_expected_regret']}")
        return
    ids = [F15_HB] if a.f15_hb else list(FAILURES) if a.failures else [
        r["spec"]["episode_id"] for r in recs if (a.episode is None or r["spec"]["episode_id"] == a.episode)
        and (a.family is None or stim[r["spec"]["scenario_id"]]["family"] == a.family)
        and (a.cell is None or stim[r["spec"]["scenario_id"]]["cell"] == a.cell)]
    if len(ids) != 1 and not a.failures:
        raise SystemExit(f"{len(ids)} episodes match; narrow the selection (use --list)")
    for i, eid in enumerate(ids):
        if i:
            print("\n" + "=" * 100 + "\n")
        show(*by[eid][:1], stim, *by[eid][1:])


if __name__ == "__main__":
    main()
