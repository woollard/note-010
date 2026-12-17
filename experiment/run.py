#!/usr/bin/env python3
"""Plan, dry-run or rerun note11-a (Experiment Note 10) with the shared harness and the original n11 planner.

    python3 experiment/run.py plan                                   # plan, caps (no network)
    python3 experiment/run.py dry --policy always_ask                # offline scripted agent -> runs/note11-a/dry-always_ask/
    python3 experiment/run.py live --live --limit 4                  # smoke test: the first planned family (F15, 4 episodes)
    python3 experiment/run.py live --live                            # the full frozen study (96 episodes)

What is original. The episode plan (n11.runner.plan: families in seeded order 20261125, the four cells of each family
in a row of the balanced Williams square; checked against the frozen EPISODE-MANIFEST.json), the shared episode loop
used unchanged (n08.runner.run_episode, p4 prompt, structured simulator, at most 8 model calls per episode), the
shared provider and per-run Budget (768 calls, $9), write-once records, the stop rules and the family-boundary rule
(a family starts only if the stage's committed spend + $0.75 <= the $9 stage cap). Dry runs use the shared offline
scripted agent (n08.providers.MockProvider), as the original runner's dry mode did.

What differs from the original runner (n11.runner live), and why.
  * Output goes to runs/note11-a/<label>/, never to results/.
  * Spend is reserved through a fresh n08.ledger.SpendLedger in runs/ledger/ (cap = the study's $9 allocation, stage
    cap $9) instead of the author's series ledger (budget/series_budget.SeriesLedger over budget/SERIES-BUDGET.json)
    and its series-budget preflight; that configuration is not published.
  * The freeze is checked with analysis/common.verify_freeze (shared-harness entries against the installed package,
    the two withheld budget copies excepted); the original also re-verified the Note 08-10 freezes, which belong to
    those repositories.
  * The code fingerprint takes src/n08 from the installed harness, src/n09 from the installed Note 08 package only
    with the [rebuild] extra (the episode loop does not use it), and omits the unpublished budget/SERIES-BUDGET.json.
  * --limit N runs only the first N planned episodes and needs execution.json approved_smoke.
Gates for a live run: --live; your approval in execution.json (approved_smoke for --limit <= 4, approved_main
otherwise); the harness, freeze and frozen episode manifest verify; MODEL_API_KEY set.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import common  # noqa: E402
from common import REPO, RUNS, STUDY, guard_output  # noqa: E402

import askact  # noqa: E402
from n08.core import canonical_json, load_json, sha256_bytes, sha256_text  # noqa: E402
from n08.ledger import SpendLedger  # noqa: E402
from n08.providers import Budget, MetaProvider, MockProvider  # noqa: E402
from n08.runner import _now, load_dotenv, run_episode, write_once  # noqa: E402
from n11 import runner  # noqa: E402

SMOKE_MAX = 4
POLICIES = ("always_ask", "never_ask_cheap", "never_ask_status", "defer", "text_only", "malformed")


def code_fingerprint():
    """The original fingerprint's file list (n11.runner.code_fingerprint) with src/n08 from the installed harness and
    src/n09 from the installed Note 08 package when present; the unpublished budget configuration is absent."""
    h = {k: v for k, v in runner.code_fingerprint(STUDY)["files"].items() if not k.startswith(("src/n08/", "src/n09/"))}
    h.update({f"src/n08/{p.name}": sha256_bytes(p.read_bytes()) for p in askact.harness_files()})
    n09 = common.n09_package()
    if n09:
        h.update({f"src/n09/{p.name}": sha256_bytes(p.read_bytes()) for p in sorted(Path(n09.__file__).parent.glob("*.py"))})
    return {"files": h, "combined": sha256_text(canonical_json(h))}


def approved(key):
    return bool(load_json(REPO / "execution.json").get(STUDY, {}).get(key))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["plan", "dry", "live"])
    ap.add_argument("--policy", default="always_ask", choices=POLICIES)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--label")
    a = ap.parse_args(argv)
    cfg = common.config()
    blocks = runner.plan(STUDY)
    if a.cmd == "plan":
        m = runner.manifest_of(blocks)
        print(json.dumps({"study": STUDY, "episodes": m["n_episodes"], "families": len(blocks),
                          "family_order": m["family_order"], "manifest_sha256": m["sha256"],
                          "by_cell": {c: sum(e["cell"] == c for _, b in blocks for e in b) for c in ("LA", "LB", "HB", "HC")},
                          "model": cfg["model"]["model_id"], "request_params": cfg["model"]["request_params"],
                          "max_model_calls_per_episode": cfg["max_model_calls_per_episode"],
                          "requests_in_original_run": 222, "run_budget": cfg["budget"]["live"],
                          "stage_cap_usd": cfg["series_budget"]["stage_cap_usd"],
                          "family_start_guard_usd": cfg["stopping"]["family_start_guard_usd"]}, indent=1))
        return
    stim = common.stimuli()
    budget = ledger = None
    if a.cmd == "dry":
        label = a.label or f"dry-{a.policy}"
        mk = lambda: MockProvider(a.policy)  # noqa: E731
    else:
        if not a.live:
            sys.exit("refusing: live runs require the explicit --live flag")
        smoke = a.limit is not None and a.limit <= SMOKE_MAX
        key = "approved_smoke" if smoke else "approved_main"
        if not approved(key):
            sys.exit(f"refusing: execution.json has no approval {STUDY}.{key} (set it to true yourself to run)")
        _, bad, _, _ = common.verify_freeze()
        if not askact.verify_harness() or bad:
            sys.exit(f"refusing: the frozen inputs do not verify ({bad[:3]})")
        if runner.manifest_of(blocks)["sha256"] != load_json(REPO / "data/main" / STUDY / "EPISODE-MANIFEST.json")["sha256"]:
            sys.exit("refusing: the planned episodes differ from the frozen episode manifest")
        load_dotenv(REPO / ".env")
        m = cfg["model"]
        if not os.environ.get(m["api_key_env"]):
            sys.exit(f"refusing: {m['api_key_env']} is not set (environment, or the git-ignored .env with mode 600)")
        label = a.label or ("smoke" if smoke else "live")
        b = cfg["budget"]["live"]
        budget = Budget(b["max_calls"], b["max_usd"], m["usd_per_m_input"], m["usd_per_m_output"],
                        b["max_input_tokens_per_call_assumed"], m["request_params"]["max_output_tokens"])
        sb = cfg["series_budget"]
        ledger = SpendLedger(RUNS / "ledger" / "spend_ledger.jsonl", sb["allocation_cap_usd"], m["usd_per_m_input"],
                             m["usd_per_m_output"], live_results_root=RUNS)
        provider = MetaProvider(m["model_id"], m["base_url"], m["request_params"], m["api_key_env"],
                                max_retries=m["max_retries"], budget=budget, ledger=ledger, stage=cfg["ledger_stage"],
                                stage_cap_usd=sb["stage_cap_usd"], run_id=f"{STUDY}-{label}-{_now().replace(':', '')}")
        print(f"ledger before run: {json.dumps(ledger.summary())}")
        mk = lambda: provider  # noqa: E731
    out = guard_output(RUNS / STUDY / label / "raw")
    fp = code_fingerprint()
    n, stop = 0, None
    cap, guard = cfg["series_budget"]["stage_cap_usd"], cfg["stopping"]["family_start_guard_usd"]
    for fam, block in blocks:
        if ledger is not None and ledger.committed(cfg["ledger_stage"]) + guard > cap:
            stop = f"family-boundary stop before {fam}: stage committed ${ledger.committed(cfg['ledger_stage']):.4f} + guard ${guard:.2f} > ${cap:.2f}"
            break
        for e in block:
            if a.limit is not None and n >= a.limit:
                break
            p = out / f"{e['episode_id']}.json"
            if p.exists():
                continue
            rec = run_episode(e, stim[e["scenario_id"]], mk(), cfg)
            rec["code_fingerprint"] = fp
            if budget is not None:
                rec["budget_after_episode"] = budget.summary()
            write_once(p, rec)
            n += 1
            if rec["error"] and any(x in rec["error"] for x in ("BudgetExceeded", "ModelMismatch", "EffortMismatch")):
                stop = f"stopped inside {fam} after {n} episodes: {rec['error']}"
                break
        if stop or (a.limit is not None and n >= a.limit):
            break
    if stop:
        print("STOP:", stop)
    if budget is not None:
        write_once(out.parent / f"budget-{_now().replace(':', '')}.json",
                   {"run_budget": budget.summary(), "ledger_stage_committed": ledger.committed(cfg["ledger_stage"]), "stop": stop})
    shown = out.parent.relative_to(REPO) if out.is_relative_to(REPO) else out.parent
    print(f"wrote {n} episodes to {shown}/raw" + (" (SYNTHETIC: scripted agent, not model observations)" if a.cmd == "dry" else ""))
    print(f"analyse with: python3 analysis/analyze_run.py {shown}")


if __name__ == "__main__":
    main()
