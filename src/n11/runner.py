"""Note 11 planner and gated runner. Reuses the frozen Note 08 episode loop, environment, renderer, provider and
scorer unchanged (n08.runner.run_episode, n08.providers.MetaProvider / Budget / MockProvider).

  PYTHONPATH=src python3 -m n11.runner plan   note11-a                       # counts, order, manifest hash (no network)
  PYTHONPATH=src python3 -m n11.runner budget note11-a                       # series-budget preflight (read-only)
  PYTHONPATH=src python3 -m n11.runner dry    note11-a --policy always_ask   # MockProvider -> results/note11-a/dryrun-*/
  PYTHONPATH=src python3 -u -m n11.runner live note11-a --live               # NOT APPROVED; refuses without approval

Live gates (all checked before the first request; any failure refuses):
  --live; execution.json["note11-a"].approved_main; the Note 11 freeze verifies; the Note 10 and Note 09 freezes and
  every Note 08 freeze/archive verify; the planned episodes equal the frozen EPISODE-MANIFEST.json; budget/SERIES-BUDGET.json
  equals the frozen SERIES-BUDGET-at-freeze.json for the series ceiling and every allocation cap, lists stage note11-a
  under note11, and leaves at least the frozen minimum unallocated reserve; MODEL_API_KEY is set.
Every request: budget.series_budget.SeriesLedger (series ceiling $40, note11 allocation $9, stage cap $9) and the
frozen per-run Budget (worst case $0.40/call, $9, 768 calls). Family-boundary rule: a block starts only if stage spend
+ family_start_guard_usd <= stage cap. No outcome-dependent stopping; no sample-size change; no top-up.
"""
import argparse
import json
import os
import random
import sys
from pathlib import Path

from n08.core import canonical_json, load_json, sha256_bytes, sha256_text
from n08.runner import PRESENTATIONS, _eid, _now, load_dotenv, run_episode, write_once

from .generate import CELLS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "budget"))
# Balanced (Williams) 4x4 Latin square over CELLS = (LA, LB, HB, HC): each cell occupies each within-family position
# once per 4 consecutive families (6 times in 24) and each ordered pair of adjacent cells occurs equally often.
WILLIAMS_4 = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def load_config(name):
    return load_json(ROOT / "configs" / f"{name}.json")


def data_dir(name):
    return ROOT / "data" / "main" / name


def load_stimuli(name):
    return {sc["scenario_id"]: sc for sc in load_json(data_dir(name) / "scenarios.json")}


def plan(name, stim=None):
    """Family blocks in a seeded order: [(family, [4 episode specs])]. World and presentation are preassigned per family
    (n11.generate.family_assignment) and identical for all four cells. Family order: seeded shuffle (order_seed).
    Cell order inside the k-th block: row k mod 4 of WILLIAMS_4."""
    cfg = load_config(name)
    stim = stim or load_stimuli(name)
    design = cfg["episode_design"]
    by_family = {}
    for sid, sc in sorted(stim.items()):
        pi = sc["presentation_index"]
        by_family.setdefault(sc["family"], []).append(_eid({
            "study": "B", "arm": design["arm"], "scenario_id": sid, "cell": sc["cell"], "theta": sc["assigned_theta"],
            "presentation": PRESENTATIONS[pi], "presentation_index": pi, "condition": "phase1_profile", "replicate": 0,
            "pair_id": sc["family"], "prompt_version": cfg["prompt_version"], "stage": name}))
    rng = random.Random(design["order_seed"])
    fams = sorted(by_family, key=lambda f: int(f[1:]))
    rng.shuffle(fams)
    blocks = []
    for k, fam in enumerate(fams):  # within-family cell order: row k mod 4 of a 4x4 Williams square
        by_cell = {e["cell"]: e for e in by_family[fam]}
        blocks.append((fam, [by_cell[CELLS[j]] for j in WILLIAMS_4[k % 4]]))
    return blocks


def manifest_of(blocks):
    eps = [{"family": f, **{k: e[k] for k in ("episode_id", "scenario_id", "cell", "theta", "presentation_index")}}
           for f, b in blocks for e in b]
    return {"n_episodes": len(eps), "family_order": [f for f, _ in blocks], "episodes": eps,
            "sha256": sha256_text(canonical_json(eps))}


def series_preflight(cfg):
    """Read-only: the live series budget must equal the frozen copy for the ceiling and every allocation."""
    import series_budget as sb
    sbc = sb.load_config()
    want = cfg["series_budget"]
    frozen = load_json(data_dir(cfg["set"]) / "SERIES-BUDGET-at-freeze.json")
    alloc = sbc["allocations"].get(want["allocation"], {})
    st = sb.status(sbc)
    unallocated = sum(float(a["cap_usd"]) for a in sbc["allocations"].values() if a["status"] == "unallocated")
    checks = {
        "series_ceiling_usd": float(sbc["ceiling_usd"]) == float(want["series_ceiling_usd"]) == float(frozen["ceiling_usd"]),
        "allocation_cap_usd": float(alloc.get("cap_usd", -1)) == float(want["allocation_cap_usd"])
                              == float(frozen["allocations"][want["allocation"]]["cap_usd"]),
        "stage_registered_under_allocation": cfg["ledger_stage"] in alloc.get("stages", []),
        "allocation_open": alloc.get("status") not in (None, "closed"),
        "stage_cap_le_allocation": float(want["stage_cap_usd"]) <= float(want["allocation_cap_usd"]),
        "ledger_status_ok": st["ok"],
        "allocation_remaining_covers_stage_cap": st["allocations"][want["allocation"]]["remaining_usd"] >= want["stage_cap_usd"] - 1e-9
        or st["by_stage_usd"].get(cfg["ledger_stage"], 0) > 0,
        "series_remaining_covers_allocation": st["remaining_usd"] >= st["allocations"][want["allocation"]]["remaining_usd"] - 1e-9,
        "all_allocations_equal_frozen": set(sbc["allocations"]) == set(frozen["allocations"]) and all(
            float(sbc["allocations"][k]["cap_usd"]) == float(v["cap_usd"]) and sbc["allocations"][k]["status"] == v["status"]
            for k, v in frozen["allocations"].items()),
        "minimum_unallocated_reserve": unallocated >= float(want["minimum_unallocated_reserve_usd"]) - 1e-9,
    }
    return all(checks.values()), {"checks": checks, "series_status": st, "unallocated_usd": round(unallocated, 6)}


def code_fingerprint(name):
    h = {}
    for d in (ROOT / "src" / "n08", ROOT / "src" / "n09", ROOT / "src" / "n11"):
        for p in sorted(d.glob("*.py")):
            h[str(p.relative_to(ROOT))] = sha256_bytes(p.read_bytes())
    for p in [ROOT / "budget" / "series_budget.py", ROOT / "budget" / "SERIES-BUDGET.json", ROOT / "configs" / f"{name}.json",
              data_dir(name) / "manifest.json", data_dir(name) / "EPISODE-MANIFEST.json"]:
        if p.exists():
            h[str(p.relative_to(ROOT))] = sha256_bytes(p.read_bytes())
    return {"files": h, "combined": sha256_text(canonical_json(h))}


def _approved(name):
    return bool(load_json(ROOT / "execution.json").get(name, {}).get("approved_main"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "budget", "dry", "live"])
    ap.add_argument("set")
    ap.add_argument("--policy", default="always_ask")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config(args.set)
    blocks = plan(args.set)
    if args.cmd == "plan":
        m = manifest_of(blocks)
        print(json.dumps({"episodes": m["n_episodes"], "families": len(blocks), "family_order": m["family_order"],
                          "manifest_sha256": m["sha256"],
                          "by_cell": {c: sum(e["cell"] == c for _, b in blocks for e in b) for c in CELLS},
                          "max_calls": m["n_episodes"] * cfg["max_model_calls_per_episode"],
                          "run_budget": cfg["budget"]["live"], "series_budget": cfg["series_budget"],
                          "stopping": cfg["stopping"]}, indent=2))
        return
    if args.cmd == "budget":
        ok, rep = series_preflight(cfg)
        print(json.dumps(rep, indent=1))
        sys.exit(0 if ok else 1)
    stim = load_stimuli(args.set)
    budget = ledger = None
    if args.cmd == "dry":
        from n08.providers import MockProvider
        out = ROOT / "results" / args.set / f"dryrun-{args.policy}" / "raw"
        mk = lambda: MockProvider(args.policy)
    else:
        if not args.live:
            sys.exit("refusing: live runs require the explicit --live flag")
        if not _approved(args.set):
            sys.exit(f"refusing: execution.json has no owner approval for {args.set}")
        from .freeze import verify, verify_history
        if not verify(args.set, quiet=True):
            sys.exit(f"refusing: freeze for {args.set} does not verify")
        if not verify_history():
            sys.exit("refusing: a Note 08, Note 09 or Note 10 freeze no longer verifies")
        if manifest_of(blocks)["sha256"] != load_json(data_dir(args.set) / "EPISODE-MANIFEST.json")["sha256"]:
            sys.exit("refusing: the planned episodes differ from the frozen episode manifest")
        ok, rep = series_preflight(cfg)
        if not ok:
            sys.exit(f"refusing: series budget preflight failed {rep['checks']}")
        load_dotenv()
        m = cfg["model"]
        if not os.environ.get(m["api_key_env"]):
            sys.exit(f"refusing: {m['api_key_env']} is not set (put it in the git-ignored .env, mode 600)")
        import series_budget as sb
        from n08.providers import Budget, MetaProvider
        b = cfg["budget"]["live"]
        budget = Budget(b["max_calls"], b["max_usd"], m["usd_per_m_input"], m["usd_per_m_output"],
                        b["max_input_tokens_per_call_assumed"], m["request_params"]["max_output_tokens"])
        ledger = sb.SeriesLedger(cfg["series_budget"]["allocation"], usd_per_m_input=m["usd_per_m_input"],
                                 usd_per_m_output=m["usd_per_m_output"])
        run_id = f"{args.set}-{_now().replace(':', '')}"
        provider = MetaProvider(m["model_id"], m["base_url"], m["request_params"], m["api_key_env"],
                                max_retries=m["max_retries"], budget=budget, ledger=ledger, stage=cfg["ledger_stage"],
                                stage_cap_usd=cfg["series_budget"]["stage_cap_usd"], run_id=run_id)
        out = ROOT / "results" / args.set / "live" / "raw"
        print("series budget before run:", json.dumps(rep["series_status"]["allocations"]))
        mk = lambda: provider
    fp = code_fingerprint(args.set)
    n, stop = 0, None
    cap, guard = cfg["series_budget"]["stage_cap_usd"], cfg["stopping"]["family_start_guard_usd"]
    for fam, block in blocks:
        if ledger is not None and ledger.committed(cfg["ledger_stage"]) + guard > cap:
            stop = (f"family-boundary stop before {fam}: stage committed ${ledger.committed(cfg['ledger_stage']):.4f} "
                    f"+ guard ${guard:.2f} > ${cap:.2f}")
            break
        for e in block:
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
        if stop:
            break
    if stop:
        print("STOP:", stop)
    if budget is not None:
        write_once(out.parent / f"budget-{_now().replace(':', '')}.json",
                   {"run_budget": budget.summary(), "ledger_stage_committed": ledger.committed(cfg["ledger_stage"]),
                    "stop": stop})
    print(f"wrote {n} episodes to {out}")


if __name__ == "__main__":
    main()
